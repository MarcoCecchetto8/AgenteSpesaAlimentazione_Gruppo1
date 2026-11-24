use crate::api;
use crate::stato::StatoApp;
use axum::routing::get;
use axum::Router;

/// Costruisce il router con tutte le rotte `/api/*`.
/// (I file statici del frontend si aggiungono nel Task 10.)
pub fn router(stato: StatoApp) -> Router {
    Router::new()
        .route("/api/salute", get(api::salute::salute))
        .with_state(stato)
}
