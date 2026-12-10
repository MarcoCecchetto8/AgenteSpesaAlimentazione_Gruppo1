---
tags: [adr, decisione, agente, langgraph, lm-studio, streaming]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-017 — Grafo LangGraph esplicito, client `openai` e SDK `mcp`, limiti di iterazioni e di tempo nel codice

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

## Contesto
- COM-02: ciclo modello ↔ strumenti con condizione di arresto e massimo di iterazioni espliciti nel codice. ORG-01: codice spiegabile da tutti.
- [[adr-004-scelta-modello-dal-client]] e [[adr-006-lista-passaggi]]: pensiero in streaming normalizzato, eventi a ogni iterazione, esiti precisi degli strumenti.
- L'app chiude un turno dopo 600 s totali e dopo 120 s di silenzio. Su questo PC (solo processore) un turno tipico richiede 1–3 minuti, molto di più con il pensiero alto.

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- **Strada A**: grafo LangGraph scritto da noi con nodi `modello`, `strumenti` e `chiusura` e una funzione di instradamento di poche righe; client `openai` ufficiale verso LM Studio con lettura dello stream fatta da noi (riferimento: `app/backend/src/ponte.rs`); SDK `mcp` ufficiale per i client; FastAPI per il servizio HTTP.
- Condizione di arresto: risposta del modello senza chiamate a strumenti. `MAX_ITERAZIONI` (default 6) e `TEMPO_MASSIMO_TURNO_S` (default 570, sempre sotto il limite dell'app) da variabili d'ambiente; i valori si fissano dopo le misure.
- Al limite di iterazioni o di tempo: un'ultima chiamata **senza** usare strumenti per rispondere con quanto raccolto; se fallisce, errore `limite_iterazioni` o `tempo_esaurito`.
- Eventi verso l'app tramite una **coda asincrona** letta dalla risposta HTTP, che emette da sola un `ping` dopo `INTERVALLO_PING_S` senza eventi [Claude].
- Strumenti della stessa risposta del modello eseguiti in parallelo.
- Confermato anche `confronta_prodotti` nella costruzione principale: i confronti li calcola il codice (COM-06).

## Alternative scartate
- **B, componenti pronti** (`ChatOpenAI`, `langchain-mcp-adapters`, `create_react_agent`): rischio di perdere `reasoning_content`, ciclo nascosto in un `recursion_limit`, errori degli strumenti trasformati in eccezioni, più strati da spiegare.
- **C, grafo esplicito con adattatore MCP**: poco risparmio, stesso problema degli errori.
- Stream «custom» di LangGraph per gli eventi: lega gli eventi a un'API di libreria e non risolve il battito.

## Conseguenze
- Più codice nostro (lettura dello stream, ricomposizione delle chiamate a strumento), semplice e testabile con flussi finti.
- Le API di LangGraph, `openai` e `mcp` vanno verificate sulle versioni fissate prima di scriverle.
- Dettagli: [[2026-11-30-agente-design]] § 8–10.
