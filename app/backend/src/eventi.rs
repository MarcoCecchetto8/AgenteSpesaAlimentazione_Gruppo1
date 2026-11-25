// Gli eventi PROPRI dell'app (design §7.1). Sono lo schema dello stream verso
// il browser e pilotano anche le scritture nel DB. Non dipendono dal formato
// dell'agente: quello lo conosce solo `agente.rs`.
use crate::modelli_dati::FonteDati;
use serde::Serialize;
use serde_json::Value;

/// Tipo di un passaggio (ADR-006). In JSON diventa `caricamento_modello`, ecc.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum TipoPassaggio {
    CaricamentoModello,
    LetturaPrompt,
    Ragionamento,
    Strumento,
    Scrittura,
}

/// Come è finito un passaggio.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum StatoPassaggio {
    Ok,
    Errore,
}

/// Un evento dello stream verso il browser.
/// `untagged`: nel JSON compaiono solo i campi della variante, senza il nome
/// della variante. Il nome dell'evento va nella riga SSE `event:` (vedi `nome`).
#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(untagged)]
pub enum EventoApp {
    Avvio {
        messaggio_utente_id: String,
        messaggio_assistente_id: String,
        titolo: String,
    },
    PassaggioInizio {
        passaggio_id: String,
        tipo: TipoPassaggio,
        inizio_ms: i64,
        // `skip_serializing_if`: se è `None` il campo non compare nel JSON.
        #[serde(skip_serializing_if = "Option::is_none")]
        strumento_nome: Option<String>,
        /// Id che accoppia `tool_start` e `tool_end` (design §6).
        #[serde(skip_serializing_if = "Option::is_none")]
        strumento_invocazione_id: Option<String>,
        #[serde(skip_serializing_if = "Option::is_none")]
        argomenti: Option<Value>,
    },
    PassaggioDelta {
        passaggio_id: String,
        testo: String,
    },
    PassaggioFine {
        passaggio_id: String,
        stato: StatoPassaggio,
        durata_ms: i64,
        #[serde(skip_serializing_if = "Option::is_none")]
        esito: Option<Value>,
    },
    TestoDelta {
        testo: String,
    },
    Fonti {
        fonti: Vec<FonteDati>,
    },
    Metriche {
        modello_id: String,
        #[serde(skip_serializing_if = "Option::is_none")]
        livello_ragionamento: Option<String>,
        #[serde(skip_serializing_if = "Option::is_none")]
        ttft_ms: Option<i64>,
        #[serde(skip_serializing_if = "Option::is_none")]
        token_al_secondo: Option<f64>,
        #[serde(skip_serializing_if = "Option::is_none")]
        token_generati: Option<i64>,
        #[serde(skip_serializing_if = "Option::is_none")]
        durata_ms: Option<i64>,
    },
    Errore {
        codice: String,
        messaggio: String,
    },
    Fine {
        /// "completato" oppure "errore".
        stato: String,
    },
}

impl EventoApp {
    /// Nome dell'evento SSE (riga `event:`).
    pub fn nome(&self) -> &'static str {
        match self {
            EventoApp::Avvio { .. } => "avvio",
            EventoApp::PassaggioInizio { .. } => "passaggio_inizio",
            EventoApp::PassaggioDelta { .. } => "passaggio_delta",
            EventoApp::PassaggioFine { .. } => "passaggio_fine",
            EventoApp::TestoDelta { .. } => "testo_delta",
            EventoApp::Fonti { .. } => "fonti",
            EventoApp::Metriche { .. } => "metriche",
            EventoApp::Errore { .. } => "errore",
            EventoApp::Fine { .. } => "fine",
        }
    }

    /// I dati dell'evento come testo JSON (riga `data:`).
    pub fn dati_json(&self) -> String {
        // Serializzare queste struct non può fallire (niente chiavi non testuali).
        serde_json::to_string(self).expect("serializzazione di EventoApp")
    }
}

#[cfg(test)]
mod test {
    use super::*;

    #[test]
    fn nome_e_dati_senza_tag() {
        let e = EventoApp::PassaggioInizio {
            passaggio_id: "m-p0".into(),
            tipo: TipoPassaggio::LetturaPrompt,
            inizio_ms: 100,
            strumento_nome: None,
            strumento_invocazione_id: None,
            argomenti: None,
        };
        assert_eq!(e.nome(), "passaggio_inizio");
        assert_eq!(
            e.dati_json(),
            r#"{"passaggio_id":"m-p0","tipo":"lettura_prompt","inizio_ms":100}"#
        );
    }

    #[test]
    fn fine_ha_solo_lo_stato() {
        let e = EventoApp::Fine { stato: "completato".into() };
        assert_eq!(e.nome(), "fine");
        assert_eq!(e.dati_json(), r#"{"stato":"completato"}"#);
    }
}
