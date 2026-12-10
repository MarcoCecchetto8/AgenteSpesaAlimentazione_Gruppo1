"""Codici d'errore fatali dell'agente (spec § 15) e relativi messaggi per l'utente."""

MESSAGGI: dict[str, str] = {
    "richiesta_non_valida": "Richiesta non valida ricevuta dall'app.",
    "lm_studio_non_raggiungibile": "LM Studio non risponde: verifica che sia acceso con il server attivo.",
    "modello_non_trovato": "Il modello scelto non è installato in LM Studio: scegline un altro.",
    "caricamento_modello_fallito": "LM Studio non è riuscito a caricare il modello (memoria insufficiente?): scegline uno più piccolo.",
    "contesto_superato": "La conversazione è troppo lunga per questo modello: aprine una nuova o aumenta il contesto in LM Studio.",
    "lm_studio_errore": "LM Studio ha restituito un errore: …",
    "lm_studio_interrotto": "La risposta di LM Studio si è interrotta: riprova.",
    "risposta_vuota": "Il modello non ha prodotto una risposta: riprova o abbassa il livello di pensiero.",
    "risposta_modello_non_valida": "Il modello non è riuscito a usare gli strumenti: prova un modello più grande.",
    "limite_iterazioni": "L'agente ha raggiunto il numero massimo di passaggi senza concludere.",
    "tempo_esaurito": "Il modello è troppo lento per questa domanda: prova un pensiero più basso o un modello più piccolo.",
    "errore_interno_agente": "Errore interno dell'agente.",
}


class ErroreAgente(Exception):
    """Errore fatale del turno: diventa un evento `error` con codice e messaggio."""

    def __init__(self, codice: str, messaggio: str | None = None):
        if codice not in MESSAGGI:
            raise ValueError(f"Codice d'errore sconosciuto: {codice}")
        self.codice = codice
        self.messaggio = messaggio if messaggio is not None else MESSAGGI[codice]
        super().__init__(self.messaggio)
