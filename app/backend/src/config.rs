use std::path::PathBuf;
use std::time::Duration;

/// Configurazione letta dalle variabili d'ambiente (con valori di default).
pub struct Config {
    pub porta: u16,
    pub database_url: String,
    pub agente_url: String,
    pub timeout_connessione: Duration,
    pub timeout_primo_evento: Duration,
    pub timeout_inattivita: Duration,
    pub timeout_totale: Duration,
    pub cartella_statica: PathBuf,
    /// LM Studio sull'host, SENZA /v1. Serve solo a controllare che il modello di
    /// embedding del RAG ci sia, per avvisare l'utente (adr-032-avviso-modello-embedding).
    pub lm_studio_url: String,
    /// Il modello di embedding che il RAG si aspetta (stessa variabile del RAG).
    pub modello_embedding: String,
}

/// Legge una variabile testuale; se manca usa il default.
fn testo(nome: &str, default: &str) -> String {
    std::env::var(nome).unwrap_or_else(|_| default.to_string())
}

/// Legge una variabile numerica. Se il valore non è un numero, l'errore
/// contiene il nome della variabile, così si capisce cosa correggere.
fn numero(nome: &str, default: u64) -> Result<u64, String> {
    match std::env::var(nome) {
        Err(_) => Ok(default),
        Ok(valore) => valore
            .parse::<u64>()
            .map_err(|_| format!("{nome} deve essere un numero intero, trovato '{valore}'")),
    }
}

impl Config {
    pub fn da_env() -> Result<Config, String> {
        let porta = numero("APP_PORTA", 8080)?;
        let porta = u16::try_from(porta)
            .map_err(|_| format!("APP_PORTA fuori intervallo (0-65535): {porta}"))?;
        Ok(Config {
            porta,
            database_url: testo("DATABASE_URL", "sqlite:///data/conversazioni.db"),
            agente_url: testo("AGENTE_URL", "http://agente:8000"),
            timeout_connessione: Duration::from_secs(numero("TIMEOUT_CONNESSIONE_S", 5)?),
            timeout_primo_evento: Duration::from_secs(numero("TIMEOUT_PRIMO_EVENTO_S", 180)?),
            timeout_inattivita: Duration::from_secs(numero("TIMEOUT_INATTIVITA_S", 120)?),
            timeout_totale: Duration::from_secs(numero("TIMEOUT_TOTALE_S", 600)?),
            cartella_statica: PathBuf::from(testo("APP_CARTELLA_STATICA", "./static")),
            lm_studio_url: testo("LM_STUDIO_URL", "http://host.docker.internal:1234"),
            modello_embedding: testo("EMBEDDING_MODEL", "text-embedding-bge-m3"),
        })
    }
}
