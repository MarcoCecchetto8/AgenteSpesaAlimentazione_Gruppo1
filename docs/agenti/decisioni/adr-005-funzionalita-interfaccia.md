---
tags: [adr, decisione, applicazione, interfaccia]
stato: accettata
aggiornato: 2026-11-24
---

# ADR-005 — Funzionalità facoltative dell'interfaccia incluse e titolo delle conversazioni

Proposte da Claude, **confermate dall'utente il 2026-11-24**.

## 1. Pannello "Strumenti utilizzati" (UI-06): INCLUSO

> **Superato nella presentazione da [[adr-006-lista-passaggi]]**: gli strumenti non hanno più un pannello separato, ma sono righe espandibili della lista dei passaggi. Contenuto (nome, argomenti, esito, durata) e persistenza restano obbligatori come descritto sotto.

- Sotto ogni risposta dell'assistente, un pannello **espandibile** (chiuso di default) elenca gli strumenti invocati nel turno, in ordine di esecuzione, con: nome, argomenti (JSON formattato), esito (successo / errore / risultato vuoto, con messaggio), durata in ms.
- Durante lo streaming il pannello si popola in tempo reale dagli eventi `tool_start` / `tool_end` di [[contratto-app-agente]].
- Le invocazioni DEVONO essere salvate nel DB conversazioni associate al messaggio dell'assistente, così da essere visibili riaprendo la conversazione.
- Motivazione: rende verificabili TC-02 e TC-03 durante la presentazione; coerente con la trasparenza già scelta per thinking e metriche ([[adr-004-scelta-modello-dal-client]]).

## 2. Ridenominazione ed eliminazione delle conversazioni (UI-E02): INCLUSE
- Ogni voce dell'elenco conversazioni offre "Rinomina" ed "Elimina".
- **Elimina** DEVE chiedere conferma e rimuove conversazione e tutti i messaggi collegati (vincolo `ON DELETE CASCADE` o cancellazione esplicita in transazione). Se si elimina la conversazione aperta, l'area destra torna allo stato vuoto.
- **Rinomina**: titolo non vuoto dopo trim, lunghezza massima da definire in implementazione (proposta: 100 caratteri).
- Motivazione: durante i test si creeranno molte conversazioni di prova; rinominarle (es. "TC-03 con qwen") aiuta il rapporto di valutazione.

## 3. Titolo delle conversazioni: inizio del primo messaggio
- Il titolo è derivato **deterministicamente** dal primo messaggio dell'utente: testo con spazi normalizzati, troncato a ~50 caratteri senza spezzare le parole, con "…" se troncato.
- NON viene generato dal modello: con un modello locale una chiamata in più costa secondi e può fallire (UI-P03).
- Una conversazione nuova senza messaggi mostra un titolo provvisorio (es. "Nuova conversazione").
- La ridenominazione manuale (punto 2) sovrascrive il titolo derivato.

## Riferimenti
UI-02, UI-06, UI-E02 in [[requisiti-traccia-c]].
