use crate::api;
use crate::errori::ErroreApp;
use crate::stato::StatoApp;
use axum::routing::{any, get, post};
use axum::Router;
use tower_http::services::{ServeDir, ServeFile};

/// Risposta per i percorsi `/api/...` che non esistono: 404 nel formato JSON
/// dell'app (senza questa rotta cadrebbero su index.html, vedi `router`).
async fn api_non_trovata() -> ErroreApp {
    ErroreApp::NonTrovato("percorso API inesistente".to_string())
}

/// Costruisce il router: le rotte `/api/*` e, per tutto il resto, i file
/// statici del frontend (COM-08: un solo container serve API e interfaccia).
pub fn router(stato: StatoApp) -> Router {
    // Cartella con il frontend compilato (`npm run build`).
    let cartella = stato.config.cartella_statica.clone();
    // ServeDir serve i file esistenti (JS, CSS, ...). Se il file non esiste,
    // risponde con index.html: così il frontend gestisce da solo i suoi percorsi.
    let statici = ServeDir::new(&cartella).fallback(ServeFile::new(cartella.join("index.html")));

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
        .route("/api/conversazioni/{id}/interrompi", post(api::messaggi::interrompi))
        .route("/api/modelli", get(api::modelli::elenca))
        // Le rotte esatte sopra hanno la precedenza su questo jolly: qui arrivano
        // solo i percorsi /api sconosciuti, che devono dare 404 JSON.
        .route("/api/{*resto}", any(api_non_trovata))
        // Tutto il resto (/, /assets/..., percorsi del frontend) -> file statici.
        .fallback_service(statici)
        .with_state(stato)
}
