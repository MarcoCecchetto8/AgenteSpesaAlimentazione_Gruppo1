use crate::api;
use crate::stato::StatoApp;
use axum::routing::{get, post};
use axum::Router;

/// Costruisce il router con tutte le rotte `/api/*`.
/// (I file statici del frontend si aggiungono nel Task 10.)
pub fn router(stato: StatoApp) -> Router {
    Router::new()
        .route("/api/salute", get(api::salute::salute))
        // Più metodi sullo stesso percorso si concatenano con `.post(...)` ecc.
        .route(
            "/api/conversazioni",
            get(api::conversazioni::elenca).post(api::conversazioni::crea),
        )
        // In axum 0.8 i parametri di percorso si scrivono `{id}`.
        .route(
            "/api/conversazioni/{id}",
            get(api::conversazioni::leggi)
                .patch(api::conversazioni::modifica)
                .delete(api::conversazioni::elimina),
        )
        .route("/api/conversazioni/{id}/messaggi", post(api::messaggi::invia))
        .route("/api/modelli", get(api::modelli::elenca))
        .with_state(stato)
}
