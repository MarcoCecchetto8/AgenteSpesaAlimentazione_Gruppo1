---
tags: [adr, decisione, applicazione]
stato: accettata
aggiornato: 2026-11-24
---

# ADR-001 — Stack del componente Applicazione: React + Rust (Axum) + SQLite

## Contesto
Il ruolo Applicazione (frontend, backend, DB conversazioni, Docker Compose) è dell'utente. I compagni usano Python + LangGraph per l'agente, esposto come servizio HTTP ([[adr-002-agente-http-stateless]]). L'utente **non conosce Rust** e vuole impararlo; obiettivo dichiarato: "velocità e solidità del codice". Scadenza 2026-12-16; ORG-01 impone che ogni membro sappia spiegare ogni parte.

## Decisione
- Frontend: **React** (build statica; tooling proposto: Vite + TypeScript — da confermare).
- Backend: **Rust** con **Axum** (HTTP), **Tokio** (runtime async), **sqlx** (SQLite, query verificate a compile time), **reqwest** (client HTTP verso l'agente), **serde** (JSON).
- DB conversazioni: **SQLite**, file su volume Docker.
- Il backend Rust serve anche i file statici della build React → un solo container `app`.

## Alternative scartate
- **Tutto Rust (Leptos/Yew, WebAssembly)**: ecosistema UI più piccolo, rendering Markdown/tabelle più laborioso, tooling Docker più complesso; rischio alto senza beneficio per la valutazione.
- **React + Python (FastAPI)**: stesso linguaggio dei compagni, più rapido da scrivere; scartata per volontà dell'utente di imparare Rust. Resta come **piano di riserva**.

## Conseguenze
- "Velocità": irrilevante come prestazione runtime — la latenza è dominata dal modello locale (secondi) rispetto al backend (millisecondi). Il beneficio reale è la **solidità**: tipi forti, `Result` per gli errori, assenza di null, SQL verificato in compilazione.
- Prima compilazione Rust in Docker lenta → build multi-stage con caching delle dipendenze (es. `cargo-chef`).
- Il backend DEVE restare minimale e leggibile (≈5–6 endpoint, 2 tabelle) perché i compagni devono saperlo spiegare (ORG-01).
- **Checkpoint 2026-12-03**: se a quella data il backend Rust non crea, elenca e recupera conversazioni e messaggi su SQLite, si passa a FastAPI mantenendo invariati frontend e [[contratto-app-agente]].
