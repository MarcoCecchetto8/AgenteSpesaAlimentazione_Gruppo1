---
tags: [adr, decisione, compose, rag, ingestion, applicazione]
stato: accettata
aggiornato: 2026-11-30
---

# ADR-030 — Indicizzazione delle linee guida automatica con `docker compose up`

Modifica [[adr-022-trasporto-mcp-linee-guida]] nella sola parte sull'ingestion («comando a parte»). Riguarda `docker-compose.yml`, file del ruolo Applicazione. Si appoggia sulle proposte [[adr-020-database-vettoriale-chroma]], [[adr-021-embedding-lm-studio-bge-m3]] e [[adr-022-trasporto-mcp-linee-guida]] (ancora `proposta`): se il gruppo le cambia, questo ADR va rivisto.

## Contesto
- CONS-06a: `docker compose up` DEVE avviare il sistema su una macchina priva di configurazioni preesistenti, seguendo il README. COM-08: il README DEVE descrivere la procedura di ingestion.
- [[adr-022-trasporto-mcp-linee-guida]] e `rag/README.md` prevedono l'ingestion come comando manuale da eseguire una volta (`docker compose run --rm mcp-linee-guida python -m rag.ingest`). Finché non viene eseguito, `cerca_linee_guida` risponde `indice_non_pronto`: alla dimostrazione su una macchina pulita è un passo facile da dimenticare.
- `python -m rag.ingest` è **idempotente** (`rag/README.md` § Pipeline di ingestion): con l'indice già aggiornato termina in pochi secondi senza chiamare LM Studio; costruisce l'indice in una collezione temporanea e sostituisce quella esistente solo a costruzione completata.

## Decisione (dell'utente, ruolo Applicazione, 2026-11-30)
- `docker-compose.yml` contiene il servizio **`ingest-linee-guida`**: stessa immagine e stessa configurazione di `mcp-linee-guida` (blocco comune `x-rag-comune`), comando `python -m rag.ingest`, `restart: "no"`. Parte a ogni `docker compose up` dopo che `vectordb` è `healthy`, porta l'indice allo stato atteso e **termina**.
- `mcp-linee-guida` **non** dipende da `ingest-linee-guida`: parte subito e risponde `indice_non_pronto` finché la prima indicizzazione non è completata.
- Nessun altro servizio dipende da `ingest-linee-guida`. Se l'indicizzazione fallisce (LM Studio spento, modello non caricato, indice creato con un altro modello), il servizio esce con un errore nei log e il resto del sistema funziona (CONS-06c).
- Ricostruzione forzata, documentata nel README: `docker compose run --rm ingest-linee-guida python -m rag.ingest --reset`. Resta valido anche il comando di [[adr-022-trasporto-mcp-linee-guida]] (`docker compose run --rm mcp-linee-guida python -m rag.ingest`), che usa la stessa immagine.

## Motivazione
- Un passo in meno alla dimostrazione e sulla macchina del docente: con LM Studio acceso e `text-embedding-bge-m3` caricato, `docker compose up` basta.
- L'idempotenza di `rag.ingest` rende innocua l'esecuzione a ogni avvio (pochi secondi), e la sostituzione sicura della collezione impedisce di lasciare l'indice a metà.
- Blocco comune `x-rag-comune`: indicizzazione e ricerca DEVONO usare stesso modello e stessa collezione (regola di `rag/AGENTS.md`); scriverli una volta sola evita che divergano.

## Conseguenze
- Prima indicizzazione: da 4 a 11 minuti, durante i quali `cerca_linee_guida` risponde `indice_non_pronto` e l'agente DEVE trattarlo come errore dello strumento ([[contratto-risultati-ricerca]]).
- L'indicizzazione carica `text-embedding-bge-m3` in LM Studio: con il caricamento automatico LM Studio potrebbe scaricare il modello di chat (rischio già annotato in [[adr-021-embedding-lm-studio-bge-m3]]). Consiglio nel README: caricare entrambi a mano.
- `docker compose ps` mostra `ingest-linee-guida` come terminato (`Exited (0)`): è il comportamento atteso, non un guasto. Con `Exited (1)` il motivo è in `docker compose logs ingest-linee-guida`.
- Il ruolo Documenti e retrieval va informato: il suo README cita ancora solo il comando manuale.
