// Test della generazione in background (design §8): slot globale, salvataggio
// incrementale, timeout, disconnessione del browser.
mod comune;

use app::db;
use app::errori::ErroreApp;
use app::eventi::EventoApp;
use app::generazione;
use app::modelli_dati::Messaggio;
use app::stato::StatoApp;
use std::time::Duration;
use tokio::sync::mpsc::Receiver;

/// Legge gli eventi dal canale fino a `Fine` (incluso).
async fn raccogli(mut rx: Receiver<EventoApp>) -> Vec<EventoApp> {
    let mut eventi = Vec::new();
    while let Some(ev) = rx.recv().await {
        let finito = matches!(ev, EventoApp::Fine { .. });
        eventi.push(ev);
        if finito {
            break;
        }
    }
    eventi
}

/// Crea una conversazione con il modello indicato.
async fn nuova_conversazione(stato: &StatoApp, modello: Option<&str>) -> String {
    db::crea_conversazione(&stato.db, modello, Some("medium")).await.unwrap().id
}

/// L'ultimo messaggio (la risposta dell'assistente) della conversazione.
async fn ultima_risposta(stato: &StatoApp, conv: &str) -> Messaggio {
    let c = db::leggi_conversazione(&stato.db, conv).await.unwrap().unwrap();
    c.messaggi.into_iter().last().unwrap()
}

fn slot_libero(stato: &StatoApp) -> bool {
    stato.generazione_attiva.lock().unwrap().is_none()
}

/// Invia un messaggio e aspetta la fine dello stream.
async fn invia_e_raccogli(stato: &StatoApp, conv: &str, testo: &str) -> Vec<EventoApp> {
    let rx = generazione::avvia(stato.clone(), conv.to_string(), testo.to_string())
        .await
        .unwrap();
    raccogli(rx).await
}

fn codice_errore(eventi: &[EventoApp]) -> Option<String> {
    eventi.iter().find_map(|e| match e {
        EventoApp::Errore { codice, .. } => Some(codice.clone()),
        _ => None,
    })
}

fn stato_finale(eventi: &[EventoApp]) -> String {
    match eventi.last() {
        Some(EventoApp::Fine { stato }) => stato.clone(),
        altro => panic!("l'ultimo evento doveva essere Fine, trovato {altro:?}"),
    }
}

#[tokio::test]
async fn scenario_normale_salva_tutto() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let eventi = invia_e_raccogli(&stato, &conv, "confronta due biscotti").await;
    assert_eq!(stato_finale(&eventi), "completato");

    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "completato");
    assert!(m.contenuto.contains('|'), "la risposta contiene la tabella");
    assert_eq!(m.fonti.len(), 1);
    assert_eq!(m.token_generati, Some(180));
    assert_eq!(m.durata_ms, Some(8700));

    let tipi: Vec<&str> = m.passaggi.iter().map(|p| p.tipo.as_str()).collect();
    assert_eq!(
        tipi,
        [
            "lettura_prompt", "ragionamento", "strumento", "strumento",
            "ragionamento", "strumento", "ragionamento", "strumento", "scrittura",
        ]
    );
    // La fonte arriva fino al DB con i valori del formato RAG (link compreso).
    assert_eq!(m.fonti[0].direttiva.as_deref(), Some("3"));
    assert_eq!(m.fonti[0].pagina, Some(52));
    assert!(m.fonti[0].url.is_some());
    assert!(!m.passaggi[1].testo.clone().unwrap_or_default().is_empty());
    // Ogni passaggio di strumento ha salvato l'id di invocazione; gli altri no.
    for p in &m.passaggi {
        assert_eq!(p.strumento_invocazione_id.is_some(), p.tipo == "strumento", "passaggio {}", p.tipo);
    }
    // Il DB è già definitivo quando arriva `Fine`, e lo slot è già libero.
    assert!(slot_libero(&stato));
}

#[tokio::test]
async fn secondo_invio_durante_generazione_409() {
    let url = comune::avvia_mock_con_ritardo(50).await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let a = nuova_conversazione(&stato, Some("m-completo")).await;
    let b = nuova_conversazione(&stato, Some("m-completo")).await;

    let rx = generazione::avvia(stato.clone(), a.clone(), "ciao".into()).await.unwrap();

    let stessa = generazione::avvia(stato.clone(), a, "ancora".into()).await;
    assert!(matches!(stessa, Err(ErroreApp::Conflitto(_))));
    let altra = generazione::avvia(stato.clone(), b, "ciao".into()).await;
    assert!(matches!(altra, Err(ErroreApp::Conflitto(_))));

    // La prima generazione non è disturbata e arriva in fondo.
    assert_eq!(stato_finale(&raccogli(rx).await), "completato");
}

