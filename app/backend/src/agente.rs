// Tutto ciò che riguarda il formato dell'agente sta QUI e solo qui (design C4):
// gli eventi dell'agente, il parsing, il client HTTP e il `Traduttore` che li
// converte negli eventi dell'app (`eventi.rs`). Se il contratto cambia, si
// modifica solo questo file.
use crate::config::Config;
use crate::cronologia::MessaggioAgente;
use crate::errori::ErroreApp;
use crate::eventi::{EventoApp, StatoPassaggio, TipoPassaggio};
use crate::modelli_dati::FonteDati;
use eventsource_stream::Eventsource;
use futures_util::{Stream, StreamExt};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::time::Duration;

// ---------------------------------------------------------------------------
// Eventi dell'agente (contratto-app-agente, proposta v0.1)
// ---------------------------------------------------------------------------

/// Un evento SSE dell'agente. Il nome dell'evento SSE è il "tipo"; `analizza_evento`
/// lo infila nel JSON come campo `tipo` e serde sceglie la variante
/// (`tag = "tipo"`). `ts_ms` è il momento dell'evento (ms dall'epoca).
#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(tag = "tipo", rename_all = "snake_case")]
pub enum EventoAgente {
    Fase {
        fase: String,
        #[serde(default)]
        ts_ms: i64,
    },
    ThinkingDelta {
        testo: String,
        #[serde(default)]
        ts_ms: i64,
    },
    TextDelta {
        testo: String,
        #[serde(default)]
        ts_ms: i64,
    },
    ToolStart {
        invocazione_id: String,
        nome: String,
        #[serde(default)]
        argomenti: Value,
        #[serde(default)]
        ts_ms: i64,
    },
    ToolEnd {
        invocazione_id: String,
        nome: String,
        /// "ok" | "errore" | "vuoto"
        esito: String,
        #[serde(default)]
        risultato_sintesi: Option<String>,
        #[serde(default)]
        errore: Option<String>,
        #[serde(default)]
        ts_ms: i64,
    },
    Sources {
        fonti: Vec<FonteDati>,
        #[serde(default)]
        ts_ms: i64,
    },
    Metrics {
        #[serde(default)]
        ttft_ms: Option<i64>,
        #[serde(default)]
        token_al_secondo: Option<f64>,
        #[serde(default)]
        token_generati: Option<i64>,
        #[serde(default)]
        durata_ms: Option<i64>,
        #[serde(default)]
        ts_ms: i64,
    },
    Error {
        codice: String,
        messaggio: String,
        #[serde(default)]
        ts_ms: i64,
    },
    Done {
        #[serde(default)]
        ts_ms: i64,
    },
    /// Tipo di evento che questa versione dell'app non conosce: si ignora,
    /// così un agente più nuovo non rompe l'app.
    #[serde(other)]
    Sconosciuto,
}

impl EventoAgente {
    /// Il `ts_ms` dell'evento (0 per `Sconosciuto`, che non lo porta).
    fn ts_ms(&self) -> i64 {
        match self {
            EventoAgente::Fase { ts_ms, .. }
            | EventoAgente::ThinkingDelta { ts_ms, .. }
            | EventoAgente::TextDelta { ts_ms, .. }
            | EventoAgente::ToolStart { ts_ms, .. }
            | EventoAgente::ToolEnd { ts_ms, .. }
            | EventoAgente::Sources { ts_ms, .. }
            | EventoAgente::Metrics { ts_ms, .. }
            | EventoAgente::Error { ts_ms, .. }
            | EventoAgente::Done { ts_ms } => *ts_ms,
            EventoAgente::Sconosciuto => 0,
        }
    }
}

/// Trasforma (nome evento SSE, testo JSON dei dati) in un `EventoAgente`.
/// Errore (come testo) se il JSON è malformato o non è un oggetto.
pub fn analizza_evento(nome: &str, dati: &str) -> Result<EventoAgente, String> {
    let valore: Value =
        serde_json::from_str(dati).map_err(|e| format!("JSON non valido nell'evento '{nome}': {e}"))?;
    let Value::Object(mut oggetto) = valore else {
        return Err(format!("i dati dell'evento '{nome}' non sono un oggetto JSON"));
    };
    // Aggiungiamo il nome come campo `tipo`: è quello che serde usa come tag.
    oggetto.insert("tipo".to_string(), Value::String(nome.to_string()));
    // `ts_ms` dovrebbe essere un intero, ma Python con `time.time() * 1000`
    // produce un decimale e serde non lo leggerebbe come `i64`: ogni evento
    // verrebbe scartato. Lo leggiamo come f64 e lo tronchiamo. Se manca usiamo
    // l'istante di ricezione (con 0 il cronometro del browser darebbe valori assurdi).
    let ts_ms = oggetto
        .get("ts_ms")
        .and_then(|v| v.as_f64())
        .map(|f| f as i64)
        .unwrap_or_else(|| chrono::Utc::now().timestamp_millis());
    oggetto.insert("ts_ms".to_string(), Value::from(ts_ms));
    serde_json::from_value(Value::Object(oggetto))
        .map_err(|e| format!("evento '{nome}' non conforme al contratto: {e}"))
}

