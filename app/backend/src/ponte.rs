// ============================================================================
// AGENTE PONTE — TEMPORANEO, SOLO PER PROVE. DA CANCELLARE quando arriva
// l'agente vero dei compagni (cartella `agente/`).
// ============================================================================
//
// Parla il formato v0.1 di `contratto-app-agente` verso l'app e inoltra a
// LM Studio sull'host. Serve solo a vedere l'interfaccia con un modello vero.
// NON ha strumenti, fonti né il prompt vero: quelli sono del ruolo Agente.
// Rispetta ADR-004: con LM Studio parla solo "l'agente" (questo ponte), mai
// il backend dell'app.
use axum::extract::State;
use axum::http::StatusCode;
use axum::response::sse::{Event, Sse};
use axum::routing::{get, post};
use axum::{Json, Router};
use eventsource_stream::Eventsource;
use futures_util::StreamExt;
use serde_json::{json, Value};
use std::convert::Infallible;
use std::time::{Duration, Instant};
use tokio::sync::mpsc;
use tokio_stream::wrappers::ReceiverStream;

/// Prompt di sistema PROVVISORIO: quello vero lo scrive il ruolo Agente.
const PROMPT_PROVVISORIO: &str = "Sei un assistente per la spesa e l'alimentazione. \
Rispondi in italiano, in modo chiaro, usando Markdown (elenchi, tabelle) quando aiuta. \
In questa versione di prova non hai accesso a strumenti, al catalogo dei prodotti \
né alle linee guida CREA: se servirebbero per rispondere bene, dillo apertamente.";

#[derive(Clone)]
struct StatoPonte {
    lmstudio_url: String,
    client: reqwest::Client,
}

type Canale = mpsc::Sender<Result<Event, Infallible>>;

pub fn router(lmstudio_url: String) -> Router {
    // Solo il timeout di connessione: una risposta lunga può durare minuti.
    let client = reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(5))
        .build()
        .expect("client http");
    Router::new()
        .route("/health", get(salute))
        .route("/models", get(modelli))
        .route("/chat", post(chat))
        .with_state(StatoPonte { lmstudio_url, client })
}

async fn salute() -> Json<Value> {
    Json(json!({"stato": "ok"}))
}

// ---------------------------------------------------------------------------
// Elenco modelli
// ---------------------------------------------------------------------------

/// Chiede a LM Studio la sua lista modelli (API nativa, ADR-004).
async fn leggi_modelli_lmstudio(stato: &StatoPonte) -> Result<Value, String> {
    let url = format!("{}/api/v1/models", stato.lmstudio_url);
    let risposta = stato.client.get(&url).send().await.map_err(|e| e.to_string())?;
    if !risposta.status().is_success() {
        return Err(format!("LM Studio ha risposto {}", risposta.status()));
    }
    risposta.json::<Value>().await.map_err(|e| e.to_string())
}

async fn modelli(State(stato): State<StatoPonte>) -> Result<Json<Value>, (StatusCode, Json<Value>)> {
    match leggi_modelli_lmstudio(&stato).await {
        Ok(v) => Ok(Json(converti_modelli(&v))),
        Err(e) => Err((
            StatusCode::BAD_GATEWAY,
            Json(json!({"errore": format!("LM Studio non raggiungibile: {e}")})),
        )),
    }
}

/// Dal formato di LM Studio al formato v0.1: solo gli LLM (niente embedding).
pub fn converti_modelli(lm: &Value) -> Value {
    let vuoto = Vec::new();
    let modelli: Vec<Value> = lm["models"]
        .as_array()
        .unwrap_or(&vuoto)
        .iter()
        .filter(|m| m["type"] == "llm")
        .map(|m| {
            let ragionamento = &m["capabilities"]["reasoning"];
            let ragionamento = if ragionamento.is_object() {
                json!({"livelli": ragionamento["allowed_options"], "predefinito": ragionamento["default"]})
            } else {
                Value::Null
            };
            json!({
                "id": m["key"],
                "nome": m["display_name"],
                "caricato": m["loaded_instances"].as_array().is_some_and(|a| !a.is_empty()),
                "supporta_strumenti": m["capabilities"]["trained_for_tool_use"].as_bool().unwrap_or(false),
                "ragionamento": ragionamento,
            })
        })
        .collect();
    json!({"modelli": modelli})
}