#[tokio::test]
async fn conversazione_inesistente_404_e_testo_vuoto_422() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let r = generazione::avvia(stato.clone(), "non-esiste".into(), "ciao".into()).await;
    assert!(matches!(r, Err(ErroreApp::NonTrovato(_))));

    let conv = nuova_conversazione(&stato, Some("m-completo")).await;
    let r = generazione::avvia(stato.clone(), conv, "   ".into()).await;
    assert!(matches!(r, Err(ErroreApp::NonValido(_))));
    assert!(slot_libero(&stato), "una validazione fallita non occupa lo slot");
}

#[tokio::test]
async fn nessun_modello_errore_in_conversazione() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, None).await;

    let eventi = invia_e_raccogli(&stato, &conv, "ciao").await;
    assert_eq!(eventi.len(), 3);
    assert!(matches!(eventi[0], EventoApp::Avvio { .. }));
    assert!(matches!(&eventi[1], EventoApp::Errore { codice, .. } if codice == "nessun_modello"));
    assert_eq!(stato_finale(&eventi), "errore");

    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "errore");
    assert_eq!(m.errore_codice.as_deref(), Some("nessun_modello"));
    assert_eq!(
        m.errore_messaggio.as_deref(),
        Some("Nessun modello selezionato: avvia LM Studio e scegli un modello")
    );
    assert!(slot_libero(&stato));
}

#[tokio::test]
async fn agente_spento_errore_e_slot_liberato() {
    let (stato, _tmp) = comune::stato_di_test("http://127.0.0.1:9").await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let eventi = invia_e_raccogli(&stato, &conv, "ciao").await;
    assert_eq!(codice_errore(&eventi).as_deref(), Some("agente_non_raggiungibile"));
    assert_eq!(stato_finale(&eventi), "errore");
    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "errore");
    assert_eq!(
        m.errore_messaggio.as_deref(),
        Some("L'agente non è raggiungibile. Verifica che i servizi siano avviati.")
    );

    // Subito dopo si può inviare di nuovo: lo slot non è rimasto occupato.
    let di_nuovo = generazione::avvia(stato.clone(), conv, "riprovo".into()).await;
    assert!(di_nuovo.is_ok(), "il secondo invio non deve essere Conflitto");
    raccogli(di_nuovo.unwrap()).await;
}

#[tokio::test]
async fn disconnessione_browser_risposta_salvata() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let rx = generazione::avvia(stato.clone(), conv.clone(), "ciao".into()).await.unwrap();
    drop(rx); // il browser se ne va subito

    // Il task continua da solo: aspettiamo (max 3 s) che il DB diventi definitivo.
    let mut m = ultima_risposta(&stato, &conv).await;
    for _ in 0..150 {
        if m.stato != "in_corso" {
            break;
        }
        tokio::time::sleep(Duration::from_millis(20)).await;
        m = ultima_risposta(&stato, &conv).await;
    }
    assert_eq!(m.stato, "completato");
    assert!(m.contenuto.contains('|'));
    assert_eq!(m.passaggi.len(), 9);
}

#[tokio::test]
async fn silenzio_agente_timeout() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let eventi = invia_e_raccogli(&stato, &conv, "[silenzio]").await;
    assert_eq!(codice_errore(&eventi).as_deref(), Some("timeout_agente"));

    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "errore");
    assert_eq!(m.errore_messaggio.as_deref(), Some("L'agente non ha risposto in tempo."));
    assert_eq!(m.passaggi.len(), 1);
    assert_eq!(m.passaggi[0].tipo, "lettura_prompt");
    assert_eq!(m.passaggi[0].stato, "errore");
    assert!(slot_libero(&stato));
}

#[tokio::test]
async fn ferma_interrompe_la_risposta_in_corso() {
    // Pulsante «Ferma»: l'agente finto resta zitto (`[silenzio]`), l'utente ferma.
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let mut rx = generazione::avvia(stato.clone(), conv.clone(), "[silenzio]".to_string())
        .await
        .unwrap();
    // Aspettiamo che l'agente abbia aperto il primo passaggio: la risposta è davvero in corso.
    loop {
        let ev = rx.recv().await.unwrap();
        if matches!(ev, EventoApp::PassaggioInizio { .. }) {
            break;
        }
    }
    generazione::interrompi(&stato, &conv).unwrap();

    let eventi = raccogli(rx).await;
    assert_eq!(codice_errore(&eventi).as_deref(), Some("interrotto"));
    assert_eq!(stato_finale(&eventi), "errore");
    assert!(slot_libero(&stato));

    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "errore");
    assert_eq!(m.errore_codice.as_deref(), Some("interrotto"));
    assert_eq!(m.errore_messaggio.as_deref(), Some("Risposta interrotta."));
    assert_eq!(m.passaggi[0].stato, "errore", "il passaggio aperto viene chiuso");

    // Ora non c'è più niente da fermare: 409.
    assert!(matches!(generazione::interrompi(&stato, &conv), Err(ErroreApp::Conflitto(_))));
}

