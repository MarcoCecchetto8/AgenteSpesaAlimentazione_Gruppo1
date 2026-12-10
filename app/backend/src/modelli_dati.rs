// Strutture dati dell'app: righe del database e corpi JSON.
// `FromRow` = sqlx sa riempire la struct da una riga (colonna -> campo con lo stesso nome).
// `Serialize` = serde sa trasformarla in JSON per il frontend.
use serde::{Deserialize, Deserializer, Serialize};
use sqlx::FromRow;

#[derive(Debug, Clone, Serialize, FromRow)]
pub struct Conversazione {
    pub id: String,
    pub titolo: String,
    pub titolo_manuale: bool,
    pub modello_id: Option<String>,
    pub livello_ragionamento: Option<String>,
    pub creata_il: String,
    pub aggiornata_il: String,
}

/// Versione ridotta per l'elenco nella barra laterale.
#[derive(Debug, Clone, Serialize, FromRow)]
pub struct ConversazioneSintesi {
    pub id: String,
    pub titolo: String,
    pub aggiornata_il: String,
    pub modello_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, FromRow)]
pub struct Passaggio {
    pub id: String,
    pub posizione: i64,
    pub tipo: String,
    pub stato: String,
    pub inizio_ms: i64,
    pub durata_ms: Option<i64>,
    pub testo: Option<String>,
    pub strumento_nome: Option<String>,
    pub strumento_invocazione_id: Option<String>,
    pub argomenti_json: Option<String>,
    pub esito_json: Option<String>,
}

#[derive(Debug, Clone, Serialize, FromRow)]
pub struct Fonte {
    pub id: String,
    pub posizione: i64,
    pub documento: String,
    pub direttiva: Option<String>,
    pub sezione: Option<String>,
    pub pagina: Option<i64>,
    pub url: Option<String>,
    pub chunk_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, FromRow)]
pub struct Messaggio {
    pub id: String,
    pub conversazione_id: String,
    pub posizione: i64,
    pub ruolo: String,
    pub contenuto: String,
    pub stato: String,
    pub errore_codice: Option<String>,
    pub errore_messaggio: Option<String>,
    pub modello_id: Option<String>,
    pub livello_ragionamento: Option<String>,
    pub ttft_ms: Option<i64>,
    pub durata_ms: Option<i64>,
    pub token_al_secondo: Option<f64>,
    pub token_generati: Option<i64>,
    pub creato_il: String,
    // Non sono colonne di `messaggi`: sqlx le lascia vuote (Vec::new()),
    // le riempie poi `db::leggi_conversazione` con due query separate.
    #[sqlx(skip)]
    pub passaggi: Vec<Passaggio>,
    #[sqlx(skip)]
    pub fonti: Vec<Fonte>,
}

/// Conversazione + tutti i suoi messaggi. `flatten` mette i campi della
/// conversazione allo stesso livello di `messaggi` nel JSON.
#[derive(Debug, Clone, Serialize)]
pub struct ConversazioneCompleta {
    #[serde(flatten)]
    pub conversazione: Conversazione,
    pub messaggi: Vec<Messaggio>,
}

/// Distingue "campo assente" (`None`: non toccare) da "campo null"
/// (`Some(None)`: azzera). Serde da solo darebbe `None` in entrambi i casi,
/// quindi se il campo c'è lo leggiamo come Option e lo avvolgiamo in `Some`.
fn assente_o_null<'de, D>(deserializer: D) -> Result<Option<Option<String>>, D::Error>
where
    D: Deserializer<'de>,
{
    Option::<String>::deserialize(deserializer).map(Some)
}

/// Corpo di PATCH /api/conversazioni/{id}.
#[derive(Debug, Clone, Deserialize)]
pub struct ModificaConversazione {
    pub titolo: Option<String>,
    #[serde(default, deserialize_with = "assente_o_null")]
    pub modello_id: Option<Option<String>>,
    #[serde(default, deserialize_with = "assente_o_null")]
    pub livello_ragionamento: Option<Option<String>>,
}

/// Un messaggio come serve per ricostruire la cronologia da mandare all'agente.
#[derive(Debug, Clone, FromRow)]
pub struct MessaggioStorico {
    pub id: String,
    pub ruolo: String,
    pub contenuto: String,
    pub stato: String,
    // Non è una colonna: la riempie `db::messaggi_per_cronologia`, solo per le
    // risposte completate dell'assistente (campo `strumenti` del contratto).
    #[sqlx(skip)]
    pub strumenti: Vec<StrumentoStorico>,
}

/// Un passaggio di tipo `strumento` di un messaggio già salvato: le tre colonne
/// di `passaggi` che servono per dire all'agente quali strumenti ha usato
/// (adr-014-strumenti-nella-cronologia).
#[derive(Debug, Clone, FromRow)]
pub struct StrumentoStorico {
    pub strumento_nome: Option<String>,
    pub argomenti_json: Option<String>,
    pub esito_json: Option<String>,
}

/// Risultato di `db::inizia_turno`: gli id nuovi e i dati per avviare la generazione.
#[derive(Debug, Clone)]
pub struct Turno {
    pub messaggio_utente_id: String,
    pub messaggio_assistente_id: String,
    pub titolo: String,
    pub modello_id: Option<String>,
    pub livello_ragionamento: Option<String>,
}

/// Passaggio da inserire (l'id lo decide chi chiama).
#[derive(Debug, Clone)]
pub struct PassaggioDaSalvare {
    pub id: String,
    pub posizione: i64,
    pub tipo: String,
    pub stato: String,
    pub inizio_ms: i64,
    pub durata_ms: Option<i64>,
    pub testo: Option<String>,
    pub strumento_nome: Option<String>,
    pub strumento_invocazione_id: Option<String>,
    pub argomenti_json: Option<String>,
    pub esito_json: Option<String>,
}

/// Fonte come arriva dall'agente (senza id e posizione: li assegna `db`).
// `PartialEq` serve ai test, che confrontano gli eventi con `assert_eq!`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct FonteDati {
    pub documento: String,
    #[serde(default)]
    pub direttiva: Option<String>,
    #[serde(default)]
    pub sezione: Option<String>,
    #[serde(default)]
    pub pagina: Option<i64>,
    #[serde(default)]
    pub url: Option<String>,
    #[serde(default)]
    pub chunk_id: Option<String>,
}

/// Metriche di una risposta, tutte opzionali (l'agente può non fornirle).
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct MetricheDati {
    #[serde(default)]
    pub ttft_ms: Option<i64>,
    #[serde(default)]
    pub token_al_secondo: Option<f64>,
    #[serde(default)]
    pub token_generati: Option<i64>,
    #[serde(default)]
    pub durata_ms: Option<i64>,
}