// ---------------------------------------------------------------------------
// Richiesta e modelli
// ---------------------------------------------------------------------------

/// Versione del contratto app-agente che questa app parla.
pub const VERSIONE_CONTRATTO: &str = "0.1";

/// Corpo di `POST /chat` verso l'agente.
#[derive(Debug, Clone, Serialize)]
pub struct RichiestaChat {
    pub versione: String,
    pub modello: String,
    pub livello_ragionamento: Option<String>,
    pub messaggi: Vec<MessaggioAgente>,
}

impl RichiestaChat {
    /// Costruisce la richiesta con la versione del contratto: chi chiama non
    /// deve conoscere il formato dell'agente.
    pub fn new(
        modello: String,
        livello_ragionamento: Option<String>,
        messaggi: Vec<MessaggioAgente>,
    ) -> Self {
        RichiestaChat {
            versione: VERSIONE_CONTRATTO.to_string(),
            modello,
            livello_ragionamento,
            messaggi,
        }
    }
}

/// Livelli di ragionamento ammessi da un modello e quello predefinito.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct RagionamentoAgente {
    pub livelli: Vec<String>,
    pub predefinito: String,
}

/// Un modello dell'elenco `GET /models`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ModelloAgente {
    pub id: String,
    pub nome: String,
    pub caricato: bool,
    pub supporta_strumenti: bool,
    pub ragionamento: Option<RagionamentoAgente>,
}

/// Forma della risposta di `GET /models`: `{"modelli": [...]}`.
#[derive(Deserialize)]
struct RispostaModelli {
    modelli: Vec<ModelloAgente>,
}

// ---------------------------------------------------------------------------
// Client HTTP
// ---------------------------------------------------------------------------

/// L'agente è vivo? `GET /health` con timeout di 2 secondi: la usa /api/salute,
/// che non deve restare appesa se l'agente non risponde.
pub async fn salute(http: &reqwest::Client, agente_url: &str) -> bool {
    let risposta = http
        .get(format!("{agente_url}/health"))
        .timeout(Duration::from_secs(2))
        .send()
        .await;
    match risposta {
        Ok(r) => r.status().is_success(),
        Err(_) => false,
    }
}

/// Testo mostrato all'utente per ogni problema di comunicazione con l'agente.
pub const MESSAGGIO_AGENTE_NON_RAGGIUNGIBILE: &str =
    "L'agente non è raggiungibile. Verifica che i servizi siano avviati.";

/// Costruisce l'errore con il testo canonico e scrive il dettaglio tecnico
/// (reqwest, stato HTTP...) nei log: all'utente non serve, a noi sì.
fn non_raggiungibile(dettaglio: String) -> ErroreApp {
    tracing::warn!("agente non raggiungibile: {dettaglio}");
    ErroreApp::AgenteNonRaggiungibile(MESSAGGIO_AGENTE_NON_RAGGIUNGIBILE.to_string())
}

/// `GET /models`. Ogni problema (agente spento, errore HTTP, risposta
/// illeggibile) diventa `AgenteNonRaggiungibile` (-> 502): per il browser
/// significa "l'elenco non è disponibile ora".
pub async fn elenco_modelli(
    http: &reqwest::Client,
    agente_url: &str,
) -> Result<Vec<ModelloAgente>, ErroreApp> {
    let risposta = http
        .get(format!("{agente_url}/models"))
        // Timeout totale: qui la risposta è breve (un elenco), a differenza della chat.
        .timeout(Duration::from_secs(10))
        .send()
        .await
        .map_err(|e| non_raggiungibile(format!("richiesta /models fallita: {e}")))?;
    if !risposta.status().is_success() {
        return Err(non_raggiungibile(format!("/models ha risposto {}", risposta.status())));
    }
    let corpo: RispostaModelli = risposta
        .json()
        .await
        .map_err(|e| non_raggiungibile(format!("/models illeggibile: {e}")))?;
    Ok(corpo.modelli)
}

