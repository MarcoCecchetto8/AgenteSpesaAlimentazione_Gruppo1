// Costruisce la cronologia da mandare all'agente (UI-P02, design §8 punto 3).
use crate::modelli_dati::MessaggioStorico;
use serde::{Deserialize, Serialize};

/// Un messaggio come lo vuole l'agente: solo ruolo e contenuto
/// (niente ragionamento né passaggi, vedi adr-004).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MessaggioAgente {
    pub ruolo: String,
    pub contenuto: String,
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
        risultato.push(MessaggioAgente {
            ruolo: m.ruolo.clone(),
            contenuto: m.contenuto.clone(),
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
            ruolo: ruolo.to_string(),
            contenuto: contenuto.to_string(),
            stato: stato.to_string(),
        }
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
