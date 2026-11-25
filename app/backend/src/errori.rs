use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use axum::Json;
use serde_json::json;

/// Tutti gli errori che un handler può restituire.
/// Ogni variante porta il messaggio da mostrare.
#[derive(Debug)]
pub enum ErroreApp {
    NonTrovato(String),
    Conflitto(String),
    NonValido(String),
    AgenteNonRaggiungibile(String),
    Interno(String),
}

/// Trasforma l'errore in risposta HTTP: stato + corpo
/// `{"errore": {"codice": ..., "messaggio": ...}}`.
impl IntoResponse for ErroreApp {
    fn into_response(self) -> Response {
        let (stato, codice, messaggio) = match self {
            ErroreApp::NonTrovato(m) => (StatusCode::NOT_FOUND, "non_trovato", m),
            ErroreApp::Conflitto(m) => (StatusCode::CONFLICT, "conflitto", m),
            ErroreApp::NonValido(m) => (StatusCode::UNPROCESSABLE_ENTITY, "non_valido", m),
            ErroreApp::AgenteNonRaggiungibile(m) => {
                (StatusCode::BAD_GATEWAY, "agente_non_raggiungibile", m)
            }
            ErroreApp::Interno(m) => (StatusCode::INTERNAL_SERVER_ERROR, "interno", m),
        };
        let corpo = json!({ "errore": { "codice": codice, "messaggio": messaggio } });
        (stato, Json(corpo)).into_response()
    }
}

/// Permette di usare `?` su una query sqlx dentro un handler:
/// l'errore del DB diventa `Interno`. Il dettaglio tecnico (query, percorsi,
/// vincoli) va solo nei log: all'utente mostriamo un testo fisso e non
/// facciamo trapelare la struttura interna.
impl From<sqlx::Error> for ErroreApp {
    fn from(e: sqlx::Error) -> Self {
        tracing::error!("errore del database: {e}");
        ErroreApp::Interno("Errore interno del server.".to_string())
    }
}

#[cfg(test)]
mod test {
    use super::*;

    #[test]
    fn errore_sqlx_non_trapela_il_dettaglio() {
        let e: ErroreApp = sqlx::Error::RowNotFound.into();
        match e {
            ErroreApp::Interno(m) => assert_eq!(m, "Errore interno del server."),
            altro => panic!("variante inattesa: {altro:?}"),
        }
    }
}
