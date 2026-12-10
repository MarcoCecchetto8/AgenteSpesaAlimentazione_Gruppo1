use crate::config::Config;
use sqlx::SqlitePool;
use std::sync::{Arc, Mutex};
use tokio::sync::Notify;

/// Stato condiviso da tutti gli handler. Axum ne clona una copia per ogni
/// richiesta: per questo ogni campo è economico da clonare (pool, Arc, Client).
#[derive(Clone)]
pub struct StatoApp {
    pub db: SqlitePool,
    pub config: Arc<Config>,
    pub http: reqwest::Client,
    /// La risposta in corso (se c'è): al massimo una in tutta l'app.
    pub generazione_attiva: Arc<Mutex<Option<GenerazioneAttiva>>>,
}

/// Cosa sappiamo della generazione in corso.
#[derive(Clone)]
pub struct GenerazioneAttiva {
    pub conversazione_id: String,
    /// Il "campanello" per fermarla: l'endpoint `interrompi` lo suona
    /// (`notify_one`), il task della generazione lo ascolta (`notified`).
    /// Uno nuovo per ogni turno: un clic arrivato tardi non può fermare il turno dopo.
    pub ferma: Arc<Notify>,
}

impl GenerazioneAttiva {
    pub fn new(conversazione_id: &str) -> Self {
        GenerazioneAttiva {
            conversazione_id: conversazione_id.to_string(),
            ferma: Arc::new(Notify::new()),
        }
    }
}

impl StatoApp {
    /// Id della conversazione che sta generando (se c'è). Il lock dura solo il
    /// tempo di copiare l'id: un MutexGuard non va mai tenuto attraverso un `.await`.
    pub fn conversazione_in_generazione(&self) -> Option<String> {
        self.generazione_attiva
            .lock()
            .unwrap()
            .as_ref()
            .map(|g| g.conversazione_id.clone())
    }
}