#[tokio::test]
async fn ferma_prima_del_primo_evento() {
    // Il clic arriva quando il task non sta ancora aspettando l'agente:
    // `notify_one` lascia il gettone e il task lo trova alla prima attesa.
    let url = comune::avvia_mock_con_ritardo(300).await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let rx = generazione::avvia(stato.clone(), conv.clone(), "ciao".to_string())
        .await
        .unwrap();
    generazione::interrompi(&stato, &conv).unwrap();
    let eventi = raccogli(rx).await;
    assert_eq!(codice_errore(&eventi).as_deref(), Some("interrotto"));
    assert!(slot_libero(&stato));
}

#[tokio::test]
async fn ferma_su_altra_conversazione_409() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;
    let altra = nuova_conversazione(&stato, Some("m-completo")).await;

    let rx = generazione::avvia(stato.clone(), conv.clone(), "[silenzio]".to_string())
        .await
        .unwrap();
    // Fermare un'altra conversazione non tocca la risposta in corso.
    assert!(matches!(generazione::interrompi(&stato, &altra), Err(ErroreApp::Conflitto(_))));
    // Via HTTP: 204 senza corpo; poi lo stream si chiude con `interrotto`.
    let risposta = tower::ServiceExt::oneshot(
        app::router(stato.clone()),
        comune::post_json(&format!("/api/conversazioni/{conv}/interrompi"), ""),
    )
    .await
    .unwrap();
    assert_eq!(risposta.status(), axum::http::StatusCode::NO_CONTENT);
    let eventi = raccogli(rx).await;
    assert_eq!(codice_errore(&eventi).as_deref(), Some("interrotto"));
}

#[tokio::test]
async fn stream_troncato_errore() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let eventi = invia_e_raccogli(&stato, &conv, "[tronca]").await;
    assert_eq!(codice_errore(&eventi).as_deref(), Some("stream_interrotto"));

    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "errore");
    assert_eq!(m.errore_messaggio.as_deref(), Some("La risposta si è interrotta inaspettatamente."));
    assert_eq!(m.contenuto, "Ti consiglio di", "il parziale non si perde");
}

#[tokio::test]
async fn strumento_ko_risposta_completata() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let eventi = invia_e_raccogli(&stato, &conv, "[strumento-ko]").await;
    assert_eq!(stato_finale(&eventi), "completato");

    let m = ultima_risposta(&stato, &conv).await;
    assert_eq!(m.stato, "completato");
    let strumenti_ko = m
        .passaggi
        .iter()
        .filter(|p| p.tipo == "strumento" && p.stato == "errore")
        .count();
    assert_eq!(strumenti_ko, 1);
}

#[tokio::test]
async fn cronologia_inviata_senza_errori() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let primo = invia_e_raccogli(&stato, &conv, "sono allergico alle noci [errore]").await;
    assert_eq!(stato_finale(&primo), "errore");
    invia_e_raccogli(&stato, &conv, "quale biscotto?").await;

    let richiesta: serde_json::Value = reqwest::get(format!("{url}/ultima-richiesta"))
        .await
        .unwrap()
        .json()
        .await
        .unwrap();
    let messaggi = richiesta["messaggi"].as_array().unwrap();
    assert_eq!(messaggi.len(), 1, "l'errore è escluso e i due utenti sono uniti");
    assert_eq!(messaggi[0]["ruolo"], "utente");
    assert_eq!(
        messaggi[0]["contenuto"],
        "sono allergico alle noci [errore]\n\nquale biscotto?"
    );
    assert_eq!(richiesta["modello"], "m-completo");
    assert_eq!(richiesta["versione"], "0.1");
}

