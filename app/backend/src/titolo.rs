/// Lunghezza massima del titolo, in caratteri (non in byte).
const MASSIMO: usize = 50;

/// Titolo provvisorio, usato anche quando il testo è vuoto.
pub const TITOLO_PREDEFINITO: &str = "Nuova conversazione";

/// Ricava il titolo di una conversazione dal primo messaggio dell'utente.
/// Regole: spazi normalizzati; fino a 50 caratteri si tiene tutto; oltre,
/// si taglia all'ultimo spazio (per non spezzare una parola) e si aggiunge `…`.
pub fn deriva_titolo(testo: &str) -> String {
    // split_whitespace salta spazi, tab e a-capo; join li riunisce con uno spazio solo.
    let normalizzato = testo.split_whitespace().collect::<Vec<_>>().join(" ");
    if normalizzato.is_empty() {
        return TITOLO_PREDEFINITO.to_string();
    }

    // Lavoriamo su un Vec<char>: tagliare una &str a un indice di byte andrebbe
    // in panic con lettere accentate o emoji, che occupano più byte.
    let caratteri: Vec<char> = normalizzato.chars().collect();
    if caratteri.len() <= MASSIMO {
        return normalizzato;
    }

    // Guardiamo 51 caratteri: se il 51° è uno spazio, i primi 50 sono parole intere.
    let finestra = &caratteri[..MASSIMO + 1];
    let fine = match finestra.iter().rposition(|c| *c == ' ') {
        Some(posizione_spazio) => posizione_spazio,
        None => MASSIMO, // nessuno spazio: taglio netto
    };
    let mut titolo: String = caratteri[..fine].iter().collect();
    titolo.push('…');
    titolo
}

#[cfg(test)]
mod test {
    use super::*;

    #[test]
    fn normalizza_gli_spazi() {
        assert_eq!(deriva_titolo("  Ciao   mondo \n"), "Ciao mondo");
    }

    #[test]
    fn testo_vuoto_da_titolo_predefinito() {
        assert_eq!(deriva_titolo(""), "Nuova conversazione");
        assert_eq!(deriva_titolo("   "), "Nuova conversazione");
    }

    #[test]
    fn titolo_lungo_taglia_all_ultimo_spazio() {
        let lungo = "Sono allergico alla frutta a guscio quale biscotto posso comprare oggi";
        let t = deriva_titolo(lungo);
        assert!(t.ends_with('…') && t.chars().count() <= 51 && !t.contains("  "));
        assert_eq!(t, "Sono allergico alla frutta a guscio quale biscotto…");
    }

    #[test]
    fn titolo_multibyte_non_va_in_panic() {
        let t = deriva_titolo(&"àèìòù🍪".repeat(20));
        assert_eq!(t.chars().count(), 51); // 50 caratteri senza spazi + "…"
    }

    #[test]
    fn titolo_di_esattamente_50_caratteri_resta_intero() {
        let t = "a".repeat(50);
        assert_eq!(deriva_titolo(&t), t);
    }
}
