---
tags: [brief, ruolo, agente, mcp, open-food-facts]
stato: bozza
aggiornato: 2026-11-24
---

# Brief — Ruolo Agente e strumenti (`agente/`)

Documento di partenza per il ruolo Agente e strumenti e per gli assistenti AI che lavorano per esso. Raccoglie ciò che il resto del sistema si aspetta da questo componente. Le decisioni marcate `proposta` sono modificabili: proporre la modifica nel documento citato e avvisare il gruppo.

## Responsabilità (da ORG, [[requisiti-traccia-c]])
Grafo dell'agente (Python + LangGraph, servizio HTTP), istruzioni (prompt di sistema), server MCP, strumenti sul catalogo Open Food Facts, script di acquisizione del catalogo.

## Requisiti assegnati
| ID | Sintesi | Note |
|---|---|---|
| COM-01 | LLM locale via LM Studio, endpoint OpenAI-compatibile | dentro Docker: `http://host.docker.internal:1234/v1`; su Linux `extra_hosts: ["host.docker.internal:host-gateway"]` |
| COM-02 | ciclo LLM ↔ strumenti con **condizione di arresto** e **max iterazioni** esplicite nel codice | |
| COM-03 | strumenti esposti da ≥ 1 server MCP con nome, descrizione, parametri tipizzati, formato risultato, condizioni di errore | |
| COM-05 | fonti citate ⊆ risultati restituiti da `cerca_linee_guida` | l'agente invia le fonti nell'evento `sources` |
| COM-06 | dichiarare assenza di evidenze; gestire esplicitamente errori e risultati vuoti; calcoli deterministici nel codice | |
| C-F01..03 | confronto nutrizionale e Nutri-Score; allergeni dichiarati in conversazione; quesiti con citazione delle linee guida | gli allergeni arrivano tramite la cronologia (l'agente è stateless) |
| C-O01..06 | catalogo locale ≥ 50 prodotti, 3–4 categorie, User-Agent personalizzato, limiti 15/10 req/min, nessuna chiamata OFF a runtime, script consegnato | [[adr-003-catalogo-off-versionato]] |
| C-T02 | `cerca_prodotto` (nome o codice_a_barre; categoria facoltativa) → codice, nome, marca, Nutri-Score, valori per 100 g; errori: nessun prodotto, troppe corrispondenze | |
| C-T03 | `verifica_allergeni` **deterministico**: per allergene `presente` / `tracce` / `assente` / `non verificabile` + campo d'origine; **mai** `assente` senza dati | serve una tabella di normalizzazione nomi utente → tag OFF (DA-15) |
| C-T04 | `confronta_prodotti` *(facoltativo)*: tabella per 100 g calcolata dal codice | |
| C-C01..03 | niente indicazioni mediche; valori e allergeni solo dagli strumenti; raccomandare la verifica dell'etichetta | nel prompt di sistema |

## Interfaccia verso l'app (vincolante una volta concordata)
- Servizio HTTP **stateless** ([[adr-002-agente-http-stateless]]): niente memoria tra richieste, niente checkpointer persistente.
- Formato: **proposta v0.1** in [[contratto-app-agente]] — endpoint `/health`, `/models`, `/chat` (SSE). Punti chiave:
  - `/models` deriva da `GET /api/v1/models` di LM Studio: esclusi gli embedding; `supporta_strumenti` da `capabilities.trained_for_tool_use`; `ragionamento` da `capabilities.reasoning`; `caricato` da `loaded_instances` ([[adr-004-scelta-modello-dal-client]]);
  - `/chat` accetta `modello` e `livello_ragionamento` (→ `reasoning_effort` di LM Studio ≥ 0.4.8);
  - il **thinking va normalizzato** in `thinking_delta`, qualunque sia il campo d'origine (`delta.reasoning`, `reasoning_content`, tag `<think>`);
  - eventi `fase` a **ogni** iterazione; `tool_start`/`tool_end` accoppiati da `invocazione_id` (strumenti paralleli ammessi);
  - `text_delta` solo per la risposta finale; il testo intermedio del modello va in `thinking_delta`;
  - `error` solo per errori **fatali** del turno; uno strumento fallito è `tool_end` con `esito: "errore"`;
  - `metrics` con TTFT e token/s misurati verso LM Studio (proposta DA-16).
- L'app ha un **agente finto** che implementa la v0.1: utile anche a voi come riferimento del comportamento atteso (sarà in `app/backend/src/mock.rs`).

## Interfaccia verso il RAG
- Proposta ([[adr-007-monorepo]]): `cerca_linee_guida` è esposto da un **secondo server MCP** di proprietà del ruolo Documenti e retrieval (`rag/`). L'agente si collega a entrambi i server. Da confermare insieme (DA-12).
- Formato dei risultati: [[contratto-risultati-ricerca]].

## Decisioni aperte che vi riguardano
Da [[domande-aperte]]: DA-10 (schema definitivo del contratto), DA-11 (troncamento della cronologia), DA-12 (trasporto MCP e numero di servizi), DA-14 (modello da consigliare), DA-15 (normalizzazione allergeni), DA-16 (misura delle metriche).

## Da consegnare
- `agente/` con codice dell'agente, server MCP prodotti, `Dockerfile`, `AGENTS.md` del componente.
- Script di acquisizione del catalogo OFF e file del catalogo versionato in `data/` (CONS-02).
- Contributo ai casi di prova TC-02, TC-03, TC-05, TC-06, TC-07 ([[requisiti-traccia-c]] §9.1).
