use app::config::Config;
use app::stato::StatoApp;
use sqlx::sqlite::{SqliteConnectOptions, SqlitePoolOptions};
use std::str::FromStr;
use std::sync::{Arc, Mutex};

#[tokio::main]
async fn main() {
    // Il livello dei log si regola con RUST_LOG (default: info).
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| tracing_subscriber::EnvFilter::new("info")),
        )
        .init();

    let config = match Config::da_env() {
        Ok(c) => c,
        Err(e) => {
            eprintln!("Configurazione non valida: {e}");
            std::process::exit(1);
        }
    };

    let opzioni = SqliteConnectOptions::from_str(&config.database_url)
        .expect("DATABASE_URL non valido")
        .create_if_missing(true);
    let db = SqlitePoolOptions::new()
        .connect_with(opzioni)
        .await
        .expect("impossibile aprire il database");

    let porta = config.porta;
    let stato = StatoApp {
        db,
        config: Arc::new(config),
        http: reqwest::Client::new(),
        generazione_attiva: Arc::new(Mutex::new(None)),
    };

    let indirizzo = format!("0.0.0.0:{porta}");
    let ascolto = tokio::net::TcpListener::bind(&indirizzo)
        .await
        .expect("impossibile aprire la porta");
    tracing::info!("backend in ascolto su {indirizzo}");
    axum::serve(ascolto, app::router(stato)).await.unwrap();
}
