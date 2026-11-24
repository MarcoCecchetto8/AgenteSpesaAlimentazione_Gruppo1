// Avvia l'agente finto come programma a sé, per sviluppare l'interfaccia senza LM Studio:
//   cargo run --manifest-path app/backend/Cargo.toml --bin mock_agente
// Variabili: MOCK_PORTA (default 8000), MOCK_RITARDO_MS (default 40).

/// Legge un numero da una variabile d'ambiente; se manca o non è valido usa il default.
fn numero_da_env<T: std::str::FromStr>(nome: &str, default: T) -> T {
    std::env::var(nome).ok().and_then(|v| v.parse().ok()).unwrap_or(default)
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| tracing_subscriber::EnvFilter::new("info")),
        )
        .init();

    let porta: u16 = numero_da_env("MOCK_PORTA", 8000);
    let ritardo_ms: u64 = numero_da_env("MOCK_RITARDO_MS", 40);

    // 0.0.0.0: raggiungibile anche da fuori dal container, non solo da localhost.
    let ascolto = tokio::net::TcpListener::bind(("0.0.0.0", porta))
        .await
        .expect("impossibile aprire la porta del mock");
    tracing::info!("agente finto in ascolto sulla porta {porta} (ritardo {ritardo_ms} ms)");
    axum::serve(ascolto, app::mock::router(ritardo_ms)).await.unwrap();
}
