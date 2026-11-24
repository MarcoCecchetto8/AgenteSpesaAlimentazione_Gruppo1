---
tags: [brief, ruolo, rag, retrieval, mcp]
stato: bozza
aggiornato: 2026-11-24
---

# Brief — Ruolo Documenti e retrieval (`rag/`)

Documento di partenza per il ruolo Documenti e retrieval e per gli assistenti AI che lavorano per esso. Raccoglie ciò che il resto del sistema si aspetta da questo componente. Le decisioni marcate `proposta` sono modificabili: proporre la modifica nel documento citato e avvisare il gruppo.

## Responsabilità (da ORG, [[requisiti-traccia-c]])
Acquisizione, pulizia, chunking, metadati, embedding, indicizzazione e strumento di ricerca sulle Linee guida CREA 2018.

## Requisiti assegnati
| ID | Sintesi | Note |
|---|---|---|
| COM-04 | ricerca come **strumento** dell'agente; chunk con metadati in un **database vettoriale**, interrogabili con **filtri sui metadati** | |
| COM-05 | le fonti citate devono essere presenti nei risultati restituiti | serve un `chunk_id` stabile (proposta) |
| C-D01 | corpus: *Linee guida per una sana alimentazione*, revisione 2018, CREA (copia anche su EpiCentro ISS) | versionare il PDF o il comando che lo scarica in `data/` |
| C-D02 | *(facoltativo)* capitoli del Dossier scientifico, elencati nel README | se usati, serve il campo `documento` |
| C-D03 | metadati minimi per chunk: **direttiva** (capitolo), **sezione**, **pagina** | |
| C-D04 | filtro per **direttiva** | |
| C-T01 | `cerca_linee_guida(query, direttiva?, k)` → passaggi con testo, direttiva, sezione, pagina, punteggio; errore: nessun risultato pertinente | |
| COM-08 / CONS-02 | il DB vettoriale si avvia con `docker compose up`; lo **script di ingestion** è consegnato e il suo comando è nel README | |

## Interfacce
- **Risultati della ricerca**: [[contratto-risultati-ricerca]] (bozza). Campi obbligatori `testo`, `direttiva`, `sezione`, `pagina`, `punteggio`; proposti `id`/`chunk_id`, `documento`, `url`. Da definire: scala e verso del punteggio, soglia di "non pertinente", comportamento con filtro `direttiva` inesistente.
- **Come arriva all'app**: l'agente inoltra le fonti nell'evento `sources` di [[contratto-app-agente]] con i campi `documento`, `direttiva`, `sezione`, `pagina`, `url`, `chunk_id`. L'interfaccia le mostra sotto la risposta (UI-05).
- **Proposta** ([[adr-007-monorepo]]): `cerca_linee_guida` è esposto da un **server MCP vostro** in `rag/` (`mcp-linee-guida`), così il confine di proprietà è netto e potete testarlo da soli. Da confermare con il ruolo Agente (DA-12).

## Decisioni aperte che vi riguardano
Da [[domande-aperte]]: DA-10 (formato definitivo delle fonti), DA-12 (trasporto MCP e servizi nel compose), DA-13 (database vettoriale — Chroma, Qdrant, pgvector… — e dove si calcolano gli embedding: LM Studio o modello nel container).

Attenzione nella scelta degli embedding: se usate LM Studio, anche l'ingestion dipende da LM Studio acceso; se usate un modello nel container, l'immagine cresce ma il RAG funziona da solo. Va scritto in un ADR.

## Da consegnare
- `rag/` con pipeline di ingestion, server MCP (se confermato), `Dockerfile`, `AGENTS.md` del componente.
- Servizio del database vettoriale nel `docker-compose.yml` (da concordare con il ruolo Applicazione, che possiede il file) con volume persistente.
- Contributo ai casi di prova TC-01 (quesito sui documenti) e TC-04 (quesito senza evidenze).
