---
tags: [domande-aperte, rag, proposta]
stato: proposta
aggiornato: 2026-11-24
---

# Righe proposte per [[domande-aperte]]

Righe da aggiungere a `docs/agenti/domande-aperte.md`, da adattare al formato del file quando
il repository del gruppo sarà disponibile. Questo file NON sostituisce `domande-aperte.md`.

- **Invocazione di `cerca_linee_guida`**: import Python nel server MCP, server MCP dedicato o servizio HTTP? Da questa scelta dipendono l'immagine Docker dell'agente e le variabili d'ambiente. (RAG ↔ Agente e strumenti) — vedi [[brief-ruolo-rag]]
- **Catalogo prodotti**: in quale cartella vanno `catalogo.db`, `fetch_off.py` e i relativi test? Chi li mantiene? Per ora restano in `retrieval/`. (RAG ↔ Agente e strumenti)
- **Compose**: il ruolo Applicazione accetta i servizi `chroma` (immagine `chromadb/chroma:1.5.9`) e `ingest` proposti in `rag/README.md`? L'ingestion va eseguita a ogni `docker compose up` (è idempotente) o solo la prima volta?
- **Prerequisiti LM Studio**: oltre al modello linguistico va caricato `text-embedding-bge-m3`. Il README della radice deve indicarlo.
- **File nel repository**: si includono il PDF CREA (4 MB, documento pubblico) e i risultati della valutazione (`eval_results/`)?