#[tokio::test]
async fn cronologia_con_gli_strumenti_dei_turni_precedenti() {
    // Campo facoltativo `strumenti` del contratto-app-agente (adr-014).
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    invia_e_raccogli(&stato, &conv, "confronta due biscotti").await;
    invia_e_raccogli(&stato, &conv, "e il secondo?").await;

    let richiesta: serde_json::Value = reqwest::get(format!("{url}/ultima-richiesta"))
        .await
        .unwrap()
        .json()
        .await
        .unwrap();
    let messaggi = richiesta["messaggi"].as_array().unwrap();
    assert_eq!(messaggi.len(), 3);
    // I messaggi dell'utente non hanno la chiave.
    assert!(messaggi[0].get("strumenti").is_none());
    assert!(messaggi[2].get("strumenti").is_none());

    let strumenti = messaggi[1]["strumenti"].as_array().unwrap();
    let nomi: Vec<&str> = strumenti.iter().map(|s| s["nome"].as_str().unwrap()).collect();
    assert_eq!(
        nomi,
        ["cerca_prodotto", "cerca_prodotto", "verifica_allergeni", "cerca_linee_guida"]
    );
    assert_eq!(strumenti[0]["argomenti"], serde_json::json!({"nome": "biscotti integrali"}));
    assert_eq!(strumenti[0]["esito"], "ok");
    assert_eq!(strumenti[0]["risultato_sintesi"], "3 prodotti trovati");
}

// ---------------------------------------------------------------------------
// Endpoint HTTP (Task 7): streaming SSE, elenco modelli, salute
// ---------------------------------------------------------------------------

use comune::{chiama, chiama_stream, get, post_json};

#[tokio::test]
async fn post_messaggio_stream_sse() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;

    let (codice, tipo, corpo) = chiama_stream(
        app::router(stato),
        post_json(&format!("/api/conversazioni/{conv}/messaggi"), r#"{"testo":"ciao"}"#),
    )
    .await;
    assert_eq!(codice, 200);
    assert!(tipo.starts_with("text/event-stream"), "content-type: {tipo}");
    assert!(corpo.starts_with("event: avvio"), "inizio: {corpo:.60}");
    let coda = corpo.trim_end();
    assert!(coda.contains("event: fine\ndata: {\"stato\":\"completato\"}"), "fine: {coda}");
    assert!(coda.ends_with("{\"stato\":\"completato\"}"), "`fine` è l'ultimo evento");
}

#[tokio::test]
async fn post_messaggio_vuoto_422() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let conv = nuova_conversazione(&stato, Some("m-completo")).await;
    let router = app::router(stato.clone());

    let (codice, corpo) = chiama(
        router.clone(),
        post_json(&format!("/api/conversazioni/{conv}/messaggi"), r#"{"testo":"   "}"#),
    )
    .await;
    assert_eq!(codice, 422);
    assert_eq!(corpo["errore"]["codice"], "non_valido");

    // Anche un JSON rotto resta nel formato di errore dell'app.
    let (codice, corpo) = chiama(
        router,
        post_json(&format!("/api/conversazioni/{conv}/messaggi"), "{non json"),
    )
    .await;
    assert_eq!(codice, 422);
    assert_eq!(corpo["errore"]["codice"], "non_valido");
    assert!(slot_libero(&stato));
}

#[tokio::test]
async fn post_messaggio_conversazione_inesistente_404() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let (codice, corpo) = chiama(
        app::router(stato),
        post_json("/api/conversazioni/non-esiste/messaggi", r#"{"testo":"ciao"}"#),
    )
    .await;
    assert_eq!(codice, 404);
    assert_eq!(corpo["errore"]["codice"], "non_trovato");
}

#[tokio::test]
async fn modelli_proxy() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let (codice, corpo) = chiama(app::router(stato), get("/api/modelli")).await;
    assert_eq!(codice, 200);
    let modelli = corpo.as_array().unwrap();
    assert_eq!(modelli.len(), 4);
    let senza = modelli.iter().find(|m| m["id"] == "m-senza-strumenti").unwrap();
    assert_eq!(senza["supporta_strumenti"], false);
}

#[tokio::test]
async fn modelli_agente_spento_502() {
    let (stato, _tmp) = comune::stato_di_test("http://127.0.0.1:9").await;
    let (codice, corpo) = chiama(app::router(stato), get("/api/modelli")).await;
    assert_eq!(codice, 502);
    assert_eq!(corpo["errore"]["codice"], "agente_non_raggiungibile");
    assert_eq!(
        corpo["errore"]["messaggio"],
        "L'agente non è raggiungibile. Verifica che i servizi siano avviati."
    );
}

#[tokio::test]
async fn salute_con_agente_ok() {
    let url = comune::avvia_mock().await;
    let (stato, _tmp) = comune::stato_di_test(&url).await;
    let (codice, corpo) = chiama(app::router(stato), get("/api/salute")).await;
    assert_eq!(codice, 200);
    assert_eq!(corpo["backend"], "ok");
    assert_eq!(corpo["agente"], "ok");
    assert!(corpo["generazione_attiva"].is_null());
}
