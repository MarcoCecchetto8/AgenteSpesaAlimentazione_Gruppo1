// TEMPORANEO, SOLO PER PROVE: agente ponte verso LM Studio (vedi src/ponte.rs).
// Da cancellare quando arriva l'agente vero.
//   cargo run --manifest-path app/backend/Cargo.toml --bin agente_ponte
// Variabili: PONTE_PORTA (default 8000), LMSTUDIO_URL (default http://host.docker.internal:1234).

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| tracing_subscriber::EnvFilter::new("info")),
        )
        .init();

    let porta: u16 = std::env::var("PONTE_PORTA").ok().and_then(|v| v.parse().ok()).unwrap_or(8000);
    let lmstudio_url = std::env::var("LMSTUDIO_URL")
        .unwrap_or_else(|_| "http://host.docker.internal:1234".to_string());

    let ascolto = tokio::net::TcpListener::bind(("0.0.0.0", porta))
        .await
        .expect("impossibile aprire la porta del ponte");
    tracing::info!("agente ponte in ascolto sulla porta {porta}, LM Studio: {lmstudio_url}");
    axum::serve(ascolto, app::ponte::router(lmstudio_url)).await.unwrap();
}
