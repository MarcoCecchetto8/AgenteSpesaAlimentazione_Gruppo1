// Agente finto: un piccolo server che parla il formato v0.1 del contratto
// (`contratto-app-agente`) senza LM Studio. Serve a sviluppare l'interfaccia
// e a scrivere test ripetibili, compresi i casi di errore.
//
// Scelta voluta: qui NON si usano i tipi di `agente.rs`. Il mock scrive il JSON
// "a mano" con `json!`, come farebbe un agente scritto da un altro: così, se il
// parser dell'app sbaglia, i test se ne accorgono (non si controlla da solo).
use axum::extract::State;
use axum::response::sse::{Event, Sse};
use axum::routing::{get, post};
use axum::{Json, Router};
use futures_util::stream::{self, Stream, StreamExt};
use serde_json::{json, Value};
use std::convert::Infallible;
use std::pin::Pin;
use std::sync::{Arc, Mutex};
use std::time::Duration;

/// Ciò che il mock ricorda tra una richiesta e l'altra.
#[derive(Clone)]
struct StatoMock {
    ritardo_ms: u64,
    /// Ultimo corpo ricevuto su `/chat` (lo legge `/ultima-richiesta`).
    ultima_richiesta: Arc<Mutex<Option<Value>>>,
}

/// Un evento da inviare: nome SSE e dati (il campo `ts_ms` lo aggiunge l'invio).
type Passo = (&'static str, Value);

/// Il router del mock. `ritardo_ms` è la pausa tra un evento e il successivo.
pub fn router(ritardo_ms: u64) -> Router {
    let stato = StatoMock { ritardo_ms, ultima_richiesta: Arc::new(Mutex::new(None)) };
    Router::new()
        .route("/health", get(salute))
        .route("/models", get(modelli))
        .route("/chat", post(chat))
        .route("/ultima-richiesta", get(ultima_richiesta))
        .with_state(stato)
}

async fn salute() -> Json<Value> {
    Json(json!({"stato": "ok"}))
}

/// I quattro modelli fissi: coprono i casi che l'interfaccia deve gestire.
async fn modelli() -> Json<Value> {
    let ragionamento = json!({"livelli": ["low", "medium", "high"], "predefinito": "medium"});
    Json(json!({"modelli": [
        {"id": "m-completo", "nome": "Modello completo", "caricato": true,
         "supporta_strumenti": true, "ragionamento": ragionamento},
        {"id": "m-semplice", "nome": "Modello semplice", "caricato": true,
         "supporta_strumenti": true, "ragionamento": null},
        {"id": "m-lento", "nome": "Modello lento", "caricato": false,
         "supporta_strumenti": true, "ragionamento": null},
        {"id": "m-senza-strumenti", "nome": "Modello senza strumenti", "caricato": true,
         "supporta_strumenti": false, "ragionamento": null},
    ]}))
}

/// Endpoint di sola utilità per i test: l'ultima richiesta ricevuta (o `null`).
async fn ultima_richiesta(State(stato): State<StatoMock>) -> Json<Value> {
    let ultima = stato.ultima_richiesta.lock().unwrap().clone();
    Json(ultima.unwrap_or(Value::Null))
}

async fn chat(
    State(stato): State<StatoMock>,
    Json(corpo): Json<Value>,
) -> Sse<Pin<Box<dyn Stream<Item = Result<Event, Infallible>> + Send>>> {
    // Il testo dell'ULTIMO messaggio dell'utente decide lo scenario.
    let ultimo_utente = corpo["messaggi"]
        .as_array()
        .and_then(|m| m.iter().rev().find(|m| m["ruolo"] == "utente"))
        .and_then(|m| m["contenuto"].as_str())
        .unwrap_or("")
        .to_string();
    let modello = corpo["modello"].as_str().unwrap_or("").to_string();
    *stato.ultima_richiesta.lock().unwrap() = Some(corpo);

    let (passi, resta_aperto) = scegli_scenario(&ultimo_utente, &modello);
    let ritardo = Duration::from_millis(stato.ritardo_ms);

    // Un flusso è una sequenza di valori che arrivano nel tempo. Qui: per ogni
    // passo si aspetta `ritardo`, poi lo si trasforma in un evento SSE.
    let eventi = stream::iter(passi).then(move |(nome, mut dati)| async move {
        tokio::time::sleep(ritardo).await;
        // Ogni evento porta il suo istante reale (ms dall'epoca), come da contratto.
        dati["ts_ms"] = json!(chrono::Utc::now().timestamp_millis());
        Ok(Event::default().event(nome).data(dati.to_string()))
    });

    // `[silenzio]`: dopo gli eventi il flusso "non finisce mai" (`pending`),
    // quindi la connessione resta aperta senza altri dati. Niente `keep_alive`
    // volutamente: i commenti di keep-alive azzererebbero il timeout di
    // inattività dell'app, che è proprio ciò che si vuole provare.
    let flusso: Pin<Box<dyn Stream<Item = Result<Event, Infallible>> + Send>> = if resta_aperto {
        Box::pin(eventi.chain(stream::pending()))
    } else {
        Box::pin(eventi)
    };
    Sse::new(flusso)
}

/// Sceglie la sequenza di eventi. Restituisce anche `true` se, finiti gli
/// eventi, la connessione deve restare aperta (scenario `[silenzio]`).
fn scegli_scenario(testo: &str, modello: &str) -> (Vec<Passo>, bool) {
    if testo.contains("[silenzio]") {
        return (vec![fase("lettura_prompt")], true);
    }
    if testo.contains("[tronca]") {
        // Un solo pezzo di testo e poi la risposta HTTP finisce, senza `done`.
        let passi = vec![fase("lettura_prompt"), fase("scrittura"), text_delta("Ti consiglio di")];
        return (passi, false);
    }
    if testo.contains("[errore]") {
        // Errore fatale dopo il primo strumento. Dopo `error` non serve `done`.
        let passi = vec![
            fase("lettura_prompt"),
            fase("ragionamento"),
            thinking_delta("Cerco il prodotto richiesto."),
            tool_start("inv-1", "cerca_prodotto", json!({"nome": "biscotti"})),
            tool_end("inv-1", "cerca_prodotto", "ok", "3 prodotti trovati", None),
            (
                "error",
                json!({"codice": "lm_studio_non_raggiungibile",
                       "messaggio": "Il modello non risponde: LM Studio è spento?"}),
            ),
        ];
        return (passi, false);
    }
    (scenario_normale(modello, testo.contains("[strumento-ko]")), false)
}

/// Il turno completo: ragionamento, quattro strumenti (due in parallelo, poi
/// `verifica_allergeni` e `cerca_linee_guida`), fonti, risposta Markdown con
/// tabella, metriche, `done`.
fn scenario_normale(modello: &str, strumento_ko: bool) -> Vec<Passo> {
    let mut passi: Vec<Passo> = Vec::new();
    if modello == "m-lento" {
        passi.push(fase("caricamento_modello"));
    }
    passi.push(fase("lettura_prompt"));
    passi.push(fase("ragionamento"));
    for pezzo in ["Devo controllare ", "due prodotti ", "e i loro allergeni. "] {
        passi.push(thinking_delta(pezzo));
    }

    // Due ricerche in parallelo: start a, start b, end b, end a (ordine incrociato,
    // per provare che l'app accoppia gli eventi per id e non per ordine).
    passi.push(tool_start("inv-1", "cerca_prodotto", json!({"nome": "biscotti integrali"})));
    passi.push(tool_start("inv-2", "cerca_prodotto", json!({"nome": "crackers"})));
    if strumento_ko {
        // Fallimento recuperabile: `tool_end` con esito "errore", NON un evento `error`.
        passi.push(tool_end("inv-2", "cerca_prodotto", "errore", "", Some("catalogo non disponibile")));
    } else {
        passi.push(tool_end("inv-2", "cerca_prodotto", "ok", "2 prodotti trovati", None));
    }
    passi.push(tool_end("inv-1", "cerca_prodotto", "ok", "3 prodotti trovati", None));

    passi.push(fase("ragionamento"));
    passi.push(thinking_delta("Ora verifico gli allergeni."));
    passi.push(tool_start("inv-3", "verifica_allergeni", json!({"codice_a_barre": "8000000000017", "allergeni": ["frutta a guscio"]})));
    passi.push(tool_end("inv-3", "verifica_allergeni", "ok", "contiene glutine e latte", None));

    // Ricerca nelle linee guida (strumento del server mcp-linee-guida, contratto-risultati-ricerca).
    // Argomenti nell'ordine del contratto: query, direttiva, k. L'interfaccia mostra
    // nell'etichetta del passaggio il primo valore di testo, cioè la domanda.
    passi.push(fase("ragionamento"));
    passi.push(thinking_delta("Controllo cosa dicono le linee guida sui cereali integrali."));
    passi.push(tool_start(
        "inv-4",
        "cerca_linee_guida",
        json!({"query": "Perché preferire i cereali integrali?", "direttiva": "3", "k": 4}),
    ));
    passi.push(tool_end("inv-4", "cerca_linee_guida", "ok", "3 passaggi pertinenti (direttiva 3)", None));

    // Fonte come la manderà l'agente vero copiando un risultato di `cerca_linee_guida`.
    // Valori presi dall'indice reale (domanda P06 della valutazione RAG); la posizione
    // del chunk nella pagina ("-00") è indicativa. Valori nudi ("3", non "Direttiva 3"):
    // l'interfaccia scrive da sola «direttiva 3 · sezione … · pagina 52». `pagina` è la
    // pagina del file PDF e `url` è assoluto, così nell'interfaccia compare anche il «link».
    passi.push((
        "sources",
        json!({"fonti": [{"documento": "Linee guida per una sana alimentazione (CREA 2018)",
                          "direttiva": "3", "sezione": "I cereali integrali", "pagina": 52,
                          "url": "https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf#page=52",
                          "chunk_id": "crea2018-d03-p052-00"}]}),
    ));

    passi.push(fase("scrittura"));
    let risposta = [
        "Ho confrontato i due prodotti:\n\n",
        "| Prodotto | Allergeni |\n",
        "|---|---|\n",
        "| Biscotti integrali | glutine, latte |\n",
        "| Crackers | glutine |\n\n",
        "Le linee guida consigliano di preferire i cereali integrali.",
    ];
    for pezzo in risposta {
        passi.push(text_delta(pezzo));
    }

    passi.push((
        "metrics",
        json!({"ttft_ms": 1200, "token_al_secondo": 23.5, "token_generati": 180, "durata_ms": 8700}),
    ));
    passi.push(("done", json!({})));
    passi
}

// --- piccoli costruttori di eventi, per tenere gli scenari leggibili ---

fn fase(nome: &str) -> Passo {
    ("fase", json!({"fase": nome}))
}

fn thinking_delta(testo: &str) -> Passo {
    ("thinking_delta", json!({"testo": testo}))
}

fn text_delta(testo: &str) -> Passo {
    ("text_delta", json!({"testo": testo}))
}

fn tool_start(id: &str, nome: &str, argomenti: Value) -> Passo {
    ("tool_start", json!({"invocazione_id": id, "nome": nome, "argomenti": argomenti}))
}

fn tool_end(id: &str, nome: &str, esito: &str, sintesi: &str, errore: Option<&str>) -> Passo {
    let mut dati = json!({"invocazione_id": id, "nome": nome, "esito": esito,
                          "risultato_sintesi": sintesi});
    if let Some(e) = errore {
        dati["errore"] = json!(e);
    }
    ("tool_end", dati)
}

#[cfg(test)]
mod test {
    use super::*;
    use axum::body::Body;
    use axum::http::Request;
    use http_body_util::BodyExt;
    use tower::ServiceExt;

    /// Chiama `/chat` con un messaggio utente e restituisce gli eventi (nome, dati).
    async fn chiedi(messaggio: &str) -> Vec<(String, Value)> {
        let corpo = json!({"versione": "0.1", "modello": "m-completo",
            "livello_ragionamento": "medium",
            "messaggi": [{"ruolo": "utente", "contenuto": messaggio}]});
        let richiesta = Request::builder()
            .method("POST")
            .uri("/chat")
            .header("content-type", "application/json")
            .body(Body::from(corpo.to_string()))
            .unwrap();
        let risposta = router(0).oneshot(richiesta).await.unwrap();
        let byte = risposta.into_body().collect().await.unwrap().to_bytes();
        let testo = String::from_utf8(byte.to_vec()).unwrap();
        // Ogni evento SSE: "event: nome\ndata: {...}", separati da una riga vuota.
        testo
            .split("\n\n")
            .filter(|b| !b.trim().is_empty())
            .map(|blocco| {
                let nome = blocco.lines().find_map(|r| r.strip_prefix("event: ")).unwrap();
                let dati = blocco.lines().find_map(|r| r.strip_prefix("data: ")).unwrap();
                (nome.to_string(), serde_json::from_str(dati).unwrap())
            })
            .collect()
    }

    #[tokio::test]
    async fn scenario_normale_termina_con_done() {
        let eventi = chiedi("ciao").await;
        assert_eq!(eventi.last().unwrap().0, "done");

        let id_start: Vec<&str> = eventi
            .iter()
            .filter(|(n, _)| n == "tool_start")
            .map(|(_, d)| d["invocazione_id"].as_str().unwrap())
            .collect();
        assert_eq!(id_start.len(), 4);
        for id in id_start {
            let chiusi = eventi
                .iter()
                .filter(|(n, d)| n == "tool_end" && d["invocazione_id"] == id)
                .count();
            assert_eq!(chiusi, 1, "lo strumento {id} deve avere un tool_end");
        }

        // Ogni evento porta ts_ms; il testo finale è Markdown con una tabella.
        assert!(eventi.iter().all(|(_, d)| d["ts_ms"].is_i64()));
        let testo: String = eventi
            .iter()
            .filter(|(n, _)| n == "text_delta")
            .map(|(_, d)| d["testo"].as_str().unwrap())
            .collect();
        assert!(testo.contains('|'));
    }

    #[tokio::test]
    async fn ricerca_e_fonti_nel_formato_del_rag() {
        let eventi = chiedi("ciao").await;

        // cerca_linee_guida: la domanda è il primo argomento (l'etichetta mostra il primo testo).
        let (_, avvio) = eventi
            .iter()
            .find(|(n, d)| n == "tool_start" && d["nome"] == "cerca_linee_guida")
            .expect("manca il passaggio cerca_linee_guida");
        let prima_chiave = avvio["argomenti"].as_object().unwrap().keys().next().unwrap().clone();
        assert_eq!(prima_chiave, "query");

        // Fonte come in contratto-risultati-ricerca: direttiva stringa nuda, pagina intera,
        // url assoluto (mai "" né un percorso del container), chunk_id crea2018-dNN-pNNN-NN.
        let (_, dati) = eventi.iter().find(|(n, _)| n == "sources").expect("manca l'evento sources");
        let fonte = &dati["fonti"][0];
        assert_eq!(fonte["documento"], "Linee guida per una sana alimentazione (CREA 2018)");
        assert_eq!(fonte["direttiva"], "3");
        assert!(fonte["pagina"].is_i64());
        assert!(fonte["url"].as_str().unwrap().starts_with("https://"));
        assert!(fonte["chunk_id"].as_str().unwrap().starts_with("crea2018-d03-p052-"));
    }

    #[tokio::test]
    async fn scenario_errore_finisce_con_error_senza_done() {
        let eventi = chiedi("per favore [errore]").await;
        assert_eq!(eventi.last().unwrap().0, "error");
        assert!(!eventi.iter().any(|(n, _)| n == "done"));
    }

    #[tokio::test]
    async fn scenario_tronca_finisce_senza_done() {
        let eventi = chiedi("[tronca]").await;
        assert_eq!(eventi.last().unwrap().0, "text_delta");
        assert!(!eventi.iter().any(|(n, _)| n == "done" || n == "error"));
    }

    #[tokio::test]
    async fn strumento_ko_ha_esito_errore_ma_la_risposta_si_completa() {
        let eventi = chiedi("[strumento-ko]").await;
        assert!(eventi.iter().any(|(n, d)| n == "tool_end" && d["esito"] == "errore"));
        assert!(!eventi.iter().any(|(n, _)| n == "error"));
        assert_eq!(eventi.last().unwrap().0, "done");
    }

    #[tokio::test]
    async fn ultima_richiesta_prima_della_chat_e_null() {
        let r = router(0)
            .oneshot(Request::builder().uri("/ultima-richiesta").body(Body::empty()).unwrap())
            .await
            .unwrap();
        let byte = r.into_body().collect().await.unwrap().to_bytes();
        assert_eq!(serde_json::from_slice::<Value>(&byte).unwrap(), Value::Null);
    }
}