/// `POST /chat`: apre la connessione e restituisce il flusso di eventi.
/// - Il timeout di connessione è quello del `reqwest::Client` condiviso
///   (`connect_timeout`, impostato dove il client viene creato): su una
///   singola richiesta non si può impostare. Niente timeout totale: lo stream
///   può durare minuti; i timeout tra eventi li gestisce chi consuma il flusso.
/// - Errori di connessione e risposte non 2xx -> `AgenteNonRaggiungibile`
///   (messaggio canonico per l'utente; il dettaglio va nei log).
pub async fn avvia_chat(
    http: &reqwest::Client,
    config: &Config,
    richiesta: &RichiestaChat,
) -> Result<impl Stream<Item = Result<EventoAgente, String>>, ErroreApp> {
    let risposta = http
        .post(format!("{}/chat", config.agente_url))
        .json(richiesta)
        .send()
        .await
        .map_err(|e| non_raggiungibile(format!("richiesta /chat fallita: {e}")))?;
    if !risposta.status().is_success() {
        return Err(non_raggiungibile(format!("/chat ha risposto {}", risposta.status())));
    }
    // I byte della risposta -> eventi SSE (nome + dati) -> `EventoAgente`.
    let flusso = risposta.bytes_stream().eventsource().map(|evento| match evento {
        Ok(ev) => analizza_evento(&ev.event, &ev.data),
        Err(e) => Err(format!("errore nello stream dell'agente: {e}")),
    });
    Ok(flusso)
}

// ---------------------------------------------------------------------------
// Traduttore: eventi dell'agente -> eventi dell'app (design §7.2)
// ---------------------------------------------------------------------------

/// Passaggio di fase attualmente aperto (al massimo uno).
struct FaseAperta {
    passaggio_id: String,
    tipo: TipoPassaggio,
    inizio_ms: i64,
}

/// Passaggio di strumento aperto (ce ne possono essere più d'uno insieme).
struct StrumentoAperto {
    invocazione_id: String,
    passaggio_id: String,
    inizio_ms: i64,
}

/// Tiene lo stato di UN turno di risposta e traduce un evento alla volta.
pub struct Traduttore {
    messaggio_id: String,
    modello_id: String,
    livello: Option<String>,
    prossima_posizione: usize,
    fase_aperta: Option<FaseAperta>,
    strumenti_aperti: Vec<StrumentoAperto>,
    /// Ultimo `ts_ms` visto: serve a dare una durata ai passaggi chiusi da `interrompi`.
    ultimo_ts: i64,
    concluso: bool,
}

impl Traduttore {
    pub fn new(messaggio_id: &str, modello_id: &str, livello: Option<&str>) -> Self {
        Traduttore {
            messaggio_id: messaggio_id.to_string(),
            modello_id: modello_id.to_string(),
            livello: livello.map(|l| l.to_string()),
            prossima_posizione: 0,
            fase_aperta: None,
            strumenti_aperti: Vec::new(),
            ultimo_ts: 0,
            concluso: false,
        }
    }

    /// Vero dopo `error`/`done` o dopo `interrompi`: da lì in poi non si traduce più nulla.
    pub fn concluso(&self) -> bool {
        self.concluso
    }

