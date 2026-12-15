// Il cuore dell'app (design §8): una generazione = un task in background che
// legge l'agente, salva nel DB man mano e (se il browser c'è ancora) inoltra
// gli eventi. Qui dentro vivono tre cose:
//   1. `GuardiaSlot`   - garantisce "una sola generazione alla volta";
//   2. `Registratore`  - trasforma ogni evento dell'app in scritture sul DB;
//   3. `avvia`         - valida, prepara il turno e lancia il task.
use crate::agente::{
    avvia_chat, RichiestaChat, Traduttore, MESSAGGIO_AGENTE_NON_RAGGIUNGIBILE,
};
use crate::cronologia;
use crate::db;
use crate::errori::ErroreApp;
use crate::eventi::{EventoApp, StatoPassaggio, TipoPassaggio};
use crate::modelli_dati::{MetricheDati, PassaggioDaSalvare, Turno};
use crate::stato::{GenerazioneAttiva, StatoApp};
use futures_util::StreamExt;
use serde_json::Value;
use sqlx::SqlitePool;
use std::collections::HashMap;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use tokio::sync::mpsc::{self, Sender};
use tokio::sync::Notify;
use tokio::time::{timeout_at, Instant};

const MESSAGGIO_NESSUN_MODELLO: &str = "Nessun modello selezionato: avvia LM Studio e scegli un modello";
const MESSAGGIO_TIMEOUT: &str = "L'agente non ha risposto in tempo.";
const MESSAGGIO_STREAM_INTERROTTO: &str = "La risposta si è interrotta inaspettatamente.";
const MESSAGGIO_ERRORE_INTERNO: &str = "Errore interno: non è stato possibile preparare la risposta.";
const MESSAGGIO_INTERROTTO: &str = "Risposta interrotta.";

// ---------------------------------------------------------------------------
// 1. Lo slot globale e la sua guardia
// ---------------------------------------------------------------------------

/// Finché esiste, la generazione è "in corso" in tutta l'app. Quando viene
/// distrutta (`Drop`) lo slot torna libero: succede alla fine normale del
/// task, su un errore e anche se il task va in panic, perché Rust esegue
/// `drop` anche mentre "svolge" lo stack dopo un panic.
pub struct GuardiaSlot {
    slot: Arc<Mutex<Option<GenerazioneAttiva>>>,
    /// Il campanello di questo turno (copia dell'Arc salvato nello slot).
    ferma: Arc<Notify>,
}

/// Blocca il mutex. Se un altro thread è andato in panic tenendolo (mutex
/// "avvelenato") i dati però sono ancora validi: li usiamo lo stesso, altrimenti
/// uno slot rimasto occupato non si libererebbe mai.
fn blocca(slot: &Mutex<Option<GenerazioneAttiva>>) -> MutexGuard<'_, Option<GenerazioneAttiva>> {
    slot.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Drop for GuardiaSlot {
    fn drop(&mut self) {
        *blocca(&self.slot) = None;
    }
}

/// Prova a occupare lo slot. Il lucchetto (mutex) viene tenuto solo per il
/// tempo di controllare-e-scrivere, mai attraverso un `.await`.
pub fn occupa_slot(stato: &StatoApp, conversazione_id: &str) -> Result<GuardiaSlot, ErroreApp> {
    let mut slot = blocca(&stato.generazione_attiva);
    if slot.is_some() {
        return Err(ErroreApp::Conflitto(
            "C'è già una risposta in corso: attendi che finisca.".to_string(),
        ));
    }
    let attiva = GenerazioneAttiva::new(conversazione_id);
    let ferma = attiva.ferma.clone();
    *slot = Some(attiva);
    Ok(GuardiaSlot { slot: stato.generazione_attiva.clone(), ferma })
}

/// Chiede di fermare la risposta in corso nella conversazione `conversazione_id`
/// (pulsante «Ferma» dell'interfaccia). Suona solo il campanello: il task della
/// generazione chiude da solo, salvando quello che ha già ricevuto.
/// Errore 409 se in quella conversazione non c'è nessuna risposta in corso
/// (per esempio è appena finita).
pub fn interrompi(stato: &StatoApp, conversazione_id: &str) -> Result<(), ErroreApp> {
    // Copiamo il campanello e rilasciamo subito il lucchetto.
    let ferma = blocca(&stato.generazione_attiva)
        .as_ref()
        .filter(|g| g.conversazione_id == conversazione_id)
        .map(|g| g.ferma.clone());
    match ferma {
        Some(ferma) => {
            // `notify_one` lascia un "gettone" se in quel momento nessuno sta
            // aspettando: il task lo troverà alla sua prossima attesa.
            ferma.notify_one();
            Ok(())
        }
        None => Err(ErroreApp::Conflitto(
            "Nessuna risposta in corso in questa conversazione.".to_string(),
        )),
    }
}

