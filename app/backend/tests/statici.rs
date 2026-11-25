// File statici del frontend: servizio con fallback su index.html (COM-08).
mod comune;

use app::config::Config;
use axum::body::Body;
use axum::http::{Request, StatusCode};
use http_body_util::BodyExt;
use std::sync::Arc;
use tower::ServiceExt;

#[tokio::test]
async fn statici_con_fallback() {
    // Cartella statica temporanea con un solo file: index.html.
    let statica = tempfile::tempdir().unwrap();
    std::fs::write(statica.path().join("index.html"), "<html>ciao app</html>").unwrap();

    // Stato di test, ma con la cartella statica puntata sulla cartella temporanea.
    let (mut stato, _db) = comune::stato_di_test("http://127.0.0.1:1").await;
    let mut config = Config::da_env().unwrap();
    config.cartella_statica = statica.path().to_path_buf();
    stato.config = Arc::new(config);
    let router = app::router(stato);

    // Un percorso qualsiasi (rotta del frontend) restituisce index.html.
    let risposta = router
        .clone()
        .oneshot(
            Request::builder()
                .uri("/qualsiasi/percorso")
                .body(Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(risposta.status(), StatusCode::OK);
    let corpo = risposta.into_body().collect().await.unwrap().to_bytes();
    assert_eq!(String::from_utf8(corpo.to_vec()).unwrap(), "<html>ciao app</html>");

    // La radice serve index.html.
    let risposta = router.clone().oneshot(comune::get("/")).await.unwrap();
    assert_eq!(risposta.status(), StatusCode::OK);

    // Un percorso /api sconosciuto NON deve cadere su index.html: 404 JSON dell'app.
    let (codice, json) = comune::chiama(router, comune::get("/api/inesistente")).await;
    assert_eq!(codice, StatusCode::NOT_FOUND);
    assert_eq!(json["errore"]["codice"], "non_trovato");
}
