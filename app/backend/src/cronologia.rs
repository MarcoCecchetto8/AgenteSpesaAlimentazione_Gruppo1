// Costruisce la cronologia da mandare all'agente (UI-P02, design §8 punto 3).
use crate::modelli_dati::{MessaggioStorico, StrumentoStorico};
use serde::{Deserialize, Serialize};
use serde_json::Value;

/// Un messaggio come lo vuole l'agente: ruolo, contenuto e, solo per le
/// risposte dell'assistente, gli strumenti usati in quel turno
/// (niente ragionamento né altri passaggi, vedi adr-004 e adr-014).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MessaggioAgente {
    pub ruolo: String,
    pub contenuto: String,
    // Campo facoltativo del contratto: se la lista è vuota la chiave non
    // compare proprio nel JSON (`skip_serializing_if`), e un JSON senza la
    // chiave si legge come lista vuota (`default`).
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub strumenti: Vec<StrumentoAgente>,
}

/// Uno strumento usato in un turno precedente, nel formato del
/// contratto-app-agente: `{nome, argomenti, esito, risultato_sintesi}`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct StrumentoAgente {
    pub nome: String,
    /// Sempre un oggetto JSON (`{}` se nel database non c'era niente di valido).
    pub argomenti: Value,
    /// `"ok"` o `"errore"`, come l'ha mandato l'agente.
    pub esito: String,
    /// `None` diventa `null` nel JSON: il contratto prevede stringa o `null`.
    pub risultato_sintesi: Option<String>,
}

/// Da una riga di `passaggi` allo strumento per l'agente.
/// `None` se manca il nome: senza nome l'agente non saprebbe cosa farsene.
fn strumento_per_agente(s: &StrumentoStorico) -> Option<StrumentoAgente> {
    // `?` su un Option: se è `None` la funzione esce subito restituendo `None`.
    let nome = s.strumento_nome.clone()?;

    // Gli argomenti sono salvati come testo JSON: li rileggiamo. Se il testo
    // manca, non è JSON o non è un oggetto, mandiamo un oggetto vuoto.
    let argomenti = s
        .argomenti_json
        .as_deref()
        .and_then(|testo| serde_json::from_str::<Value>(testo).ok())
        .filter(|v| v.is_object())
        .unwrap_or_else(|| Value::Object(serde_json::Map::new()));

    // `esito_json` è l'oggetto salvato a fine strumento:
    // {"esito": "ok", "risultato_sintesi": "…"} oppure {"esito": "errore", "errore": "…"}.
    let esito_json: Value = s
        .esito_json
        .as_deref()
        .and_then(|testo| serde_json::from_str(testo).ok())
        .unwrap_or(Value::Null);
    // Senza esito (strumento mai chiuso) lo trattiamo come un errore.
    let esito = esito_json
        .get("esito")
        .and_then(Value::as_str)
        .unwrap_or("errore")
        .to_string();
    let risultato_sintesi = esito_json
        .get("risultato_sintesi")
        .and_then(Value::as_str)
        .map(str::to_string);

    Some(StrumentoAgente { nome, argomenti, esito, risultato_sintesi })
}

/// Dallo storico della conversazione alla lista per l'agente.
/// - Le risposte dell'assistente in `errore` o `in_corso` si escludono:
///   non sono risposte vere del modello.
/// - Così possono restare due messaggi utente di fila, e alcuni template di
///   chat rifiutano ruoli non alternati: li uniamo in uno, separati da una
///   riga vuota (l'informazione, es. un'allergia, non si perde).
pub fn costruisci(storico: &[MessaggioStorico]) -> Vec<MessaggioAgente> {
    let mut risultato: Vec<MessaggioAgente> = Vec::new();

    for m in storico {
        if m.ruolo == "assistente" && m.stato != "completato" {
            continue;
        }
        // `last_mut` dà l'ultimo messaggio già inserito (se c'è), modificabile.
        if let Some(ultimo) = risultato.last_mut() {
            if ultimo.ruolo == "utente" && m.ruolo == "utente" {
                ultimo.contenuto.push_str("\n\n");
                ultimo.contenuto.push_str(&m.contenuto);
                continue;
            }
        }
        // `filter_map` tiene solo i `Some`: gli strumenti senza nome spariscono.
        let strumenti = m.strumenti.iter().filter_map(strumento_per_agente).collect();
        risultato.push(MessaggioAgente {
            ruolo: m.ruolo.clone(),
            contenuto: m.contenuto.clone(),
            strumenti,
        });
    }
    risultato
}

#[cfg(test)]
mod test {
    use super::*;

    /// Crea un `MessaggioStorico` con meno fatica.
    fn h(ruolo: &str, contenuto: &str, stato: &str) -> MessaggioStorico {
        MessaggioStorico {
            id: String::new(),
            ruolo: ruolo.to_string(),
            contenuto: contenuto.to_string(),
            stato: stato.to_string(),
            strumenti: Vec::new(),
        }
    }

