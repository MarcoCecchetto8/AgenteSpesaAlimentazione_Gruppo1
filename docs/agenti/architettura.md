---
tags: [architettura, agenti]
stato: proposta
aggiornato: 2026-11-28
---

# Architettura del sistema

Stato `proposta`: la struttura generale è concordata con l'utente; i dettagli marcati **[DA DEFINIRE]** sono in [[domande-aperte]] e NON vanno decisi autonomamente.

## Diagramma

```
┌─────────┐  HTTP/JSON (+SSE)  ┌──────────────────────┐  HTTP/JSON (+SSE)  ┌─────────────────────┐
│ Browser │ ─────────────────▶ │ app (Rust + Axum)    │ ─────────────────▶ │ agente (Python +    │
│ (React) │ ◀───────────────── │ serve anche la build │ ◀───────────────── │ LangGraph, HTTP)    │
└─────────┘                    │ statica di React     │                    └──────────┬──────────┘
                               └──────────┬───────────┘                               │ MCP
                                          │ sqlx                                       ▼
                                 ┌────────▼────────┐                 ┌───────────────────┐ ┌────────────────────┐
                                 │ SQLite          │                 │ mcp-linee-guida   │ │ mcp-prodotti       │
                                 │ conversazioni   │                 │ (rag/, proposta)  │ │ (agente/, proposta)│
                                 │ (volume Docker) │                 │ cerca_linee_guida │ │ cerca_prodotto     │
                                 └─────────────────┘                 │                   │ │ verifica_allergeni │
                                                                     │                   │ │ confronta_prodotti?│
                                                                     └─────────┬─────────┘ └─────────┬──────────┘
                                                                               ▼                     ▼
                                                                     ┌──────────────┐       ┌──────────────┐
                                                                     │ DB vettoriale│       │ catalogo OFF │
                                                                     │ (linee guida)│       │ locale (DB)  │
                                                                     └──────────────┘       └──────────────┘
                    host (fuori da Docker):  LM Studio  ◀── http://host.docker.internal:1234/v1 ── agente
```

## Componenti e responsabilità

| Componente | Tecnologia | Proprietario | Responsabilità | Requisiti |
|---|---|---|---|---|
| Frontend | React (build statica) | Applicazione (utente) | UI a due colonne, rendering Markdown, fonti, pannello strumenti, indicatore di attesa, blocco invio durante l'elaborazione | UI-01..UI-07 |
| Backend app | Rust + Axum + sqlx | Applicazione (utente) | API REST per conversazioni e messaggi; carica la cronologia della conversazione selezionata e la inoltra all'agente; salva risposta, fonti e strumenti; converte errori/timeout dell'agente in messaggi di errore nella conversazione | UI-P01..P03, COM-10 |
| DB conversazioni | SQLite su volume Docker | Applicazione (utente) | persistenza di conversazioni e messaggi | UI-P01 |
| Agente | Python + LangGraph, servizio HTTP | Agente e strumenti | ciclo LLM ↔ strumenti con stop e max iterazioni; prompt di sistema con i controlli C-C01..C-C03; **stateless** (vedi [[adr-002-agente-http-stateless]]) | COM-01, COM-02, COM-05, COM-06 |
| Server MCP | Python | Agente e strumenti (+ Documenti e retrieval per `cerca_linee_guida`) | espone gli strumenti C-T01..C-T04 | COM-03, C-T* |
| DB vettoriale | **[DA DEFINIRE]** dai compagni | Documenti e retrieval | indicizzazione chunk delle linee guida con metadati direttiva/sezione/pagina | COM-04, C-D* |
| Catalogo OFF | **[DA DEFINIRE]** (proposta: SQLite) | Agente e strumenti | ≥50 prodotti, 3–4 categorie, generato una volta (vedi [[adr-003-catalogo-off-versionato]]) | C-O* |
| LLM | LM Studio sull'host | — | modello locale, endpoint OpenAI-compatibile | COM-01 |

## Servizi Docker Compose (proposta)

| Servizio | Immagine/build | Porte | Volumi | Note |
|---|---|---|---|---|
| `app` | build multi-stage: Node (build React) → Rust (build Axum) → runtime slim | `127.0.0.1:8080:8080` (solo dal PC stesso) | `app-data:/data` (SQLite) | serve `/api/*` e i file statici di React |
| `agente` | build Python (`./agente`) | interna, **8000** (l'app usa `AGENTE_URL=http://agente:8000`) | — | proposta di variabile `LM_STUDIO_URL=http://host.docker.internal:1234`; su Linux serve `extra_hosts: ["host.docker.internal:host-gateway"]` |
| `mcp-prodotti` | build Python (`./agente`) | interna, 8001 *(proposta)* | `./data/off` in sola lettura | trasporto MCP **[DA DEFINIRE]** (DA-12); proposta: Streamable HTTP |
| `mcp-linee-guida` | build Python (`./rag`) | interna, 8002 *(proposta)* | `./data/linee-guida` in sola lettura | trasporto MCP **[DA DEFINIRE]** (DA-12); proposta: Streamable HTTP |
| `vectordb` | **[DA DEFINIRE]** (DA-13; proposta: Qdrant) | interna | `vector-data:/...` | l'ingestion è un comando separato documentato nel README |

I blocchi YAML proposti per questi servizi sono nelle guide [[brief-ruolo-agente]] § 11 e [[brief-ruolo-rag]] § 8.

Chiamate verso LM Studio (solo dal servizio `agente`, vedi [[adr-004-scelta-modello-dal-client]]):
- `GET /api/v1/models` (API nativa) per l'elenco modelli con capacità e stato di caricamento;
- `POST /v1/chat/completions` (OpenAI-compatibile) in streaming, con `model` e, se supportato, `reasoning_effort`.

Vincoli trasversali:
- Nessun servizio DEVE chiamare Open Food Facts a runtime (C-O05).
- Il sistema DEVE avviarsi anche se LM Studio è spento: l'errore emerge solo all'invio di un messaggio (CONS-06c).
- Il backend app DEVE avere un timeout esplicito verso l'agente e trasformarlo in un messaggio di errore persistito nella conversazione (UI-P03).
