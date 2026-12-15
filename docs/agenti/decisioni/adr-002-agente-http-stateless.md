---
tags: [adr, decisione, agente, integrazione]
stato: proposta
aggiornato: 2026-12-10
---

# ADR-002 — Agente come servizio HTTP stateless

## Contesto
Confermato dall'utente: l'agente è scritto in **Python + LangGraph** ed è esposto come **servizio HTTP**. Da decidere dove vive la memoria della conversazione.

## Decisione (proposta da Claude, non contestata dall'utente; da confermare con i compagni)
- L'agente è **stateless**: non persiste conversazioni. A ogni richiesta riceve dal backend app l'intera cronologia della conversazione selezionata e restituisce risposta, fonti e strumenti usati.
- L'unica memoria persistente delle conversazioni è il DB SQLite dell'app.
- NON usare il checkpointer persistente di LangGraph per la memoria tra richieste.

## Motivazione
- Soddisfa UI-P02 per costruzione: l'agente vede solo ciò che il backend gli invia.
- Una sola fonte di verità per le conversazioni → nessuna desincronizzazione tra due database.
- Gli allergeni dichiarati in messaggi precedenti (C-F02) arrivano all'agente tramite la cronologia.
- L'agente si può riavviare o sostituire senza perdere dati.

## Conseguenze
- Il formato della cronologia inviata DEVE essere definito in [[contratto-app-agente]].
- Con conversazioni lunghe la cronologia può superare il contesto del modello locale: serve una politica di troncamento **[DA DEFINIRE]** (vedi [[domande-aperte]]).
- Contenuto della cronologia: **modificato da [[adr-014-strumenti-nella-cronologia]]** (2026-12-10). L'app invia i testi utente/assistente, senza ragionamento, e per ogni risposta dell'assistente la sintesi degli strumenti usati (campo facoltativo `strumenti` di [[contratto-app-agente]]: nome, argomenti, esito, `risultato_sintesi`). Per avere di nuovo i valori completi l'agente richiama gli strumenti.