    /// Crea uno `StrumentoStorico` come lo legge `db::messaggi_per_cronologia`.
    fn st(nome: Option<&str>, argomenti: Option<&str>, esito: Option<&str>) -> StrumentoStorico {
        StrumentoStorico {
            strumento_nome: nome.map(str::to_string),
            argomenti_json: argomenti.map(str::to_string),
            esito_json: esito.map(str::to_string),
        }
    }

    #[test]
    fn strumenti_della_risposta_nel_formato_del_contratto() {
        let mut risposta = h("assistente", "Oro Saiwa contiene glutine.", "completato");
        risposta.strumenti = vec![
            st(
                Some("cerca_prodotto"),
                Some(r#"{"nome":"Oro Saiwa"}"#),
                Some(r#"{"esito":"ok","risultato_sintesi":"1 prodotto: Oro Saiwa"}"#),
            ),
            st(
                Some("verifica_allergeni"),
                Some(r#"{"codice":"800"}"#),
                Some(r#"{"esito":"errore","errore":"catalogo spento"}"#),
            ),
        ];
        let c = costruisci(&[h("utente", "Oro Saiwa?", "completato"), risposta]);

        assert!(c[0].strumenti.is_empty());
        assert_eq!(c[1].strumenti.len(), 2);
        assert_eq!(c[1].strumenti[0].nome, "cerca_prodotto");
        assert_eq!(c[1].strumenti[0].argomenti, serde_json::json!({"nome": "Oro Saiwa"}));
        assert_eq!(c[1].strumenti[0].esito, "ok");
        assert_eq!(c[1].strumenti[0].risultato_sintesi.as_deref(), Some("1 prodotto: Oro Saiwa"));
        assert_eq!(c[1].strumenti[1].esito, "errore");
        assert_eq!(c[1].strumenti[1].risultato_sintesi, None);
    }

    #[test]
    fn strumenti_con_dati_mancanti_o_rovinati() {
        let mut risposta = h("assistente", "ok", "completato");
        risposta.strumenti = vec![
            st(None, Some("{}"), Some(r#"{"esito":"ok"}"#)), // senza nome: scartato
            st(Some("cerca_prodotto"), Some("non è json"), None), // mai chiuso
            st(Some("cerca_linee_guida"), Some(r#"["lista"]"#), Some(r#"{"esito":"ok"}"#)),
        ];
        let c = costruisci(&[h("utente", "?", "completato"), risposta]);
        let s = &c[1].strumenti;
        assert_eq!(s.len(), 2);
        assert_eq!(s[0].argomenti, serde_json::json!({}));
        assert_eq!(s[0].esito, "errore");
        assert_eq!(s[1].argomenti, serde_json::json!({}));
        assert_eq!(s[1].risultato_sintesi, None);
    }

    #[test]
    fn json_senza_chiave_strumenti_se_la_lista_e_vuota() {
        let c = costruisci(&[h("utente", "ciao", "completato")]);
        let json = serde_json::to_value(&c[0]).unwrap();
        assert_eq!(json, serde_json::json!({"ruolo": "utente", "contenuto": "ciao"}));
    }

    #[test]
    fn json_con_risultato_sintesi_null() {
        let mut risposta = h("assistente", "no", "completato");
        risposta.strumenti =
            vec![st(Some("cerca_prodotto"), Some("{}"), Some(r#"{"esito":"errore"}"#))];
        let c = costruisci(&[h("utente", "?", "completato"), risposta]);
        let json = serde_json::to_value(&c[1]).unwrap();
        assert_eq!(
            json["strumenti"],
            serde_json::json!([{
                "nome": "cerca_prodotto", "argomenti": {},
                "esito": "errore", "risultato_sintesi": null
            }])
        );
    }

    #[test]
    fn esclude_errori_e_in_corso_e_unisce_utenti_consecutivi() {
        let s = [
            h("utente", "sono allergico alle noci", "completato"),
            h("assistente", "", "errore"),
            h("utente", "quale biscotto?", "completato"),
            h("assistente", "", "in_corso"),
        ];
        let c = costruisci(&s);
        assert_eq!(c.len(), 1);
        assert_eq!(c[0].ruolo, "utente");
        assert_eq!(c[0].contenuto, "sono allergico alle noci\n\nquale biscotto?");
    }

    #[test]
    fn alterna_normalmente() {
        let s = [
            h("utente", "ciao", "completato"),
            h("assistente", "salve", "completato"),
            h("utente", "grazie", "completato"),
        ];
        let c = costruisci(&s);
        assert_eq!(c.len(), 3);
        assert_eq!(c[1].ruolo, "assistente");
        assert_eq!(c[1].contenuto, "salve");
    }
}
