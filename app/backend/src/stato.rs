use crate::config::Config;
use sqlx::SqlitePool;
use std::sync::{Arc, Mutex};

/// Stato condiviso da tutti gli handler. Axum ne clona una copia per ogni
/// richiesta: per questo ogni campo è economico da clonare (pool, Arc, Client).
#[derive(Clone)]
pub struct StatoApp {
    pub db: SqlitePool,
    pub config: Arc<Config>,
    pub http: reqwest::Client,
    /// Id della conversazione con una risposta in corso (se c'è).
    pub generazione_attiva: Arc<Mutex<Option<String>>>,
}
