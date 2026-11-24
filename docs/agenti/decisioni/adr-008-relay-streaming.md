---
tags: [adr, decisione, applicazione, streaming, backend]
stato: accettata
aggiornato: 2026-11-24
---

# ADR-008 — Il backend fa da tramite allo streaming e salva ogni passaggio appena concluso

## Decisione (dell'utente, 2026-11-24, opzione "A")
Il backend Rust riceve il messaggio dal browser, avvia un **task in background** che consuma lo stream di eventi dell'agente, **inoltra** ogni evento al browser via SSE e **scrive in SQLite ogni passaggio appena concluso**. Il task è **indipendente dalla connessione del browser**: se il browser si disconnette, il task prosegue fino alla fine e salva tutto.

## Alternative valutate
| Opzione | Esito | Motivo |
|---|---|---|
| A — tramite + salvataggio incrementale | **scelta** | parziale salvato in caso di errore; risposta completata anche a scheda chiusa |
| B — tramite + salvataggio solo a fine risposta | scartata | perde il parziale in caso di errore (contro [[adr-004-scelta-modello-dal-client]]); legata alla connessione |
| C — browser legge direttamente lo stream dell'agente | scartata | viola ADR-004 (il browser non parla con l'agente); la memoria dipende dal browser |
| D — WebSocket invece di SSE | scartata | bidirezionalità non necessaria; SSE è HTTP semplice. Un eventuale "interrompi" si farebbe con una POST separata |

## Conseguenze
- Il backend DEVE impedire due generazioni contemporanee nella stessa conversazione (HTTP 409), applicando UI-04 anche lato server.
- Lo stream verso il browser è la risposta di una `POST` (letta con `fetch` + `ReadableStream`), non `EventSource` (solo GET).
- All'avvio il backend DEVE marcare come interrotti i messaggi rimasti "in corso" per un riavvio o un crash.
- Dettagli implementativi: [[2026-11-24-applicazione-design]].