    /// Traduce un evento dell'agente in zero o più eventi dell'app.
    pub fn traduci(&mut self, ev: EventoAgente) -> Vec<EventoApp> {
        if self.concluso {
            return Vec::new();
        }
        if !matches!(ev, EventoAgente::Sconosciuto) {
            self.ultimo_ts = ev.ts_ms();
        }
        match ev {
            // `fase: strumento` si ignora (§7.2 regola 1); anche una fase
            // sconosciuta si ignora (stessa logica dell'evento sconosciuto).
            EventoAgente::Fase { fase, ts_ms } => match tipo_da_fase(&fase) {
                Some(tipo) => self.apri_fase(tipo, ts_ms),
                None => Vec::new(),
            },
            // Se non c'è un ragionamento aperto lo apriamo noi (regola 3).
            // Se è aperta un'altra fase (es. lettura_prompt), si chiude: una alla volta.
            EventoAgente::ThinkingDelta { testo, ts_ms } => {
                let mut out = Vec::new();
                let ragionamento_aperto = matches!(
                    &self.fase_aperta,
                    Some(f) if f.tipo == TipoPassaggio::Ragionamento
                );
                if !ragionamento_aperto {
                    out = self.apri_fase(TipoPassaggio::Ragionamento, ts_ms);
                }
                let passaggio_id = match &self.fase_aperta {
                    Some(f) => f.passaggio_id.clone(),
                    None => return out, // impossibile: l'abbiamo appena aperta
                };
                out.push(EventoApp::PassaggioDelta { passaggio_id, testo });
                out
            }
            // Regola 4: text_delta è sempre risposta finale. Il design non dice
            // cosa fare se non c'è una fase `scrittura` aperta: scelta più
            // semplice, si inoltra comunque il testo senza aprire passaggi.
            EventoAgente::TextDelta { testo, .. } => vec![EventoApp::TestoDelta { testo }],
            EventoAgente::ToolStart { invocazione_id, nome, argomenti, ts_ms } => {
                let passaggio_id = self.nuovo_passaggio_id();
                self.strumenti_aperti.push(StrumentoAperto {
                    invocazione_id: invocazione_id.clone(),
                    passaggio_id: passaggio_id.clone(),
                    inizio_ms: ts_ms,
                });
                vec![EventoApp::PassaggioInizio {
                    passaggio_id,
                    tipo: TipoPassaggio::Strumento,
                    inizio_ms: ts_ms,
                    strumento_nome: Some(nome),
                    strumento_invocazione_id: Some(invocazione_id),
                    argomenti: if argomenti.is_null() { None } else { Some(argomenti) },
                }]
            }
            EventoAgente::ToolEnd { invocazione_id, nome, esito, risultato_sintesi, errore, ts_ms } => {
                let stato = if esito == "errore" { StatoPassaggio::Errore } else { StatoPassaggio::Ok };
                // Un errore dello strumento NON è un errore del turno (regola 5).
                let mut esito_json = serde_json::Map::new();
                esito_json.insert("esito".to_string(), Value::String(esito));
                if let Some(s) = risultato_sintesi {
                    esito_json.insert("risultato_sintesi".to_string(), Value::String(s));
                }
                if let Some(e) = errore {
                    esito_json.insert("errore".to_string(), Value::String(e));
                }
                let esito_json = Some(Value::Object(esito_json));

                // Cerchiamo lo strumento aperto con lo stesso id (accoppiamento per id).
                let posizione = self
                    .strumenti_aperti
                    .iter()
                    .position(|s| s.invocazione_id == invocazione_id);
                match posizione {
                    Some(i) => {
                        let aperto = self.strumenti_aperti.remove(i);
                        vec![EventoApp::PassaggioFine {
                            passaggio_id: aperto.passaggio_id,
                            stato,
                            durata_ms: durata(aperto.inizio_ms, ts_ms),
                            esito: esito_json,
                        }]
                    }
                    // tool_end senza tool_start: passaggio creato già chiuso, durata 0.
                    None => {
                        let passaggio_id = self.nuovo_passaggio_id();
                        vec![
                            EventoApp::PassaggioInizio {
                                passaggio_id: passaggio_id.clone(),
                                tipo: TipoPassaggio::Strumento,
                                inizio_ms: ts_ms,
                                strumento_nome: Some(nome),
                                strumento_invocazione_id: Some(invocazione_id),
                                argomenti: None,
                            },
                            EventoApp::PassaggioFine {
                                passaggio_id,
                                stato,
                                durata_ms: 0,
                                esito: esito_json,
                            },
                        ]
                    }
                }
            }
            EventoAgente::Sources { fonti, .. } => vec![EventoApp::Fonti { fonti }],
            EventoAgente::Metrics { ttft_ms, token_al_secondo, token_generati, durata_ms, .. } => {
                vec![EventoApp::Metriche {
                    modello_id: self.modello_id.clone(),
                    livello_ragionamento: self.livello.clone(),
                    ttft_ms,
                    token_al_secondo,
                    token_generati,
                    durata_ms,
                }]
            }
            // Errore fatale del turno: si chiude tutto con errore e si conclude.
            EventoAgente::Error { codice, messaggio, ts_ms } => {
                self.chiudi_con_errore(&codice, &messaggio, ts_ms)
            }
            // Fine normale: la fase aperta è ok, gli strumenti rimasti aperti sono errori.
            EventoAgente::Done { ts_ms } => {
                let mut out = self.chiudi_tutto(ts_ms, StatoPassaggio::Ok);
                out.push(EventoApp::Fine { stato: "completato".to_string() });
                self.concluso = true;
                out
            }
            EventoAgente::Sconosciuto => Vec::new(),
        }
    }

    /// Chiude il turno dall'esterno (timeout, stream chiuso senza `done`...):
    /// stessi eventi di un `error` dell'agente. Non fa nulla se già concluso.
    pub fn interrompi(&mut self, codice: &str, messaggio: &str) -> Vec<EventoApp> {
        if self.concluso {
            return Vec::new();
        }
        // Il tempo passato dall'ultimo evento (anche minuti, in caso di timeout)
        // va contato nella durata dei passaggi: usiamo l'ora attuale, ma mai
        // prima dell'ultimo `ts_ms` visto (gli orologi di app e agente possono differire).
        let ts = self.ultimo_ts.max(chrono::Utc::now().timestamp_millis());
        self.chiudi_con_errore(codice, messaggio, ts)
    }

    // --- funzioni di aiuto (private) ---

    fn nuovo_passaggio_id(&mut self) -> String {
        let id = format!("{}-p{}", self.messaggio_id, self.prossima_posizione);
        self.prossima_posizione += 1;
        id
    }

    /// Chiude la fase aperta (se c'è) e ne apre una nuova.
    fn apri_fase(&mut self, tipo: TipoPassaggio, ts_ms: i64) -> Vec<EventoApp> {
        let mut out = Vec::new();
        if let Some(fine) = self.chiudi_fase(ts_ms, StatoPassaggio::Ok) {
            out.push(fine);
        }
        let passaggio_id = self.nuovo_passaggio_id();
        self.fase_aperta = Some(FaseAperta {
            passaggio_id: passaggio_id.clone(),
            tipo,
            inizio_ms: ts_ms,
        });
        out.push(EventoApp::PassaggioInizio {
            passaggio_id,
            tipo,
            inizio_ms: ts_ms,
            strumento_nome: None,
            strumento_invocazione_id: None,
            argomenti: None,
        });
        out
    }

