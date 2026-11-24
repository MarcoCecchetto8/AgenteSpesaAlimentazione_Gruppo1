use app::config::Config;
use app::db;
use app::stato::StatoApp;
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

    // Apre il database, applica le migrazioni. Senza DB l'app non può funzionare:
    // `expect` fa terminare il programma subito con un messaggio chiaro.
    let db = db::connetti(&config.database_url)
        .await
        .expect("impossibile aprire il database");

    // Le risposte rimaste "in corso" da un riavvio precedente non finiranno mai.
    let recuperati = db::recupera_interrotti(&db)
        .await
        .expect("recupero dei messaggi interrotti fallito");
    tracing::info!("messaggi interrotti recuperati all'avvio: {recuperati}");

    let porta = config.porta;
    // Il timeout di connessione si imposta sul Client (non sulla singola richiesta):
    // se l'agente è spento, l'errore arriva in fretta invece di restare appesi (CONS-06c).
    // NON mettiamo un timeout totale: lo stream della chat può durare minuti.
    let http = reqwest::Client::builder()
        .connect_timeout(config.timeout_connessione)
        .build()
        .expect("impossibile creare il client HTTP");
    let stato = StatoApp {
        db,
        config: Arc::new(config),
        http,
        generazione_attiva: Arc::new(Mutex::new(None)),
    };

    let indirizzo = format!("0.0.0.0:{porta}");
    let ascolto = tokio::net::TcpListener::bind(&indirizzo)
        .await
        .expect("impossibile aprire la porta");
    tracing::info!("backend in ascolto su {indirizzo}");
    axum::serve(ascolto, app::router(stato)).await.unwrap();
}