// ---------------------------------------------------------------------------
// 2. Il Registratore: eventi dell'app -> scritture sul DB
// ---------------------------------------------------------------------------

/// Un passaggio aperto di cui conosciamo solo l'inizio: lo scriveremo nel DB
/// quando si chiude (politica di scrittura del design §8 punto 5).
struct PassaggioAperto {
    posizione: i64,
    tipo: TipoPassaggio,
    inizio_ms: i64,
    strumento_nome: Option<String>,
    strumento_invocazione_id: Option<String>,
    argomenti: Option<Value>,
}

/// Tiene in memoria ciò che serve per scrivere nel DB al momento giusto.
pub struct Registratore {
    db: SqlitePool,
    messaggio_id: String,
    /// Testo della risposta finale accumulato finora.
    risposta: String,
    /// Passaggi aperti, per id.
    aperti: HashMap<String, PassaggioAperto>,
    /// Testo di ragionamento accumulato per ogni passaggio aperto.
    testi_passaggi: HashMap<String, String>,
    prossima_posizione: i64,
    /// Errore fatale del turno, memorizzato fino a `Fine`.
    errore: Option<(String, String)>,
}

fn tipo_come_testo(tipo: TipoPassaggio) -> &'static str {
    match tipo {
        TipoPassaggio::CaricamentoModello => "caricamento_modello",
        TipoPassaggio::LetturaPrompt => "lettura_prompt",
        TipoPassaggio::Ragionamento => "ragionamento",
        TipoPassaggio::Strumento => "strumento",
        TipoPassaggio::Scrittura => "scrittura",
    }
}

impl Registratore {
    pub fn new(db: SqlitePool, messaggio_id: String) -> Self {
        Registratore {
            db,
            messaggio_id,
            risposta: String::new(),
            aperti: HashMap::new(),
            testi_passaggi: HashMap::new(),
            prossima_posizione: 0,
            errore: None,
        }
    }

    /// Applica un evento: aggiorna la memoria e, nei momenti previsti, il DB.
    /// Niente scrittura per ogni token: sarebbero centinaia di scritture al secondo.
    pub async fn applica(&mut self, ev: &EventoApp) -> Result<(), sqlx::Error> {
        match ev {
            EventoApp::PassaggioInizio {
                passaggio_id,
                tipo,
                inizio_ms,
                strumento_nome,
                strumento_invocazione_id,
                argomenti,
            } => {
                // La posizione si assegna all'apertura (design §7.2 regola 6).
                self.aperti.insert(
                    passaggio_id.clone(),
                    PassaggioAperto {
                        posizione: self.prossima_posizione,
                        tipo: *tipo,
                        inizio_ms: *inizio_ms,
                        strumento_nome: strumento_nome.clone(),
                        strumento_invocazione_id: strumento_invocazione_id.clone(),
                        argomenti: argomenti.clone(),
                    },
                );
                self.prossima_posizione += 1;
            }
            EventoApp::PassaggioDelta { passaggio_id, testo } => {
                self.testi_passaggi.entry(passaggio_id.clone()).or_default().push_str(testo);
            }
            EventoApp::TestoDelta { testo } => self.risposta.push_str(testo),
            EventoApp::PassaggioFine { passaggio_id, stato, durata_ms, esito } => {
                // `remove` toglie il passaggio dagli aperti: ora lo scriviamo.
                let Some(aperto) = self.aperti.remove(passaggio_id) else {
                    tracing::warn!("passaggio_fine per un passaggio mai aperto: {passaggio_id}");
                    return Ok(());
                };
                let testo = self.testi_passaggi.remove(passaggio_id).filter(|t| !t.is_empty());
                let da_salvare = PassaggioDaSalvare {
                    id: passaggio_id.clone(),
                    posizione: aperto.posizione,
                    tipo: tipo_come_testo(aperto.tipo).to_string(),
                    stato: match stato {
                        StatoPassaggio::Ok => "ok".to_string(),
                        StatoPassaggio::Errore => "errore".to_string(),
                    },
                    inizio_ms: aperto.inizio_ms,
                    durata_ms: Some(*durata_ms),
                    testo,
                    strumento_nome: aperto.strumento_nome,
                    strumento_invocazione_id: aperto.strumento_invocazione_id,
                    argomenti_json: aperto.argomenti.map(|a| a.to_string()),
                    esito_json: esito.as_ref().map(|e| e.to_string()),
                };
                db::salva_passaggio(&self.db, &self.messaggio_id, &da_salvare).await?;
                // Salviamo anche il parziale della risposta: se il sistema si
                // ferma a metà, il testo già prodotto non va perso.
                db::aggiorna_contenuto(&self.db, &self.messaggio_id, &self.risposta).await?;
            }
            EventoApp::Fonti { fonti } => db::salva_fonti(&self.db, &self.messaggio_id, fonti).await?,
            EventoApp::Metriche { ttft_ms, token_al_secondo, token_generati, durata_ms, .. } => {
                let metriche = MetricheDati {
                    ttft_ms: *ttft_ms,
                    token_al_secondo: *token_al_secondo,
                    token_generati: *token_generati,
                    durata_ms: *durata_ms,
                };
                db::salva_metriche(&self.db, &self.messaggio_id, &metriche).await?;
            }
            EventoApp::Errore { codice, messaggio } => {
                self.errore = Some((codice.clone(), messaggio.clone()));
            }
            EventoApp::Fine { stato } => {
                // `as_ref().map(...)`: da &Option<(String,String)> a Option<(&str,&str)>.
                let errore = self.errore.as_ref().map(|(c, m)| (c.as_str(), m.as_str()));
                db::concludi_messaggio(&self.db, &self.messaggio_id, stato, &self.risposta, errore).await?;
            }
            EventoApp::Avvio { .. } => {}
        }
        Ok(())
    }
}