    /// Chiude la fase aperta, se c'è.
    fn chiudi_fase(&mut self, ts_ms: i64, stato: StatoPassaggio) -> Option<EventoApp> {
        // `take()` toglie il valore dall'Option lasciando `None` al suo posto.
        self.fase_aperta.take().map(|f| EventoApp::PassaggioFine {
            passaggio_id: f.passaggio_id,
            stato,
            durata_ms: durata(f.inizio_ms, ts_ms),
            esito: None,
        })
    }

    /// Chiude la fase (con `stato_fase`) e tutti gli strumenti aperti (sempre `errore`).
    fn chiudi_tutto(&mut self, ts_ms: i64, stato_fase: StatoPassaggio) -> Vec<EventoApp> {
        let mut out = Vec::new();
        if let Some(fine) = self.chiudi_fase(ts_ms, stato_fase) {
            out.push(fine);
        }
        // `drain(..)` svuota il vettore restituendo gli elementi uno a uno.
        for s in self.strumenti_aperti.drain(..) {
            out.push(EventoApp::PassaggioFine {
                passaggio_id: s.passaggio_id,
                stato: StatoPassaggio::Errore,
                durata_ms: durata(s.inizio_ms, ts_ms),
                esito: None,
            });
        }
        out
    }

    /// Chiude tutto con errore, poi `errore` + `fine(errore)`, e conclude.
    fn chiudi_con_errore(&mut self, codice: &str, messaggio: &str, ts_ms: i64) -> Vec<EventoApp> {
        let mut out = self.chiudi_tutto(ts_ms, StatoPassaggio::Errore);
        out.push(EventoApp::Errore {
            codice: codice.to_string(),
            messaggio: messaggio.to_string(),
        });
        out.push(EventoApp::Fine { stato: "errore".to_string() });
        self.concluso = true;
        out
    }
}

/// Durata tra due istanti; mai negativa (gli orologi possono non essere perfetti).
fn durata(inizio_ms: i64, fine_ms: i64) -> i64 {
    (fine_ms - inizio_ms).max(0)
}

/// Fase dell'agente -> tipo di passaggio. `strumento` e le fasi sconosciute -> `None`.
fn tipo_da_fase(fase: &str) -> Option<TipoPassaggio> {
    match fase {
        "caricamento_modello" => Some(TipoPassaggio::CaricamentoModello),
        "lettura_prompt" => Some(TipoPassaggio::LetturaPrompt),
        "ragionamento" => Some(TipoPassaggio::Ragionamento),
        "scrittura" => Some(TipoPassaggio::Scrittura),
        _ => None,
    }
}

#[cfg(test)]
mod test {
    use super::*;
    use serde_json::json;

    // --- helper per costruire eventi a mano ---
    fn fase(nome: &str, ts: i64) -> EventoAgente {
        EventoAgente::Fase { fase: nome.to_string(), ts_ms: ts }
    }
    fn tool_start(id: &str, nome: &str, ts: i64) -> EventoAgente {
        EventoAgente::ToolStart {
            invocazione_id: id.to_string(),
            nome: nome.to_string(),
            argomenti: json!({"x": 1}),
            ts_ms: ts,
        }
    }
    fn tool_end(id: &str, nome: &str, esito: &str, ts: i64) -> EventoAgente {
        EventoAgente::ToolEnd {
            invocazione_id: id.to_string(),
            nome: nome.to_string(),
            esito: esito.to_string(),
            risultato_sintesi: None,
            errore: None,
            ts_ms: ts,
        }
    }
    fn nuovo() -> Traduttore {
        Traduttore::new("m", "modello-x", Some("medium"))
    }
    fn inizio(id: &str, tipo: TipoPassaggio, ms: i64) -> EventoApp {
        EventoApp::PassaggioInizio {
            passaggio_id: id.to_string(),
            tipo,
            inizio_ms: ms,
            strumento_nome: None,
            strumento_invocazione_id: None,
            argomenti: None,
        }
    }
    fn fine(id: &str, stato: StatoPassaggio, durata_ms: i64) -> EventoApp {
        EventoApp::PassaggioFine { passaggio_id: id.to_string(), stato, durata_ms, esito: None }
    }
    /// Id dei passaggi chiusi, nell'ordine, con lo stato.
    fn chiusi(eventi: &[EventoApp]) -> Vec<(String, StatoPassaggio)> {
        eventi
            .iter()
            .filter_map(|e| match e {
                EventoApp::PassaggioFine { passaggio_id, stato, .. } => {
                    Some((passaggio_id.clone(), *stato))
                }
                _ => None,
            })
            .collect()
    }

