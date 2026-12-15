// Funzioni di aiuto condivise dai test di integrazione.
// Questo modulo è compilato dentro OGNI file di test, e ognuno usa solo alcune
// funzioni: senza questo permesso le altre darebbero un avviso `dead_code`.
#![allow(dead_code)]

use app::config::Config;
use app::db;
use app::stato::StatoApp;
use axum::body::Body;
use axum::http::{Request, StatusCode};
use axum::Router;
use http_body_util::BodyExt;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tower::ServiceExt;

/// Crea uno stato per i test: DB SQLite su file in una cartella temporanea
/// (sparisce quando il `TempDir` restituito viene distrutto), già migrato
/// (stesso `db::connetti` del programma vero) e con timeout brevi.
pub async fn stato_di_test(agente_url: &str) -> (StatoApp, tempfile::TempDir) {
    stato_di_test_con_lm_studio(agente_url, "http://127.0.0.1:9").await
}

/// Come `stato_di_test`, scegliendo anche dove sta "LM Studio" (di solito un finto).
pub async fn stato_di_test_con_lm_studio(
    agente_url: &str,
    lm_studio_url: &str,
) -> (StatoApp, tempfile::TempDir) {
    let cartella = tempfile::tempdir().unwrap();
    let url = format!("sqlite://{}", cartella.path().join("test.db").display());
    let db = db::connetti(&url).await.unwrap();

    let config = Config {
        porta: 0,
        database_url: String::new(),
        agente_url: agente_url.to_string(),
        timeout_connessione: Duration::from_secs(1),
        timeout_primo_evento: Duration::from_secs(2),
        timeout_inattivita: Duration::from_secs(1),
        timeout_totale: Duration::from_secs(5),
        cartella_statica: PathBuf::from("./static"),
        lm_studio_url: lm_studio_url.to_string(),
        modello_embedding: "text-embedding-bge-m3".to_string(),
    };
    let stato = StatoApp {
        db,
        config: Arc::new(config),
        // connect_timeout: se l'agente è spento l'errore arriva in fretta (CONS-06c);
        // è qui perché sulla singola richiesta il timeout di connessione non si imposta.
        http: reqwest::Client::builder()
            .connect_timeout(Duration::from_secs(1))
            .build()
            .unwrap(),
        generazione_attiva: Arc::new(Mutex::new(None)),
    };
    (stato, cartella)
}

/// Esegue una richiesta sul router e restituisce (codice HTTP, corpo JSON).
pub async fn chiama(router: Router, req: Request<Body>) -> (StatusCode, serde_json::Value) {
    let risposta = router.oneshot(req).await.unwrap();
    let codice = risposta.status();
    let byte = risposta.into_body().collect().await.unwrap().to_bytes();
    // Corpo vuoto (es. 204) -> null. Altrimenti deve essere JSON valido:
    // se non lo è, il test deve fallire con un messaggio chiaro, non nascondere l'errore.
    let json = if byte.is_empty() {
        serde_json::Value::Null
    } else {
        serde_json::from_slice(&byte)
            .unwrap_or_else(|e| panic!("il corpo non è JSON valido ({e}): {byte:?}"))
    };
    (codice, json)
}

/// Richiesta GET senza corpo.
pub fn get(percorso: &str) -> Request<Body> {
    Request::builder().uri(percorso).body(Body::empty()).unwrap()
}

/// Avvia l'agente finto su una porta libera (porta 0 = la sceglie il sistema
/// operativo) e restituisce l'URL base, es. `http://127.0.0.1:41234`.
/// `ritardo_ms` è la pausa tra un evento e l'altro (serve ai test sui timeout).
pub async fn avvia_mock_con_ritardo(ritardo_ms: u64) -> String {
    let ascolto = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let indirizzo = ascolto.local_addr().unwrap();
    // Il server gira in un task a parte: il test intanto continua a fare richieste.
    tokio::spawn(async move {
        axum::serve(ascolto, app::mock::router(ritardo_ms)).await.unwrap();
    });
    format!("http://{indirizzo}")
}

/// Agente finto senza ritardi: i test restano veloci.
pub async fn avvia_mock() -> String {
    avvia_mock_con_ritardo(0).await
}

/// Come `chiama`, ma per le risposte SSE: restituisce (codice, content-type,
/// corpo come testo). Legge il corpo fino in fondo: lo stream finisce da solo
/// dopo l'evento `fine`, quindi il test non resta appeso.
pub async fn chiama_stream(router: Router, req: Request<Body>) -> (StatusCode, String, String) {
    let risposta = router.oneshot(req).await.unwrap();
    let codice = risposta.status();
    let tipo = risposta
        .headers()
        .get("content-type")
        .map(|v| v.to_str().unwrap().to_string())
        .unwrap_or_default();
    let byte = risposta.into_body().collect().await.unwrap().to_bytes();
    (codice, tipo, String::from_utf8(byte.to_vec()).unwrap())
}

/// Richiesta POST con corpo JSON (testo già serializzato).
pub fn post_json(percorso: &str, corpo: &str) -> Request<Body> {
    Request::builder()
        .method("POST")
        .uri(percorso)
        .header("content-type", "application/json")
        .body(Body::from(corpo.to_string()))
        .unwrap()
}