// ---------------------------------------------------------------------------
// 3. Avvio della generazione
// ---------------------------------------------------------------------------

/// Valida, occupa lo slot, salva il turno e lancia il task in background.
/// Restituisce il ricevitore da cui l'handler HTTP legge gli eventi per il browser.
pub async fn avvia(
    stato: StatoApp,
    conversazione_id: String,
    testo: String,
) -> Result<mpsc::Receiver<EventoApp>, ErroreApp> {
    // Ordine dei controlli (404 -> 422 -> 409): il primo che fallisce vince.
    if db::leggi_conversazione(&stato.db, &conversazione_id).await?.is_none() {
        return Err(ErroreApp::NonTrovato("Conversazione non trovata".to_string()));
    }
    if testo.trim().is_empty() {
        return Err(ErroreApp::NonValido("Il messaggio non può essere vuoto".to_string()));
    }
    let guardia = occupa_slot(&stato, &conversazione_id)?;

    // Se `inizia_turno` fallisce, `?` esce dalla funzione e `guardia` viene
    // distrutta: lo slot si libera da solo.
    let turno = db::inizia_turno(&stato.db, &conversazione_id, &testo).await?;

    // Canale mpsc (molti produttori, un consumatore): il task scrive su `tx`,
    // l'handler HTTP legge da `rx`. Capacità 256: se il browser è lento il task
    // aspetta; se il browser sparisce `send` restituisce errore (vedi `emetti`).
    let (tx, rx) = mpsc::channel(256);
    let avvio = EventoApp::Avvio {
        messaggio_utente_id: turno.messaggio_utente_id.clone(),
        messaggio_assistente_id: turno.messaggio_assistente_id.clone(),
        titolo: turno.titolo.clone(),
    };
    // Il canale è vuoto: questo `send` non può bloccarsi. Se fallisse, il
    // ricevitore non esiste più e non c'è nessuno a cui dirlo.
    let _ = tx.send(avvio).await;

    // `tokio::spawn` lancia il task e restituisce subito: il task vive per
    // conto suo, anche dopo che la risposta HTTP è stata abbandonata.
    // `async move` SPOSTA dentro il task `guardia`, `tx`, `stato`...: la
    // guardia viene distrutta solo quando il task finisce.
    tokio::spawn(async move {
        esegui_turno(stato, guardia, conversazione_id, turno, tx).await;
    });

    Ok(rx)
}

