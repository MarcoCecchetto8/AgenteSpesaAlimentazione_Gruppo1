use crate::errori::ErroreApp;
use axum::body::Bytes;
use serde::de::DeserializeOwned;

pub mod conversazioni;
pub mod messaggi;
pub mod modelli;
pub mod salute;

/// Interpreta il corpo grezzo come JSON del tipo `T` (qualunque struct che serde sa
/// leggere: `DeserializeOwned` è l'unico requisito). Lo facciamo noi, invece di usare
/// l'estrattore `Json<T>`, perché `Json` rifiuta le richieste sbagliate con un testo
/// semplice: noi vogliamo sempre il formato `{"errore": {...}}` (422 `non_valido`).
/// `pub(crate)` = usabile da tutti i file dell'app, ma non dall'esterno.
pub(crate) fn leggi_json<T: DeserializeOwned>(corpo: &Bytes) -> Result<T, ErroreApp> {
    serde_json::from_slice(corpo)
        .map_err(|e| ErroreApp::NonValido(format!("Corpo della richiesta non valido: {e}")))
}
