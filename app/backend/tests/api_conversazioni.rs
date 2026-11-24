mod comune;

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