/// Manda gli eventi prima al Registratore (DB) e poi al canale (browser).
/// - Errore del DB: lo scriviamo nei log e andiamo avanti. Interrompere qui
///   perderebbe il resto della risposta, che l'utente sta già guardando.
/// - Errore di invio sul canale: il browser se n'è andato; si ignora e il
///   task continua a salvare fino in fondo (design §8 punto 4).
/// - Sull'evento `Fine` il DB è già definitivo: liberiamo lo slot PRIMA di
///   avvisare il browser, così chi riceve `fine` e rimanda subito un messaggio
///   non trova un falso 409. (Se non arrivassimo qui, `Drop` libera comunque.)
async fn emetti(
    registratore: &mut Registratore,
    guardia: &mut Option<GuardiaSlot>,
    tx: &Sender<EventoApp>,
    eventi: Vec<EventoApp>,
) {
    for ev in eventi {
        if let Err(e) = registratore.applica(&ev).await {
            tracing::error!("scrittura nel database fallita: {e}");
        }
        if matches!(ev, EventoApp::Fine { .. }) {
            // `take()` toglie la guardia dall'Option; il valore estratto viene
            // distrutto subito (non è assegnato a nulla) e lo slot si libera.
            drop(guardia.take());
        }
        let _ = tx.send(ev).await;
    }
}

