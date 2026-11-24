mod comune;

use app::db;
use app::modelli_dati::{FonteDati, ModificaConversazione, PassaggioDaSalvare};
use axum::http::StatusCode;
use comune::get;

#[tokio::test]
async fn salute_risponde_ok() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let (codice, corpo) = comune::chiama(app::router(stato), get("/api/salute")).await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(corpo["backend"], "ok");
    assert!(corpo["generazione_attiva"].is_null());
}

#[tokio::test]
async fn crea_e_leggi_conversazione() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    assert_eq!(c.titolo, "Nuova conversazione");
    let completa = db::leggi_conversazione(&stato.db, &c.id).await.unwrap().unwrap();
    assert_eq!(completa.messaggi.len(), 0);
    assert!(db::leggi_conversazione(&stato.db, "inesistente").await.unwrap().is_none());
}

#[tokio::test]
async fn elenco_ordinato_per_attivita() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let a = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    let b = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    db::inizia_turno(&stato.db, &a.id, "ciao").await.unwrap();
    let elenco = db::elenca_conversazioni(&stato.db).await.unwrap();
    let id: Vec<&str> = elenco.iter().map(|c| c.id.as_str()).collect();
    assert_eq!(id, vec![a.id.as_str(), b.id.as_str()]);
}

#[tokio::test]
async fn inizia_turno_imposta_titolo_e_modello() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, Some("m1"), Some("medium")).await.unwrap();

    let turno = db::inizia_turno(&stato.db, &c.id, "ciao").await.unwrap();
    assert_eq!(turno.titolo, "ciao");
    let completa = db::leggi_conversazione(&stato.db, &c.id).await.unwrap().unwrap();
    assert_eq!(completa.messaggi.len(), 2);
    assert_eq!(completa.messaggi[0].ruolo, "utente");
    assert_eq!(completa.messaggi[0].stato, "completato");
    let assistente = &completa.messaggi[1];
    assert_eq!(assistente.ruolo, "assistente");
    assert_eq!(assistente.stato, "in_corso");
    assert_eq!(assistente.modello_id.as_deref(), Some("m1"));
    assert_eq!(assistente.livello_ragionamento.as_deref(), Some("medium"));

    // Il secondo turno non cambia il titolo.
    let turno2 = db::inizia_turno(&stato.db, &c.id, "e poi?").await.unwrap();
    assert_eq!(turno2.titolo, "ciao");

    // Dopo una rinomina manuale il titolo non viene più sovrascritto.
    let modifica = ModificaConversazione {
        titolo: Some("X".to_string()),
        modello_id: None,
        livello_ragionamento: None,
    };
    let aggiornata = db::aggiorna_conversazione(&stato.db, &c.id, &modifica)
        .await
        .unwrap()
        .unwrap();
    assert_eq!(aggiornata.titolo, "X");
    assert!(aggiornata.titolo_manuale);
    let turno3 = db::inizia_turno(&stato.db, &c.id, "terzo").await.unwrap();
    assert_eq!(turno3.titolo, "X");
}

#[tokio::test]
async fn eliminazione_a_cascata() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    let turno = db::inizia_turno(&stato.db, &c.id, "ciao").await.unwrap();
    let passaggio = PassaggioDaSalvare {
        id: "p1".to_string(),
        posizione: 0,
        tipo: "ragionamento".to_string(),
        stato: "ok".to_string(),
        inizio_ms: 0,
        durata_ms: Some(10),
        testo: Some("penso".to_string()),
        strumento_nome: None,
        strumento_invocazione_id: None,
        argomenti_json: None,
        esito_json: None,
    };
    db::salva_passaggio(&stato.db, &turno.messaggio_assistente_id, &passaggio).await.unwrap();
    let fonte = FonteDati {
        documento: "Linee guida 2018".to_string(),
        direttiva: None,
        sezione: None,
        pagina: Some(3),
        url: None,
        chunk_id: None,
    };
    db::salva_fonti(&stato.db, &turno.messaggio_assistente_id, &[fonte]).await.unwrap();

    assert!(db::elimina_conversazione(&stato.db, &c.id).await.unwrap());
    assert!(!db::elimina_conversazione(&stato.db, &c.id).await.unwrap());
    for tabella in ["messaggi", "passaggi", "fonti"] {
        let n: i64 = sqlx::query_scalar(&format!("SELECT COUNT(*) FROM {tabella}"))
            .fetch_one(&stato.db)
            .await
            .unwrap();
        assert_eq!(n, 0, "tabella {tabella} non svuotata dalla cascata");
    }
}

#[tokio::test]
async fn recupera_interrotti_marca_errore() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    db::inizia_turno(&stato.db, &c.id, "ciao").await.unwrap();
    assert_eq!(db::recupera_interrotti(&stato.db).await.unwrap(), 1);
    let completa = db::leggi_conversazione(&stato.db, &c.id).await.unwrap().unwrap();
    let assistente = &completa.messaggi[1];
    assert_eq!(assistente.stato, "errore");
    assert_eq!(assistente.errore_codice.as_deref(), Some("interrotto"));
    assert_eq!(
        assistente.errore_messaggio.as_deref(),
        Some("Risposta interrotta dal riavvio del sistema")
    );
    // Una seconda esecuzione non trova più nulla da recuperare.
    assert_eq!(db::recupera_interrotti(&stato.db).await.unwrap(), 0);
}

#[tokio::test]
async fn ultimo_modello_usato_restituisce_il_piu_recente() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    assert!(db::ultimo_modello_usato(&stato.db).await.unwrap().is_none());
    let a = db::crea_conversazione(&stato.db, Some("m1"), Some("low")).await.unwrap();
    db::crea_conversazione(&stato.db, Some("m2"), None).await.unwrap();
    assert_eq!(
        db::ultimo_modello_usato(&stato.db).await.unwrap(),
        Some(("m2".to_string(), None))
    );
    // Un turno su A la rende la più recente.
    db::inizia_turno(&stato.db, &a.id, "ciao").await.unwrap();
    assert_eq!(
        db::ultimo_modello_usato(&stato.db).await.unwrap(),
        Some(("m1".to_string(), Some("low".to_string())))
    );
}
