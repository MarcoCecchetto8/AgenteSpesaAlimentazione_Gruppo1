// Controllo del modello di embedding in LM Studio (adr-032-avviso-modello-embedding).
// È l'UNICA cosa che l'app chiede a LM Studio, e solo in lettura: la chat passa
// sempre dall'agente. Serve a mostrare nell'interfaccia un avviso quando la
// ricerca nelle linee guida (RAG) non può funzionare perché manca il modello.
use serde::Serialize;
use serde_json::Value;
use std::time::Duration;

/// Cosa sappiamo del modello di embedding. Nel JSON diventa una stringa in
/// snake_case: "ok", "non_caricato", "mancante", "sconosciuto".
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum StatoEmbedding {
    /// Scaricato e caricato: il RAG può calcolare gli embedding.
    Ok,
    /// Scaricato ma non caricato in memoria.
    NonCaricato,
    /// LM Studio risponde ma il modello non c'è proprio (da scaricare).
    Mancante,
    /// LM Studio non risponde o la risposta non si capisce: non possiamo dirlo.
    Sconosciuto,
}

/// Chiede a LM Studio l'elenco dei modelli (`GET /api/v1/models`, lo stesso
/// che usa l'agente) e cerca quello di embedding. Mai più di 2 secondi:
/// `/api/salute` non deve diventare lenta se LM Studio è spento.
pub async fn stato_embedding(
    http: &reqwest::Client,
    lm_studio_url: &str,
    modello: &str,
) -> StatoEmbedding {
    let risposta = http
        .get(format!("{lm_studio_url}/api/v1/models"))
        .timeout(Duration::from_secs(2))
        .send()
        .await;
    let Ok(risposta) = risposta else {
        return StatoEmbedding::Sconosciuto;
    };
    if !risposta.status().is_success() {
        return StatoEmbedding::Sconosciuto;
    }
    match risposta.json::<Value>().await {
        Ok(elenco) => valuta(&elenco, modello),
        Err(_) => StatoEmbedding::Sconosciuto,
    }
}

/// La parte "pura" (senza rete), facile da testare. Formato di LM Studio:
/// `{"models": [{"key": "text-embedding-bge-m3", "loaded_instances": [...]}, ...]}`.
pub fn valuta(elenco: &Value, modello: &str) -> StatoEmbedding {
    let Some(modelli) = elenco.get("models").and_then(Value::as_array) else {
        return StatoEmbedding::Sconosciuto;
    };
    // `find` restituisce il primo elemento che soddisfa la condizione (o None).
    let trovato = modelli
        .iter()
        .find(|m| m.get("key").and_then(Value::as_str) == Some(modello));
    match trovato {
        None => StatoEmbedding::Mancante,
        Some(m) => {
            // Caricato = almeno un'istanza in memoria.
            let istanze = m
                .get("loaded_instances")
                .and_then(Value::as_array)
                .map_or(0, Vec::len);
            if istanze > 0 {
                StatoEmbedding::Ok
            } else {
                StatoEmbedding::NonCaricato
            }
        }
    }
}

#[cfg(test)]
mod test {
    use super::*;
    use serde_json::json;

    const BGE: &str = "text-embedding-bge-m3";

    #[test]
    fn caricato_e_ok() {
        let elenco = json!({"models": [
            {"key": "qwen3", "loaded_instances": []},
            {"key": BGE, "loaded_instances": [{"id": BGE}]}
        ]});
        assert_eq!(valuta(&elenco, BGE), StatoEmbedding::Ok);
    }

    #[test]
    fn scaricato_ma_non_caricato() {
        let elenco = json!({"models": [{"key": BGE, "loaded_instances": []}]});
        assert_eq!(valuta(&elenco, BGE), StatoEmbedding::NonCaricato);
        // Campo assente: lo trattiamo come "non caricato".
        let elenco = json!({"models": [{"key": BGE}]});
        assert_eq!(valuta(&elenco, BGE), StatoEmbedding::NonCaricato);
    }

    #[test]
    fn mancante_se_ce_solo_un_altro_embedding() {
        let elenco = json!({"models": [
            {"key": "text-embedding-nomic-embed-text-v1.5", "loaded_instances": [{}]}
        ]});
        assert_eq!(valuta(&elenco, BGE), StatoEmbedding::Mancante);
    }

    #[test]
    fn formato_inatteso_e_sconosciuto() {
        assert_eq!(valuta(&json!({"data": []}), BGE), StatoEmbedding::Sconosciuto);
        assert_eq!(valuta(&json!([1, 2]), BGE), StatoEmbedding::Sconosciuto);
    }

    #[test]
    fn json_in_snake_case() {
        assert_eq!(serde_json::to_value(StatoEmbedding::NonCaricato).unwrap(), json!("non_caricato"));
    }

    #[tokio::test]
    async fn lm_studio_spento_e_sconosciuto() {
        let http = reqwest::Client::new();
        let stato = stato_embedding(&http, "http://127.0.0.1:9", BGE).await;
        assert_eq!(stato, StatoEmbedding::Sconosciuto);
    }
}
