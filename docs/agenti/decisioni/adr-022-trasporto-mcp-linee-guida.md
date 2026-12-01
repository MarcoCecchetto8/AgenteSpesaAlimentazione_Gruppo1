---
tags: [adr, decisione, rag, mcp, trasporto, compose]
stato: accettata
aggiornato: 2026-12-01
---

# ADR-022 — Server `mcp-linee-guida`: trasporto Streamable HTTP, porta 8002, percorso `/mcp`
**Accettata il 2026-12-01**: approvata dal ruolo Applicazione (Mattia); il ruolo Agente (Marco) ha confermato il 2026-11-30 URL, nome dello strumento, forma dei risultati e codici d'errore in [[contratto-risultati-ricerca]].

Risponde a **DA-12** in [[domande-aperte]] per la parte del ruolo Documenti e retrieval, coerente con la proposta di due server MCP di [[adr-007-monorepo]]. La parte del ruolo Agente (server `mcp-prodotti`, porta 8001) resta del ruolo Agente.

> **Aggiornamento 2026-11-30:** la parte sull'ingestion («comando a parte») è modificata da [[adr-030-ingestion-automatica-compose]]: nel `docker-compose.yml` del gruppo l'indicizzazione parte da sola a ogni `docker compose up` (servizio `ingest-linee-guida`); il comando manuale resta valido.

## Contesto
- COM-03: gli strumenti della traccia DEVONO essere esposti da almeno un server MCP, con nome, descrizione, parametri tipizzati, formato del risultato e condizioni di errore.
- [[adr-007-monorepo]] propone due server: `mcp-prodotti` in `agente/` e `mcp-linee-guida` in `rag/`.
- [[adr-002-agente-http-stateless]] e [[brief-ruolo-agente]] § 8.2: l'agente apre **una sessione MCP per richiesta** verso `MCP_LINEE_GUIDA_URL` e non dipende dall'ordine di avvio dei server.

## Decisione (proposta dal ruolo Documenti e retrieval, concordata con il ruolo Agente)
- `cerca_linee_guida` è esposto dal server **`mcp-linee-guida`**, in `rag/`, come servizio separato del compose.
- Trasporto **Streamable HTTP**, porta **8002**, percorso **`/mcp`**: l'agente usa `MCP_LINEE_GUIDA_URL=http://mcp-linee-guida:8002/mcp`.
- Implementazione con l'SDK ufficiale `mcp` (`FastMCP`), versione fissata. `host="0.0.0.0"` e `port=8002` DEVONO essere passati **nel costruttore**: con l'host predefinito `127.0.0.1` il server non è raggiungibile dagli altri container, e le versioni recenti dell'SDK possono rifiutare l'intestazione `Host: mcp-linee-guida:8002`. Da verificare sulla versione installata.
- Nessuna porta pubblicata sull'host (salvo debug): il server è raggiungibile solo sulla rete interna del compose.
- Forma dei risultati, codici d'errore (`isError: true` con JSON `{"codice","messaggio"}`), parametri e descrizione dello strumento: come in [[contratto-risultati-ricerca]].
- Avvio: il servizio dipende dal database vettoriale con `condition: service_healthy` ([[adr-020-database-vettoriale-chroma]]); **non** dipende da LM Studio. Si avvia anche con LM Studio spento e risponde `embedding_non_disponibile` (CONS-06c). Ogni chiamata apre il collegamento al database: se il database non risponde, l'errore è `database_non_raggiungibile` e il server non si chiude.
- L'ingestion usa la stessa immagine del server, con un comando a parte (es. `docker compose run --rm mcp-linee-guida python -m rag.ingest`); è idempotente: ricostruisce l'indice solo se manca, è incompleto o se PDF o codice della pipeline sono cambiati.

## Motivazione
- È la proposta delle guide ([[brief-ruolo-rag]] § 2, [[brief-ruolo-agente]] § 11): confini di proprietà netti, ciascun server testabile da solo.
- Streamable HTTP permette all'agente di collegarsi per richiesta senza avviare processi (stdio), e di continuare a funzionare se il server non è ancora pronto (gli strumenti non disponibili non vengono offerti al modello, [[brief-ruolo-agente]] § 8.2).

## Conseguenze
- Il blocco proposto per `docker-compose.yml` contiene i servizi `vectordb` e `mcp-linee-guida` con il volume dell'indice; il ruolo Applicazione lo integra nel compose.
- Il ruolo Agente ha confermato URL, nome dello strumento, forma dei risultati e codici d'errore (2026-11-30) prima che [[contratto-risultati-ricerca]] diventasse `accettata`.
- Prima che esista `agente/`, il server si verifica con un client MCP di prova del ruolo Documenti e retrieval (chiamate con e senza filtro, direttiva inesistente, domanda fuori tema, LM Studio spento).