/// Il task in background. `guardia` è un parametro: finché la funzione non
/// termina, lo slot resta occupato.
async fn esegui_turno(
    stato: StatoApp,
    guardia: GuardiaSlot,
    conversazione_id: String,
    turno: Turno,
    tx: Sender<EventoApp>,
) {
    // Il campanello di questo turno: lo copiamo prima di mettere la guardia nell'Option.
    let ferma = guardia.ferma.clone();
    // `Option` per poterla rilasciare in anticipo (vedi `emetti`).
    let mut guardia = Some(guardia);

    // Senza modello il turno finisce subito con un errore nella conversazione.
    let Some(modello_id) = turno.modello_id.clone() else {
        // Il DB viene già scritto in forma definitiva da `segna_errore_immediato`:
        // `Errore` e `Fine` vanno al browser direttamente, senza Registratore
        // (altrimenti `concludi_messaggio` scriverebbe una seconda volta).
        if let Err(e) = db::segna_errore_immediato(
            &stato.db,
            &turno.messaggio_assistente_id,
            "nessun_modello",
            MESSAGGIO_NESSUN_MODELLO,
        )
        .await
        {
            tracing::error!("scrittura nel database fallita: {e}");
        }
        drop(guardia.take());
        let _ = tx
            .send(EventoApp::Errore {
                codice: "nessun_modello".to_string(),
                messaggio: MESSAGGIO_NESSUN_MODELLO.to_string(),
            })
            .await;
        let _ = tx.send(EventoApp::Fine { stato: "errore".to_string() }).await;
        return;
    };

    let mut registratore = Registratore::new(stato.db.clone(), turno.messaggio_assistente_id.clone());
    let mut traduttore = Traduttore::new(
        &turno.messaggio_assistente_id,
        &modello_id,
        turno.livello_ragionamento.as_deref(),
    );

    // Cronologia: include il messaggio utente appena salvato; il segnaposto
    // dell'assistente (`in_corso`) e gli errori li scarta `cronologia::costruisci`.
    let storico = match db::messaggi_per_cronologia(&stato.db, &conversazione_id).await {
        Ok(s) => s,
        Err(e) => {
            tracing::error!("lettura della cronologia fallita: {e}");
            let eventi = traduttore.interrompi("errore_interno", MESSAGGIO_ERRORE_INTERNO);
            emetti(&mut registratore, &mut guardia, &tx, eventi).await;
            return;
        }
    };
    let richiesta = RichiestaChat::new(
        modello_id,
        turno.livello_ragionamento.clone(),
        cronologia::costruisci(&storico),
    );

    // Scadenze ASSOLUTE (istanti), non durate: così basta `timeout_at` e il
    // codice dei tre timeout resta corto.
    //  - scadenza_primo: il primo evento deve arrivare entro `timeout_primo_evento`
    //    dalla richiesta (il caricamento del modello può essere lento);
    //  - scadenza_totale: limite di sicurezza sull'intero turno;
    //  - ad ogni attesa vale la più vicina delle due (`min`);
    //  - dopo ogni evento la nuova scadenza è "adesso + timeout_inattivita".
    let inizio = Instant::now();
    let scadenza_totale = inizio + stato.config.timeout_totale;
    let mut scadenza_attesa = (inizio + stato.config.timeout_primo_evento).min(scadenza_totale);

    // Anche l'apertura della connessione ha il suo limite: senza, un agente che
    // accetta ma non risponde ci terrebbe appesi (il timeout di connessione di
    // reqwest copre solo la connessione TCP).
    // `tokio::select!` aspetta DUE cose insieme e prende la prima che succede:
    // la risposta dell'agente oppure il campanello «Ferma».
    let connessione = tokio::select! {
        _ = ferma.notified() => None,
        esito = timeout_at(scadenza_attesa, avvia_chat(&stato.http, &stato.config, &richiesta)) => Some(esito),
    };
    let Some(connessione) = connessione else {
        let eventi = traduttore.interrompi("interrotto", MESSAGGIO_INTERROTTO);
        emetti(&mut registratore, &mut guardia, &tx, eventi).await;
        return;
    };
    let flusso = match connessione {
        Ok(Ok(flusso)) => flusso,
        Ok(Err(_)) => {
            // Nulla è stato aperto: il Traduttore emette solo Errore + Fine.
            let eventi = traduttore.interrompi("agente_non_raggiungibile", MESSAGGIO_AGENTE_NON_RAGGIUNGIBILE);
            emetti(&mut registratore, &mut guardia, &tx, eventi).await;
            return;
        }
        Err(_) => {
            let eventi = traduttore.interrompi("timeout_agente", MESSAGGIO_TIMEOUT);
            emetti(&mut registratore, &mut guardia, &tx, eventi).await;
            return;
        }
    };
    // `next()` richiede un flusso "fissato" in memoria (pin): `Box::pin` lo mette sull'heap.
    let mut flusso = Box::pin(flusso);

    // Ciclo principale: un evento alla volta, ognuno con la sua scadenza.
    loop {
        // Come sopra: il prossimo evento dell'agente oppure il campanello «Ferma».
        let prossimo = tokio::select! {
            _ = ferma.notified() => None,
            esito = timeout_at(scadenza_attesa, flusso.next()) => Some(esito),
        };
        let Some(prossimo) = prossimo else {
            // Fermata dall'utente: il Traduttore chiude i passaggi aperti ed emette
            // Errore + Fine; il Registratore salva il testo ricevuto fin qui.
            // Uscendo dal ciclo `flusso` viene distrutto e la connessione con
            // l'agente si chiude: anche l'agente smette di lavorare.
            let eventi = traduttore.interrompi("interrotto", MESSAGGIO_INTERROTTO);
            emetti(&mut registratore, &mut guardia, &tx, eventi).await;
            break;
        };
        match prossimo {
            // Scaduta la scadenza (inattività, primo evento o totale).
            Err(_) => {
                let eventi = traduttore.interrompi("timeout_agente", MESSAGGIO_TIMEOUT);
                emetti(&mut registratore, &mut guardia, &tx, eventi).await;
                break;
            }
            // Lo stream è finito.
            Ok(None) => break,
            // Evento malformato: un singolo evento rotto non deve buttare via
            // una risposta che potrebbe proseguire bene. Lo scriviamo nei log e
            // lo saltiamo. (Se poi l'agente non conclude, ci pensa il controllo
            // "stream finito senza done" qui sotto, o il timeout.)
            Ok(Some(Err(dettaglio))) => {
                tracing::warn!("evento dell'agente ignorato: {dettaglio}");
            }
            Ok(Some(Ok(evento))) => {
                let eventi = traduttore.traduci(evento);
                emetti(&mut registratore, &mut guardia, &tx, eventi).await;
                if traduttore.concluso() {
                    break;
                }
            }
        }
        // Prossima attesa: inattività, ma mai oltre la scadenza totale.
        scadenza_attesa = (Instant::now() + stato.config.timeout_inattivita).min(scadenza_totale);
    }

    // Lo stream si è chiuso senza `done` né `error`: lo trattiamo come errore.
    if !traduttore.concluso() {
        let eventi = traduttore.interrompi("stream_interrotto", MESSAGGIO_STREAM_INTERROTTO);
        emetti(&mut registratore, &mut guardia, &tx, eventi).await;
    }
    // Qui `guardia` (se ancora presente) e `tx` vengono distrutti con il task.
}
