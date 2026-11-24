use crate::stato::StatoApp;
use axum::extract::State;
use axum::Json;
use serde_json::{json, Value};

/// GET /api/salute: il backend risponde, quindi "backend" è sempre "ok".
pub async fn salute(State(stato): State<StatoApp>) -> Json<Value> {
    // Il lock si tiene il tempo di clonare il valore e poi si rilascia.
    let attiva = stato.generazione_attiva.lock().unwrap().clone();
    Json(json!({
        "backend": "ok",
        // Il controllo reale dell'agente arriva nel Task 4.
        "agente": "irraggiungibile",
        "generazione_attiva": attiva,
    }))
}
