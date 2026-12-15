mod comune;

use app::db;
use app::modelli_dati::{FonteDati, ModificaConversazione, PassaggioDaSalvare};
use app::stato::GenerazioneAttiva;
use axum::http::StatusCode;
use comune::get;

#[tokio::test]
async fn salute_risponde_ok() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let (codice, corpo) = comune::chiama(app::router(stato), get("/api/salute")).await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(corpo["backend"], "ok");
    assert!(corpo["generazione_attiva"].is_null());
    // LM Studio spento: non sappiamo nulla del modello di embedding.
    assert_eq!(corpo["embedding"], "sconosciuto");
    assert_eq!(corpo["modello_embedding"], "text-embedding-bge-m3");
}

/// Un LM Studio finto che risponde a `/api/v1/models` con l'elenco dato.
async fn lm_studio_finto(elenco: serde_json::Value) -> String {
    let router = axum::Router::new().route(
        "/api/v1/models",
        axum::routing::get(move || async move { axum::Json(elenco) }),
    );
    let ascolto = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let indirizzo = ascolto.local_addr().unwrap();
    tokio::spawn(async move { axum::serve(ascolto, router).await.unwrap() });
    format!("http://{indirizzo}")
}

#[tokio::test]
async fn salute_avvisa_se_manca_il_modello_di_embedding() {
    // Come sulla macchina dell'utente il 2026-12-10: c'è solo nomic, non bge-m3.
    let lm = lm_studio_finto(serde_json::json!({"models": [
        {"key": "liquid/lfm2-24b-a2b", "type": "llm", "loaded_instances": [{"id": "x"}]},
        {"key": "text-embedding-nomic-embed-text-v1.5", "type": "embedding", "loaded_instances": []}
    ]}))
    .await;
    let (stato, _dir) = comune::stato_di_test_con_lm_studio("http://127.0.0.1:9", &lm).await;
    let (_, corpo) = comune::chiama(app::router(stato), get("/api/salute")).await;
    assert_eq!(corpo["embedding"], "mancante");
}

#[tokio::test]
async fn salute_embedding_ok_se_caricato() {
    let lm = lm_studio_finto(serde_json::json!({"models": [
        {"key": "text-embedding-bge-m3", "type": "embedding", "loaded_instances": [{"id": "text-embedding-bge-m3"}]}
    ]}))
    .await;
    let (stato, _dir) = comune::stato_di_test_con_lm_studio("http://127.0.0.1:9", &lm).await;
    let (_, corpo) = comune::chiama(app::router(stato), get("/api/salute")).await;
    assert_eq!(corpo["embedding"], "ok");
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

// ---------------------------------------------------------------------------
// Test dell'API HTTP delle conversazioni (Task 3)
// ---------------------------------------------------------------------------

use axum::body::Body;
use axum::http::Request;
use serde_json::{json, Value};

/// Richiesta con metodo e corpo JSON opzionale. Senza corpo non mette
/// nemmeno l'header content-type (come un `curl -X POST` nudo).
fn richiesta(metodo: &str, percorso: &str, corpo: Option<Value>) -> Request<Body> {
    let costruttore = Request::builder().method(metodo).uri(percorso);
    match corpo {
        Some(v) => costruttore
            .header("content-type", "application/json")
            .body(Body::from(v.to_string()))
            .unwrap(),
        None => costruttore.body(Body::empty()).unwrap(),
    }
}

#[tokio::test]
async fn post_crea_201_e_appare_in_elenco() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let router = app::router(stato);

    let (codice, creata) =
        comune::chiama(router.clone(), richiesta("POST", "/api/conversazioni", None)).await;
    assert_eq!(codice, StatusCode::CREATED);
    assert_eq!(creata["titolo"], "Nuova conversazione");

    let (codice, elenco) = comune::chiama(router, get("/api/conversazioni")).await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(elenco.as_array().unwrap().len(), 1);
    assert_eq!(elenco[0]["id"], creata["id"]);
}

#[tokio::test]
async fn post_senza_modello_eredita_ultimo() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let router = app::router(stato);

    let corpo = json!({"modello_id": "m1", "livello_ragionamento": "high"});
    let (codice, _) =
        comune::chiama(router.clone(), richiesta("POST", "/api/conversazioni", Some(corpo))).await;
    assert_eq!(codice, StatusCode::CREATED);

    // Corpo assente, `{}` e corpo vuoto con content-type: tutti e tre ereditano.
    let casi = [
        richiesta("POST", "/api/conversazioni", None),
        richiesta("POST", "/api/conversazioni", Some(json!({}))),
        Request::builder()
            .method("POST")
            .uri("/api/conversazioni")
            .header("content-type", "application/json")
            .body(Body::empty())
            .unwrap(),
    ];
    for req in casi {
        let (codice, b) = comune::chiama(router.clone(), req).await;
        assert_eq!(codice, StatusCode::CREATED);
        assert_eq!(b["modello_id"], "m1");
        assert_eq!(b["livello_ragionamento"], "high");
    }
}

