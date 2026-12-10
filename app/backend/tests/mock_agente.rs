// Verifica che l'agente finto e il client vero (`agente.rs`) si capiscano:
// il mock scrive il formato v0.1 a mano, il client lo legge con il suo parser.
mod comune;

use app::agente::{self, RichiestaChat, Traduttore};
use app::config::Config;
use app::cronologia::MessaggioAgente;
use app::eventi::EventoApp;
use futures_util::StreamExt;
use std::path::PathBuf;
use std::time::Duration;

#[tokio::test]
async fn il_client_vero_legge_il_mock() {
    let url = comune::avvia_mock().await;
    let http = reqwest::Client::new();

    // Elenco modelli: 4 modelli fissi, uno senza strumenti.
    let modelli = agente::elenco_modelli(&http, &url).await.unwrap();
    assert_eq!(modelli.len(), 4);
    let senza = modelli.iter().find(|m| m.id == "m-senza-strumenti").unwrap();
    assert!(!senza.supporta_strumenti);

    // Chat semplice: ogni evento passa dal Traduttore, alla fine deve esserci "completato".
    let config = Config {
        porta: 0,
        database_url: String::new(),
        agente_url: url,
        timeout_connessione: Duration::from_secs(1),
        timeout_primo_evento: Duration::from_secs(2),
        timeout_inattivita: Duration::from_secs(1),
        timeout_totale: Duration::from_secs(5),
        cartella_statica: PathBuf::from("."),
        lm_studio_url: "http://127.0.0.1:9".to_string(),
        modello_embedding: "text-embedding-bge-m3".to_string(),
    };
    let richiesta = RichiestaChat {
        versione: "0.1".into(),
        modello: "m-completo".into(),
        livello_ragionamento: Some("medium".into()),
        messaggi: vec![MessaggioAgente {
            ruolo: "utente".into(),
            contenuto: "ciao".into(),
            strumenti: vec![],
        }],
    };
    let mut flusso = Box::pin(agente::avvia_chat(&http, &config, &richiesta).await.unwrap());
    let mut traduttore = Traduttore::new("m", "m-completo", Some("medium"));
    let mut tutti: Vec<EventoApp> = Vec::new();
    while let Some(ev) = flusso.next().await {
        tutti.extend(traduttore.traduci(ev.expect("evento non valido dal mock")));
    }
    assert!(traduttore.concluso());
    assert_eq!(tutti.last(), Some(&EventoApp::Fine { stato: "completato".into() }));
}
