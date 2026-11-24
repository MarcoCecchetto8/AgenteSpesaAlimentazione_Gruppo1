use crate::agente;
use crate::stato::StatoApp;
use axum::extract::State;
use axum::Json;
use serde_json::{json, Value};

/// GET /api/salute: il backend risponde, quindi "backend" è sempre "ok".
pub async fn salute(State(stato): State<StatoApp>) -> Json<Value> {
    // Il lock si tiene il tempo di clonare il valore e poi si rilascia
    // (non si deve tenere il lock attraverso un `.await`).
    let attiva = stato.generazione_attiva.lock().unwrap().clone();
    // Controllo reale dell'agente (timeout di 2 s dentro `agente::salute`).
    let agente_vivo = agente::salute(&stato.http, &stato.config.agente_url).await;
    Json(json!({
        "backend": "ok",
        "agente": if agente_vivo { "ok" } else { "irraggiungibile" },
        "generazione_attiva": attiva,
    }))
}
