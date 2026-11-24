// Handler delle rotte /api/conversazioni. Ogni handler fa tre cose: legge i dati
// dalla richiesta (estrattori), chiama una funzione di `db`, traduce il risultato
// in risposta HTTP. Niente SQL qui: sta tutto in db.rs.
use crate::db;
use crate::errori::ErroreApp;
use crate::modelli_dati::*;
use crate::stato::StatoApp;
use axum::body::Bytes;
use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::Json;
use serde::de::DeserializeOwned;
use serde::Deserialize;

/// Lunghezza massima del titolo, in caratteri.
const TITOLO_MAX: usize = 100;

/// Corpo (opzionale) di POST /api/conversazioni.
/// `#[serde(default)]` = se un campo manca nel JSON resta `None`.
#[derive(Debug, Default, Deserialize)]
struct NuovaConversazione {
    #[serde(default)]
    modello_id: Option<String>,
    #[serde(default)]
    livello_ragionamento: Option<String>,
}

/// Messaggio standard quando l'id non corrisponde a nessuna conversazione.
fn non_trovata() -> ErroreApp {
    ErroreApp::NonTrovato("Conversazione non trovata".to_string())
}

/// Interpreta il corpo grezzo come JSON del tipo `T` (qualunque struct che serde sa
/// leggere: `DeserializeOwned` è l'unico requisito). Lo facciamo noi, invece di usare
/// l'estrattore `Json<T>`, perché `Json` rifiuta le richieste sbagliate con un testo
/// semplice: noi vogliamo sempre il formato `{"errore": {...}}` (422 `non_valido`).
fn leggi_json<T: DeserializeOwned>(corpo: &Bytes) -> Result<T, ErroreApp> {
    serde_json::from_slice(corpo)
        .map_err(|e| ErroreApp::NonValido(format!("Corpo della richiesta non valido: {e}")))
}

/// GET /api/conversazioni: elenco per la barra laterale.
pub async fn elenca(
    State(stato): State<StatoApp>,
) -> Result<Json<Vec<ConversazioneSintesi>>, ErroreApp> {
    Ok(Json(db::elenca_conversazioni(&stato.db).await?))
}

/// POST /api/conversazioni: crea una conversazione vuota.
///
/// Il corpo è facoltativo (anche `curl -X POST` nudo deve funzionare). L'estrattore
/// `Json<T>` rifiuterebbe una richiesta senza content-type, quindi leggiamo il corpo
/// grezzo (`Bytes`, che accetta sempre) e lo interpretiamo noi: vuoto = valori di default.
/// `Bytes` consuma il corpo, perciò deve essere l'ULTIMO argomento.
pub async fn crea(
    State(stato): State<StatoApp>,
    corpo: Bytes,
) -> Result<(StatusCode, Json<Conversazione>), ErroreApp> {
    let richiesta: NuovaConversazione = if corpo.iter().all(|b| b.is_ascii_whitespace()) {
        NuovaConversazione::default()
    } else {
        leggi_json(&corpo)?
    };

    // Il modello scelto dal client vince; altrimenti si eredita (modello + livello)
    // da quello usato più di recente, così la nuova chat parte "come l'ultima".
    // Se il corpo ha `livello_ragionamento` ma non `modello_id`, vince il livello
    // ereditato: un livello ha senso solo insieme al suo modello.
    let (modello, livello) = match richiesta.modello_id {
        Some(modello) => (Some(modello), richiesta.livello_ragionamento),
        None => match db::ultimo_modello_usato(&stato.db).await? {
            Some((modello, livello)) => (Some(modello), livello),
            None => (None, richiesta.livello_ragionamento),
        },
    };

    let nuova = db::crea_conversazione(&stato.db, modello.as_deref(), livello.as_deref()).await?;
    // 201 Created: è stata creata una risorsa nuova.
    Ok((StatusCode::CREATED, Json(nuova)))
}

/// GET /api/conversazioni/{id}: conversazione con messaggi, passaggi e fonti.
pub async fn leggi(
    State(stato): State<StatoApp>,
    Path(id): Path<String>,
) -> Result<Json<ConversazioneCompleta>, ErroreApp> {
    // `ok_or_else` trasforma `None` (id sconosciuto) in un errore 404.
    let completa = db::leggi_conversazione(&stato.db, &id)
        .await?
        .ok_or_else(non_trovata)?;
    Ok(Json(completa))
}

/// PATCH /api/conversazioni/{id}: rinomina e/o cambia modello e livello.
pub async fn modifica(
    State(stato): State<StatoApp>,
    Path(id): Path<String>,
    corpo: Bytes,
) -> Result<Json<Conversazione>, ErroreApp> {
    let mut modifica: ModificaConversazione = leggi_json(&corpo)?;
    if let Some(titolo) = &modifica.titolo {
        let pulito = titolo.trim();
        // `chars().count()` conta i caratteri; `len()` conterebbe i byte
        // ("è" pesa 2 byte ma è 1 carattere).
        if pulito.is_empty() || pulito.chars().count() > TITOLO_MAX {
            return Err(ErroreApp::NonValido(format!(
                "Il titolo deve contenere da 1 a {TITOLO_MAX} caratteri"
            )));
        }
        // Salviamo il titolo senza spazi ai bordi.
        modifica.titolo = Some(pulito.to_string());
    }

    let aggiornata = db::aggiorna_conversazione(&stato.db, &id, &modifica)
        .await?
        .ok_or_else(non_trovata)?;
    Ok(Json(aggiornata))
}

/// DELETE /api/conversazioni/{id}: elimina con cascata. 204 = fatto, nessun corpo.
pub async fn elimina(
    State(stato): State<StatoApp>,
    Path(id): Path<String>,
) -> Result<StatusCode, ErroreApp> {
    // Copiamo il valore e rilasciamo subito il lock: un MutexGuard non va tenuto
    // attraverso un `.await` (bloccherebbe gli altri handler e il compilatore protesta).
    let in_generazione = stato.generazione_attiva.lock().unwrap().clone();
    if in_generazione.as_deref() == Some(id.as_str()) {
        return Err(ErroreApp::Conflitto(
            "Risposta in corso: attendi la fine prima di eliminare la conversazione".to_string(),
        ));
    }

    if db::elimina_conversazione(&stato.db, &id).await? {
        Ok(StatusCode::NO_CONTENT)
    } else {
        Err(non_trovata())
    }
}