/// LM Studio elenca i livelli come "off"/"on", ma `/v1/chat/completions`
/// accetta solo none|minimal|low|medium|high|xhigh (verificato il 2026-11-25).
/// `None` = non inviare il campo: vale il predefinito del modello.
pub fn traduci_livello(livello: Option<&str>) -> Option<String> {
    match livello {
        None | Some("on") => None,
        Some("off") => Some("none".to_string()),
        Some(altro) => Some(altro.to_string()),
    }
}

// ---------------------------------------------------------------------------
// Separatore dei tag <think> (modelli che mettono il ragionamento nel testo)
// ---------------------------------------------------------------------------

#[derive(Debug, PartialEq)]
pub enum Pezzo {
    Pensiero(String),
    Testo(String),
}

/// I tag possono arrivare spezzati tra due pezzi ("<thi" + "nk>"): per questo
/// si tiene da parte la coda che potrebbe essere l'inizio di un tag.
#[derive(Default)]
pub struct SeparatoreThink {
    dentro: bool,
    resto: String,
}

impl SeparatoreThink {
    pub fn aggiungi(&mut self, pezzo: &str) -> Vec<Pezzo> {
        self.resto.push_str(pezzo);
        let mut usciti = Vec::new();
        loop {
            let tag = if self.dentro { "</think>" } else { "<think>" };
            if let Some(pos) = self.resto.find(tag) {
                let prima = self.resto[..pos].to_string();
                self.emetti(&mut usciti, prima);
                self.resto = self.resto[pos + tag.len()..].to_string();
                self.dentro = !self.dentro;
                continue;
            }
            let tieni = coda_che_inizia_il_tag(&self.resto, tag);
            let taglio = self.resto.len() - tieni;
            let prima = self.resto[..taglio].to_string();
            self.emetti(&mut usciti, prima);
            self.resto = self.resto[taglio..].to_string();
            return usciti;
        }
    }

    /// A fine flusso: quello che resta da parte non era un tag.
    pub fn fine(&mut self) -> Vec<Pezzo> {
        let mut usciti = Vec::new();
        let resto = std::mem::take(&mut self.resto);
        self.emetti(&mut usciti, resto);
        usciti
    }

    fn emetti(&self, usciti: &mut Vec<Pezzo>, testo: String) {
        if testo.is_empty() {
            return;
        }
        usciti.push(if self.dentro { Pezzo::Pensiero(testo) } else { Pezzo::Testo(testo) });
    }
}

/// Quanti caratteri finali di `testo` sono l'inizio di `tag` (0 se nessuno).
fn coda_che_inizia_il_tag(testo: &str, tag: &str) -> usize {
    (1..tag.len()).rev().find(|&n| testo.ends_with(&tag[..n])).unwrap_or(0)
}

// ---------------------------------------------------------------------------
// Chat in streaming
// ---------------------------------------------------------------------------

/// Invia un evento all'app con `ts_ms`. `false` = l'app ha chiuso la connessione.
async fn invia(tx: &Canale, nome: &str, mut dati: Value) -> bool {
    dati["ts_ms"] = json!(chrono::Utc::now().timestamp_millis());
    tx.send(Ok(Event::default().event(nome).data(dati.to_string()))).await.is_ok()
}

async fn invia_errore(tx: &Canale, codice: &str, messaggio: String) {
    invia(tx, "error", json!({"codice": codice, "messaggio": messaggio})).await;
}

async fn chat(State(stato): State<StatoPonte>, Json(corpo): Json<Value>) -> Sse<ReceiverStream<Result<Event, Infallible>>> {
    // Il lavoro va in un task separato che scrive nel canale; la risposta SSE
    // legge dal canale. Se l'app chiude, `invia` fallisce e il task si ferma,
    // e chiudendo la richiesta verso LM Studio si ferma anche la generazione.
    let (tx, rx) = mpsc::channel(64);
    tokio::spawn(async move { esegui_chat(stato, corpo, tx).await });
    Sse::new(ReceiverStream::new(rx))
}