    #[test]
    fn fase_chiude_la_precedente() {
        let mut t = nuovo();
        let mut out = t.traduci(fase("lettura_prompt", 100));
        out.extend(t.traduci(fase("ragionamento", 300)));
        assert_eq!(
            out,
            vec![
                inizio("m-p0", TipoPassaggio::LetturaPrompt, 100),
                fine("m-p0", StatoPassaggio::Ok, 200),
                inizio("m-p1", TipoPassaggio::Ragionamento, 300),
            ]
        );
    }

    #[test]
    fn fase_strumento_ignorata() {
        let mut t = nuovo();
        assert_eq!(t.traduci(fase("strumento", 100)), vec![]);
    }

    // L'interfaccia mostra nell'etichetta del passaggio il primo argomento di tipo testo
    // (es. «cerca_prodotto · Oro Saiwa»): l'ordine scelto dall'agente deve arrivare intatto,
    // non riordinato in ordine alfabetico (altrimenti comparirebbe «biscotti»).
    #[test]
    fn argomenti_conservano_l_ordine_dell_agente() {
        let dati = r#"{"invocazione_id":"i1","nome":"cerca_prodotto","argomenti":{"nome":"Oro Saiwa","categoria":"biscotti"}}"#;
        match analizza_evento("tool_start", dati).unwrap() {
            EventoAgente::ToolStart { argomenti, .. } => {
                assert_eq!(argomenti.to_string(), r#"{"nome":"Oro Saiwa","categoria":"biscotti"}"#);
            }
            altro => panic!("atteso tool_start, arrivato {altro:?}"),
        }
    }

    #[test]
    fn strumenti_paralleli() {
        let mut t = nuovo();
        t.traduci(fase("ragionamento", 0)); // p0 resta aperta per tutto il test
        let a = t.traduci(tool_start("a", "verifica_allergeni", 10));
        let b = t.traduci(tool_start("b", "verifica_allergeni", 20));
        // Dopo la fase p0 le posizioni degli strumenti sono p1 (a) e p2 (b).
        assert!(matches!(&a[0], EventoApp::PassaggioInizio { passaggio_id, .. } if passaggio_id == "m-p1"));
        assert!(matches!(&b[0], EventoApp::PassaggioInizio { passaggio_id, .. } if passaggio_id == "m-p2"));
        let fb = t.traduci(tool_end("b", "verifica_allergeni", "ok", 50));
        let fa = t.traduci(tool_end("a", "verifica_allergeni", "ok", 70));
        assert_eq!(chiusi(&fb), vec![("m-p2".to_string(), StatoPassaggio::Ok)]);
        assert_eq!(chiusi(&fa), vec![("m-p1".to_string(), StatoPassaggio::Ok)]);
        assert!(matches!(&fb[0], EventoApp::PassaggioFine { durata_ms: 30, .. }));
        assert!(matches!(&fa[0], EventoApp::PassaggioFine { durata_ms: 60, .. }));
        // La fase ragionamento è ancora aperta: si chiude solo con `done`.
        let fine_turno = t.traduci(EventoAgente::Done { ts_ms: 100 });
        assert_eq!(chiusi(&fine_turno), vec![("m-p0".to_string(), StatoPassaggio::Ok)]);
    }

    #[test]
    fn thinking_senza_fase_apre_ragionamento() {
        let mut t = nuovo();
        let out = t.traduci(EventoAgente::ThinkingDelta { testo: "hmm".into(), ts_ms: 5 });
        assert_eq!(
            out,
            vec![
                inizio("m-p0", TipoPassaggio::Ragionamento, 5),
                EventoApp::PassaggioDelta { passaggio_id: "m-p0".into(), testo: "hmm".into() },
            ]
        );
        // Il delta successivo va nello stesso passaggio, senza riaprirlo.
        let out = t.traduci(EventoAgente::ThinkingDelta { testo: "!".into(), ts_ms: 6 });
        assert_eq!(
            out,
            vec![EventoApp::PassaggioDelta { passaggio_id: "m-p0".into(), testo: "!".into() }]
        );
    }

    #[test]
    fn thinking_dentro_ragionamento_aperto_si_accoda() {
        let mut t = nuovo();
        t.traduci(fase("ragionamento", 0));
        let out = t.traduci(EventoAgente::ThinkingDelta { testo: "x".into(), ts_ms: 1 });
        assert_eq!(
            out,
            vec![EventoApp::PassaggioDelta { passaggio_id: "m-p0".into(), testo: "x".into() }]
        );
    }

    #[test]
    fn text_delta_diventa_testo_delta() {
        let mut t = nuovo();
        let out = t.traduci(EventoAgente::TextDelta { testo: "ciao".into(), ts_ms: 1 });
        assert_eq!(out, vec![EventoApp::TestoDelta { testo: "ciao".into() }]);
    }

    #[test]
    fn tool_end_errore_non_e_fatale() {
        let mut t = nuovo();
        t.traduci(tool_start("a", "cerca_prodotto", 10));
        let out = t.traduci(tool_end("a", "cerca_prodotto", "errore", 40));
        assert_eq!(out.len(), 1);
        assert!(matches!(
            &out[0],
            EventoApp::PassaggioFine { stato: StatoPassaggio::Errore, durata_ms: 30, .. }
        ));
        assert!(!out.iter().any(|e| matches!(e, EventoApp::Errore { .. })));
        assert!(!t.concluso());
    }

    #[test]
    fn error_fatale() {
        let mut t = nuovo();
        t.traduci(fase("ragionamento", 0));
        t.traduci(tool_start("a", "cerca_prodotto", 10));
        let out = t.traduci(EventoAgente::Error {
            codice: "lm_studio".into(),
            messaggio: "spento".into(),
            ts_ms: 50,
        });
        assert_eq!(
            chiusi(&out),
            vec![
                ("m-p0".to_string(), StatoPassaggio::Errore),
                ("m-p1".to_string(), StatoPassaggio::Errore)
            ]
        );
        let n = out.len();
        assert_eq!(
            out[n - 2],
            EventoApp::Errore { codice: "lm_studio".into(), messaggio: "spento".into() }
        );
        assert_eq!(out[n - 1], EventoApp::Fine { stato: "errore".into() });
        assert!(t.concluso());
        // Dopo la conclusione gli eventi si ignorano.
        assert_eq!(t.traduci(EventoAgente::TextDelta { testo: "x".into(), ts_ms: 60 }), vec![]);
    }

    #[test]
    fn done_chiude_e_completa() {
        let mut t = nuovo();
        t.traduci(fase("scrittura", 0));
        t.traduci(tool_start("a", "cerca_prodotto", 10));
        let out = t.traduci(EventoAgente::Done { ts_ms: 100 });
        assert_eq!(
            out,
            vec![
                fine("m-p0", StatoPassaggio::Ok, 100),
                fine("m-p1", StatoPassaggio::Errore, 90),
                EventoApp::Fine { stato: "completato".into() },
            ]
        );
        assert!(t.concluso());
    }

    #[test]
    fn tool_end_senza_start() {
        let mut t = nuovo();
        let out = t.traduci(tool_end("z", "cerca_prodotto", "ok", 77));
        assert_eq!(out.len(), 2);
        assert!(matches!(
            &out[0],
            EventoApp::PassaggioInizio { tipo: TipoPassaggio::Strumento, inizio_ms: 77, .. }
        ));
        assert!(matches!(
            &out[1],
            EventoApp::PassaggioFine { stato: StatoPassaggio::Ok, durata_ms: 0, .. }
        ));
    }

    #[test]
    fn metrics_diventa_metriche() {
        let mut t = nuovo();
        let out = t.traduci(EventoAgente::Metrics {
            ttft_ms: Some(4100),
            token_al_secondo: Some(23.5),
            token_generati: Some(412),
            durata_ms: Some(18200),
            ts_ms: 1,
        });
        assert_eq!(
            out,
            vec![EventoApp::Metriche {
                modello_id: "modello-x".into(),
                livello_ragionamento: Some("medium".into()),
                ttft_ms: Some(4100),
                token_al_secondo: Some(23.5),
                token_generati: Some(412),
                durata_ms: Some(18200),
            }]
        );
    }

    #[test]
    fn sources_diventa_fonti() {
        let mut t = nuovo();
        let f = FonteDati {
            documento: "CREA 2018".into(),
            direttiva: None,
            sezione: Some("3.1".into()),
            pagina: Some(12),
            url: None,
            chunk_id: Some("c1".into()),
        };
        let out = t.traduci(EventoAgente::Sources { fonti: vec![f.clone()], ts_ms: 1 });
        assert_eq!(out, vec![EventoApp::Fonti { fonti: vec![f] }]);
    }

    #[test]
    fn evento_sconosciuto_non_produce_nulla() {
        let mut t = nuovo();
        assert_eq!(t.traduci(EventoAgente::Sconosciuto), vec![]);
    }

    #[test]
    fn interrompi_chiude_con_errore() {
        let mut t = nuovo();
        t.traduci(fase("ragionamento", 100));
        t.traduci(EventoAgente::ThinkingDelta { testo: "a".into(), ts_ms: 160 });
        let out = t.interrompi("timeout_agente", "L'agente non ha risposto in tempo.");
        // Gli `ts_ms` del test sono vicinissimi all'epoca (1970): "adesso" è molto
        // più avanti, quindi la durata include il tempo trascorso fino all'interruzione.
        let ora = chrono::Utc::now().timestamp_millis();
        assert!(matches!(
            &out[0],
            EventoApp::PassaggioFine { durata_ms, stato: StatoPassaggio::Errore, .. }
                if *durata_ms > 60 && *durata_ms <= ora - 100
        ));
        assert_eq!(out[2], EventoApp::Fine { stato: "errore".into() });
        assert!(t.concluso());
    }

    #[test]
    fn interrompi_dopo_concluso_non_fa_nulla() {
        let mut t = nuovo();
        t.traduci(EventoAgente::Done { ts_ms: 1 });
        assert_eq!(t.interrompi("x", "y"), vec![]);
    }

    // --- agente irraggiungibile: testo canonico (porta 9 = connessione rifiutata subito) ---

    fn testo_errore(e: ErroreApp) -> String {
        match e {
            ErroreApp::AgenteNonRaggiungibile(m) => m,
            altro => panic!("variante inattesa: {altro:?}"),
        }
    }

    #[tokio::test]
    async fn elenco_modelli_con_agente_spento_da_testo_canonico() {
        let http = reqwest::Client::new();
        let e = elenco_modelli(&http, "http://127.0.0.1:9").await.unwrap_err();
        assert_eq!(
            testo_errore(e),
            "L'agente non è raggiungibile. Verifica che i servizi siano avviati."
        );
    }

    #[tokio::test]
    async fn avvia_chat_con_agente_spento_da_testo_canonico() {
        let http = reqwest::Client::new();
        let config = Config {
            porta: 0,
            database_url: String::new(),
            agente_url: "http://127.0.0.1:9".to_string(),
            timeout_connessione: Duration::from_secs(1),
            timeout_primo_evento: Duration::from_secs(1),
            timeout_inattivita: Duration::from_secs(1),
            timeout_totale: Duration::from_secs(1),
            cartella_statica: std::path::PathBuf::from("."),
            lm_studio_url: "http://127.0.0.1:9".to_string(),
            modello_embedding: "text-embedding-bge-m3".to_string(),
        };
        let richiesta = RichiestaChat::new("m".into(), None, vec![]);
        let e = match avvia_chat(&http, &config, &richiesta).await {
            Ok(_) => panic!("doveva fallire"),
            Err(e) => e,
        };
        assert_eq!(testo_errore(e), MESSAGGIO_AGENTE_NON_RAGGIUNGIBILE);
    }

    // --- analizza_evento ---

    #[test]
    fn analizza_evento_noto() {
        let ev = analizza_evento("text_delta", r#"{"testo":"ciao","ts_ms":42}"#).unwrap();
        assert_eq!(ev, EventoAgente::TextDelta { testo: "ciao".into(), ts_ms: 42 });
    }

    #[test]
    fn analizza_tool_end_con_campi_opzionali() {
        let ev = analizza_evento(
            "tool_end",
            r#"{"invocazione_id":"a","nome":"n","esito":"vuoto","ts_ms":9}"#,
        )
        .unwrap();
        assert_eq!(
            ev,
            EventoAgente::ToolEnd {
                invocazione_id: "a".into(),
                nome: "n".into(),
                esito: "vuoto".into(),
                risultato_sintesi: None,
                errore: None,
                ts_ms: 9,
            }
        );
    }

    #[test]
    fn analizza_ts_ms_decimale() {
        // Python: time.time() * 1000 produce un decimale.
        let ev = analizza_evento("text_delta", r#"{"testo":"x","ts_ms":1764000000123.75}"#).unwrap();
        assert_eq!(ev, EventoAgente::TextDelta { testo: "x".into(), ts_ms: 1_764_000_000_123 });
    }

    #[test]
    fn analizza_ts_ms_mancante_usa_ora_di_ricezione() {
        let prima = chrono::Utc::now().timestamp_millis();
        let ev = analizza_evento("done", "{}").unwrap();
        let dopo = chrono::Utc::now().timestamp_millis();
        let EventoAgente::Done { ts_ms } = ev else { panic!("variante inattesa") };
        assert!(ts_ms >= prima && ts_ms <= dopo);
    }

    #[test]
    fn tool_start_e_end_portano_lo_stesso_id_invocazione() {
        let mut t = nuovo();
        let a = t.traduci(tool_start("inv-1", "cerca_prodotto", 10));
        assert!(matches!(
            &a[0],
            EventoApp::PassaggioInizio { strumento_invocazione_id: Some(id), .. } if id == "inv-1"
        ));
        // tool_end senza start: il passaggio creato porta l'id del tool_end.
        let b = t.traduci(tool_end("inv-2", "cerca_prodotto", "ok", 20));
        assert!(matches!(
            &b[0],
            EventoApp::PassaggioInizio { strumento_invocazione_id: Some(id), .. } if id == "inv-2"
        ));
    }

    #[test]
    fn analizza_evento_sconosciuto() {
        let ev = analizza_evento("evento_del_futuro", r#"{"a":1,"ts_ms":1}"#).unwrap();
        assert_eq!(ev, EventoAgente::Sconosciuto);
    }

    #[test]
    fn analizza_json_malformato_e_errore() {
        assert!(analizza_evento("text_delta", "{non json").is_err());
        assert!(analizza_evento("text_delta", "[1,2]").is_err());
        // Evento noto ma senza il campo obbligatorio `testo`.
        assert!(analizza_evento("text_delta", r#"{"ts_ms":1}"#).is_err());
    }
}
