use crate::agente;
use crate::lmstudio;
use crate::stato::StatoApp;
use axum::extract::State;
use axum::Json;
use serde_json::{json, Value};

/// GET /api/salute: il backend risponde, quindi "backend" è sempre "ok".
pub async fn salute(State(stato): State<StatoApp>) -> Json<Value> {
    // Il lock si tiene il tempo di copiare l'id e poi si rilascia
    // (non si deve tenere il lock attraverso un `.await`).
    let attiva = stato.conversazione_in_generazione();
    // Due controlli via rete, ognuno con al massimo 2 s di attesa. `tokio::join!`
    // li fa partire INSIEME e aspetta entrambi: se agente e LM Studio sono spenti
    // la risposta arriva in 2 s, non in 4.
    let (agente_vivo, embedding) = tokio::join!(
        agente::salute(&stato.http, &stato.config.agente_url),
        lmstudio::stato_embedding(&stato.http, &stato.config.lm_studio_url, &stato.config.modello_embedding),
    );
    Json(json!({
        "backend": "ok",
        "agente": if agente_vivo { "ok" } else { "irraggiungibile" },
        "generazione_attiva": attiva,
        // Modello di embedding del RAG in LM Studio (adr-032): l'interfaccia
        // mostra una fascia di avviso se è "mancante" o "non_caricato".
        "embedding": embedding,
        "modello_embedding": stato.config.modello_embedding,
    }))
}