async fn esegui_chat(stato: StatoPonte, corpo: Value, tx: Canale) {
    let modello = corpo["modello"].as_str().unwrap_or("").to_string();

    // 1. Il modello è già in memoria? Serve per la fase "caricamento_modello".
    let elenco = match leggi_modelli_lmstudio(&stato).await {
        Ok(v) => v,
        Err(e) => {
            invia_errore(&tx, "lm_studio_non_raggiungibile",
                format!("LM Studio non risponde: è acceso con il server attivo? ({e})")).await;
            return;
        }
    };
    let caricato = elenco["models"]
        .as_array()
        .and_then(|a| a.iter().find(|m| m["key"] == modello.as_str()))
        .and_then(|m| m["loaded_instances"].as_array())
        .is_some_and(|a| !a.is_empty());
    let mut fase = if caricato { "lettura_prompt" } else { "caricamento_modello" };
    if !invia(&tx, "fase", json!({"fase": fase})).await {
        return;
    }

    // 2. Richiesta OpenAI-compatibile: prompt provvisorio + cronologia.
    let mut messaggi = vec![json!({"role": "system", "content": PROMPT_PROVVISORIO})];
    for m in corpo["messaggi"].as_array().cloned().unwrap_or_default() {
        let ruolo = if m["ruolo"] == "assistente" { "assistant" } else { "user" };
        messaggi.push(json!({"role": ruolo, "content": m["contenuto"]}));
    }
    let mut richiesta = json!({
        "model": modello,
        "messages": messaggi,
        "stream": true,
        "stream_options": {"include_usage": true},
    });
    if let Some(livello) = traduci_livello(corpo["livello_ragionamento"].as_str()) {
        richiesta["reasoning_effort"] = json!(livello);
    }

    let inizio = Instant::now();
    let url = format!("{}/v1/chat/completions", stato.lmstudio_url);
    let risposta = match stato.client.post(&url).json(&richiesta).send().await {
        Ok(r) => r,
        Err(e) => {
            invia_errore(&tx, "lm_studio_non_raggiungibile", format!("LM Studio non risponde: {e}")).await;
            return;
        }
    };
    // Gli errori (es. modello inesistente) arrivano come JSON normale, non in streaming.
    if !risposta.status().is_success() {
        let stato_http = risposta.status();
        let dettaglio: Value = risposta.json().await.unwrap_or(Value::Null);
        let testo = dettaglio["error"]["message"].as_str().unwrap_or("errore sconosciuto");
        invia_errore(&tx, "lm_studio_errore", format!("LM Studio ha risposto {stato_http}: {testo}")).await;
        return;
    }

    // 3. Lettura dello stream: ogni evento `data:` è un pezzo JSON, l'ultimo è "[DONE]".
    let mut flusso = risposta.bytes_stream().eventsource();
    let mut separatore = SeparatoreThink::default();
    let mut primo_token: Option<Instant> = None;
    let mut token_generati: Option<i64> = None;
    let mut pezzi_ricevuti: i64 = 0;

    while let Some(evento) = flusso.next().await {
        let evento = match evento {
            Ok(e) => e,
            Err(e) => {
                invia_errore(&tx, "lm_studio_interrotto", format!("Risposta di LM Studio interrotta: {e}")).await;
                return;
            }
        };
        if evento.data.trim() == "[DONE]" {
            break;
        }
        let Ok(pezzo) = serde_json::from_str::<Value>(&evento.data) else { continue };
        if let Some(msg) = pezzo["error"]["message"].as_str().or(pezzo["error"].as_str()) {
            invia_errore(&tx, "lm_studio_errore", format!("LM Studio: {msg}")).await;
            return;
        }
        if let Some(n) = pezzo["usage"]["completion_tokens"].as_i64() {
            token_generati = Some(n);
        }

        let delta = &pezzo["choices"][0]["delta"];
        // Il nome del campo del ragionamento cambia per modello (ADR-004).
        let mut usciti = Vec::new();
        for campo in ["reasoning_content", "reasoning"] {
            if let Some(t) = delta[campo].as_str().filter(|t| !t.is_empty()) {
                usciti.push(Pezzo::Pensiero(t.to_string()));
            }
        }
        if let Some(t) = delta["content"].as_str() {
            usciti.extend(separatore.aggiungi(t));
        }

        for p in usciti {
            pezzi_ricevuti += 1;
            primo_token.get_or_insert_with(Instant::now);
            if !inoltra(&tx, &mut fase, p).await {
                return;
            }
        }
    }
    for p in separatore.fine() {
        if !inoltra(&tx, &mut fase, p).await {
            return;
        }
    }

    // 4. Metriche misurate qui, verso LM Studio (proposta DA-16).
    let fine = Instant::now();
    let token = token_generati.unwrap_or(pezzi_ricevuti);
    let ttft_ms = primo_token.map(|p| (p - inizio).as_millis() as i64);
    let token_al_secondo = primo_token.and_then(|p| {
        let secondi = (fine - p).as_secs_f64();
        (secondi > 0.0).then(|| ((token as f64 / secondi) * 10.0).round() / 10.0)
    });
    invia(&tx, "metrics", json!({
        "ttft_ms": ttft_ms,
        "token_al_secondo": token_al_secondo,
        "token_generati": token,
        "durata_ms": (fine - inizio).as_millis() as i64,
    }))
    .await;
    invia(&tx, "done", json!({})).await;
}

