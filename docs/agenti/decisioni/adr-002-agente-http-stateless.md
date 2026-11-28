---
tags: [adr, decisione, agente, integrazione]
stato: proposta
aggiornato: 2026-11-28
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
- Contenuto della cronologia: la proposta v0.1 di [[contratto-app-agente]], già implementata dall'app (`app/backend/src/cronologia.rs`), invia **solo i testi** utente/assistente, senza ragionamento né risultati degli strumenti dei turni precedenti. Conseguenza: nei turni successivi l'agente richiama gli strumenti per avere di nuovo codici a barre e valori. Da confermare con il ruolo Agente insieme al contratto (DA-10).
