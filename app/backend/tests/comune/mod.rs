// Funzioni di aiuto condivise dai test di integrazione.
use app::config::Config;
use app::stato::StatoApp;
use axum::body::Body;
use axum::http::{Request, StatusCode};
use axum::Router;
use http_body_util::BodyExt;
use sqlx::sqlite::{SqliteConnectOptions, SqlitePoolOptions};
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tower::ServiceExt;

/// Crea uno stato per i test: DB SQLite su file in una cartella temporanea
/// (sparisce quando il `TempDir` restituito viene distrutto) e timeout brevi.
pub async fn stato_di_test(agente_url: &str) -> (StatoApp, tempfile::TempDir) {
    let cartella = tempfile::tempdir().unwrap();
    let opzioni = SqliteConnectOptions::new()
        .filename(cartella.path().join("test.db"))
        .create_if_missing(true);
    let db = SqlitePoolOptions::new().connect_with(opzioni).await.unwrap();

    let config = Config {
        porta: 0,
        database_url: String::new(),
        agente_url: agente_url.to_string(),
        timeout_connessione: Duration::from_secs(1),
        timeout_primo_evento: Duration::from_secs(2),
        timeout_inattivita: Duration::from_secs(1),
        timeout_totale: Duration::from_secs(5),
        cartella_statica: PathBuf::from("./static"),
    };
    let stato = StatoApp {
        db,
        config: Arc::new(config),
        http: reqwest::Client::new(),
        generazione_attiva: Arc::new(Mutex::new(None)),
    };
    (stato, cartella)
}

/// Esegue una richiesta sul router e restituisce (codice HTTP, corpo JSON).
pub async fn chiama(router: Router, req: Request<Body>) -> (StatusCode, serde_json::Value) {
    let risposta = router.oneshot(req).await.unwrap();
    let codice = risposta.status();
    let byte = risposta.into_body().collect().await.unwrap().to_bytes();
    // Corpo vuoto (es. 204) -> null, altrimenti JSON.
    let json = serde_json::from_slice(&byte).unwrap_or(serde_json::Value::Null);
    (codice, json)
}

/// Richiesta GET senza corpo.
pub fn get(percorso: &str) -> Request<Body> {
    Request::builder().uri(percorso).body(Body::empty()).unwrap()
}