/// Inoltra un pezzo all'app, emettendo prima l'evento `fase` se cambia.
async fn inoltra(tx: &Canale, fase: &mut &'static str, pezzo: Pezzo) -> bool {
    let (nuova_fase, nome, testo) = match pezzo {
        Pezzo::Pensiero(t) => ("ragionamento", "thinking_delta", t),
        Pezzo::Testo(t) => ("scrittura", "text_delta", t),
    };
    if *fase != nuova_fase {
        *fase = nuova_fase;
        if !invia(tx, "fase", json!({"fase": nuova_fase})).await {
            return false;
        }
    }
    invia(tx, nome, json!({"testo": testo})).await
}

#[cfg(test)]
mod test {
    use super::*;

    #[test]
    fn modelli_esclude_embedding_e_legge_capacita() {
        let lm = json!({"models": [
            {"type": "llm", "key": "a", "display_name": "A", "loaded_instances": [{"id": "x"}],
             "capabilities": {"trained_for_tool_use": true,
                              "reasoning": {"allowed_options": ["off", "on"], "default": "on"}}},
            {"type": "llm", "key": "b", "display_name": "B", "loaded_instances": [],
             "capabilities": {"trained_for_tool_use": false}},
            {"type": "embedding", "key": "e", "display_name": "E", "loaded_instances": []},
        ]});
        let v = converti_modelli(&lm);
        let m = v["modelli"].as_array().unwrap();
        assert_eq!(m.len(), 2);
        assert_eq!(m[0]["caricato"], true);
        assert_eq!(m[0]["ragionamento"]["livelli"], json!(["off", "on"]));
        assert_eq!(m[0]["ragionamento"]["predefinito"], "on");
        assert_eq!(m[1]["caricato"], false);
        assert_eq!(m[1]["supporta_strumenti"], false);
        assert_eq!(m[1]["ragionamento"], Value::Null);
    }

    #[test]
    fn livelli_on_off_tradotti() {
        assert_eq!(traduci_livello(Some("off")), Some("none".to_string()));
        assert_eq!(traduci_livello(Some("on")), None);
        assert_eq!(traduci_livello(None), None);
        assert_eq!(traduci_livello(Some("high")), Some("high".to_string()));
    }

    #[test]
    fn think_spezzato_tra_pezzi() {
        let mut s = SeparatoreThink::default();
        let mut tutti = Vec::new();
        for p in ["<thi", "nk>penso", " ancora</th", "ink>Ciao", " <", "b"] {
            tutti.extend(s.aggiungi(p));
        }
        tutti.extend(s.fine());
        assert_eq!(tutti, vec![
            Pezzo::Pensiero("penso".into()),
            Pezzo::Pensiero(" ancora".into()),
            Pezzo::Testo("Ciao".into()),
            Pezzo::Testo(" ".into()),
            Pezzo::Testo("<b".into()),
        ]);
    }

    #[test]
    fn testo_senza_tag_passa_intatto() {
        let mut s = SeparatoreThink::default();
        assert_eq!(s.aggiungi("2 < 3, ok"), vec![Pezzo::Testo("2 < 3, ok".into())]);
    }
}
