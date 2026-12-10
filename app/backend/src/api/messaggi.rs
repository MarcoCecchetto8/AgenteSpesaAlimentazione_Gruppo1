// POST /api/conversazioni/{id}/messaggi: l'unico endpoint che risponde con uno
// stream (SSE) invece di un JSON.
use super::leggi_json;
use crate::errori::ErroreApp;
use crate::generazione;
use crate::stato::StatoApp;
use axum::body::Bytes;
use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::response::sse::{Event, KeepAlive, Sse};
use futures_util::Stream;
use serde::Deserialize;
use std::convert::Infallible;
use std::time::Duration;
use tokio_stream::wrappers::ReceiverStream;
use tokio_stream::StreamExt;

/// Corpo della richiesta: `{"testo": "..."}`.
#[derive(Deserialize)]
struct NuovoMessaggio {
    testo: String,
}

pub async fn invia(
    State(stato): State<StatoApp>,
    Path(id): Path<String>,
    corpo: Bytes,
) -> Result<Sse<impl Stream<Item = Result<Event, Infallible>>>, ErroreApp> {
    let richiesta: NuovoMessaggio = leggi_json(&corpo)?;

    // `avvia` controlla tutto PRIMA di restituire il canale: conversazione
    // inesistente (404), testo vuoto (422), generazione già in corso (409).
    // Se fallisce, il `?` esce da qui con un normale errore JSON e lo stream
    // non viene mai aperto: il browser vede un codice HTTP di errore, non un
    // 200 con dentro un evento di errore.
    let canale = generazione::avvia(stato, id, richiesta.testo).await?;

    // Il task di generazione scrive nel canale; qui lo trasformiamo in un flusso
    // asincrono (`ReceiverStream`) e ogni EventoApp diventa un evento SSE:
    //   event: <nome>\ndata: <json>\n\n
    // `Infallible` = questo flusso non produce mai errori.
    // Se il task termina senza inviare `fine` (es. panic), il canale si chiude e
    // lo stream HTTP finisce: il frontend considera interrotto uno stream che
    // finisce senza `fine`.
    let flusso = ReceiverStream::new(canale).map(|ev| {
        Ok::<Event, Infallible>(Event::default().event(ev.nome()).data(ev.dati_json()))
    });

    // Ogni 15 s senza eventi Axum invia un commento SSE (`: ...`) che il browser
    // ignora ma che tiene viva la connessione: proxy e browser non la chiudono
    // durante un lungo ragionamento del modello.
    Ok(Sse::new(flusso).keep_alive(KeepAlive::new().interval(Duration::from_secs(15))))
}

/// POST /api/conversazioni/{id}/interrompi: pulsante «Ferma» dell'interfaccia.
/// 204 = richiesta accolta: lo stream della risposta si chiude da solo poco dopo
/// con `errore` (codice `interrotto`) e `fine`. 409 se non c'è niente da fermare.
pub async fn interrompi(
    State(stato): State<StatoApp>,
    Path(id): Path<String>,
) -> Result<StatusCode, ErroreApp> {
    generazione::interrompi(&stato, &id)?;
    Ok(StatusCode::NO_CONTENT)
}