#[tokio::test]
async fn get_inesistente_404() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let (codice, corpo) = comune::chiama(app::router(stato), get("/api/conversazioni/non-c-e")).await;
    assert_eq!(codice, StatusCode::NOT_FOUND);
    assert_eq!(corpo["errore"]["codice"], "non_trovato");
}

#[tokio::test]
async fn patch_titolo_vuoto_422() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    let percorso = format!("/api/conversazioni/{}", c.id);
    let router = app::router(stato);

    let (codice, corpo) = comune::chiama(
        router.clone(),
        richiesta("PATCH", &percorso, Some(json!({"titolo": "   "}))),
    )
    .await;
    assert_eq!(codice, StatusCode::UNPROCESSABLE_ENTITY);
    assert_eq!(corpo["errore"]["codice"], "non_valido");

    let (codice, _) = comune::chiama(
        router.clone(),
        richiesta("PATCH", &percorso, Some(json!({"titolo": "x".repeat(101)}))),
    )
    .await;
    assert_eq!(codice, StatusCode::UNPROCESSABLE_ENTITY);

    // 100 caratteri esatti (accentati: contano i caratteri, non i byte) vanno bene,
    // e il titolo salvato è quello senza spazi ai bordi.
    let titolo = "è".repeat(100);
    let (codice, ok) = comune::chiama(
        router,
        richiesta("PATCH", &percorso, Some(json!({"titolo": format!("  {titolo} ")}))),
    )
    .await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(ok["titolo"], titolo);
    assert_eq!(ok["titolo_manuale"], true);
}

#[tokio::test]
async fn patch_cambia_modello() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, Some("m1"), Some("high")).await.unwrap();
    let percorso = format!("/api/conversazioni/{}", c.id);
    let router = app::router(stato);

    let corpo = json!({"modello_id": "m2", "livello_ragionamento": null});
    let (codice, r) = comune::chiama(router.clone(), richiesta("PATCH", &percorso, Some(corpo))).await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(r["modello_id"], "m2");
    assert!(r["livello_ragionamento"].is_null());

    // PATCH su id inesistente -> 404
    let (codice, _) = comune::chiama(
        router,
        richiesta("PATCH", "/api/conversazioni/non-c-e", Some(json!({"modello_id": "m3"}))),
    )
    .await;
    assert_eq!(codice, StatusCode::NOT_FOUND);
}

#[tokio::test]
async fn get_restituisce_conversazione_completa() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    db::inizia_turno(&stato.db, &c.id, "ciao").await.unwrap();
    let (codice, corpo) =
        comune::chiama(app::router(stato), get(&format!("/api/conversazioni/{}", c.id))).await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(corpo["id"], c.id.as_str());
    assert_eq!(corpo["messaggi"].as_array().unwrap().len(), 2);
}

#[tokio::test]
async fn delete_204_poi_404() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    let percorso = format!("/api/conversazioni/{}", c.id);
    let router = app::router(stato);

    let (codice, _) = comune::chiama(router.clone(), richiesta("DELETE", &percorso, None)).await;
    assert_eq!(codice, StatusCode::NO_CONTENT);
    let (codice, corpo) = comune::chiama(router, richiesta("DELETE", &percorso, None)).await;
    assert_eq!(codice, StatusCode::NOT_FOUND);
    assert_eq!(corpo["errore"]["codice"], "non_trovato");
}

#[tokio::test]
async fn delete_in_generazione_409() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    *stato.generazione_attiva.lock().unwrap() = Some(GenerazioneAttiva::new(&c.id));
    let router = app::router(stato.clone());

    let percorso = format!("/api/conversazioni/{}", c.id);
    let (codice, corpo) = comune::chiama(router, richiesta("DELETE", &percorso, None)).await;
    assert_eq!(codice, StatusCode::CONFLICT);
    assert_eq!(corpo["errore"]["codice"], "conflitto");
    // La conversazione c'è ancora.
    assert!(db::leggi_conversazione(&stato.db, &c.id).await.unwrap().is_some());
}

#[tokio::test]
async fn patch_corpo_malformato_422_nel_formato_errore() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let c = db::crea_conversazione(&stato.db, None, None).await.unwrap();
    let percorso = format!("/api/conversazioni/{}", c.id);
    let router = app::router(stato);

    // JSON rotto, senza content-type (prima: 415 in testo semplice).
    let rotto = Request::builder()
        .method("PATCH")
        .uri(&percorso)
        .body(Body::from("{non json"))
        .unwrap();
    let (codice, corpo) = comune::chiama(router.clone(), rotto).await;
    assert_eq!(codice, StatusCode::UNPROCESSABLE_ENTITY);
    assert_eq!(corpo["errore"]["codice"], "non_valido");

    // Tipo di campo sbagliato.
    let (codice, corpo) =
        comune::chiama(router, richiesta("PATCH", &percorso, Some(json!({"titolo": 5})))).await;
    assert_eq!(codice, StatusCode::UNPROCESSABLE_ENTITY);
    assert_eq!(corpo["errore"]["codice"], "non_valido");
}
