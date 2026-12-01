---
tags: [adr, decisione, rag, database-vettoriale, chroma]
stato: accettata
aggiornato: 2026-12-01
---

# ADR-020 — Database vettoriale: Chroma in modalità server
**Accettata il 2026-12-01**: approvata dal ruolo Applicazione (Mattia).

Risponde alla prima metà di **DA-13** in [[domande-aperte]] (quale database vettoriale). La seconda metà (dove si calcolano gli embedding) è in [[adr-021-embedding-lm-studio-bge-m3]].

## Contesto
COM-04 richiede che i chunk delle linee guida, con i loro metadati, siano indicizzati in un **database vettoriale** interrogabile con **filtri sui metadati**; C-D04 richiede il filtro per direttiva; COM-08 richiede che il database sia un servizio avviato da `docker compose up`. [[brief-ruolo-rag]] § 2 proponeva Qdrant e citava Chroma in modalità server come alternativa.

## Decisione (proposta dal ruolo Documenti e retrieval)
- Il database vettoriale è **Chroma**, immagine `chromadb/chroma:1.5.9` (versione fissata), come servizio del compose con un **volume persistente** montato in `/data`.
- Il client Python DEVE avere la stessa versione del server (`chromadb==1.5.9`).
- Collezione `linee_guida_crea_2018` con distanza **coseno**; i metadati di ogni chunk (`direttiva`, `sezione`, `pagina`, …) sono quelli di [[contratto-risultati-ricerca]] e il filtro per direttiva usa il filtro `where` di Chroma.
- I metadati della collezione registrano il **modello di embedding** e un'**impronta delle sorgenti** (PDF e codice della pipeline): servono all'ingestion idempotente e a rifiutare query con un modello diverso (`indice_non_pronto`).
- L'avvio dei servizi che usano Chroma DEVE attendere che Chroma sia pronto: **healthcheck** con `condition: service_healthy`. L'immagine non contiene `curl`, `wget`, `python` né `nc`, ma contiene `bash`: l'healthcheck fa una richiesta HTTP a `/api/v2/heartbeat` con `bash` e `/dev/tcp`.

## Motivazione
- La pipeline completa (ingestion, ricerca, valutazione, 56 test) è già costruita e misurata su Chroma: passare a Qdrant richiederebbe di riscrivere indicizzazione e ricerca e di rifare le misure, a due settimane dalla consegna.
- Chroma offre ciò che serve alla traccia: filtri sui metadati, distanza coseno, persistenza su volume, metadati della collezione (usati per modello e impronta), id stringa liberi (nessuna conversione in UUID come in Qdrant).
- Verifiche fatte in Docker (2026-11-26) con un compose di prova del solo componente: costruzione dell'indice, persistenza dopo `down` e `up`, secondo avvio in pochi secondi, healthcheck che diventa `healthy` prima che parta l'ingestion e che fallisce su porta o endpoint sbagliati.

## Conseguenze
- Il blocco proposto per `docker-compose.yml` (file del ruolo Applicazione) contiene il servizio del database con healthcheck e volume; il server `mcp-linee-guida` dipende da esso con `condition: service_healthy` ([[adr-022-trasporto-mcp-linee-guida]]).
- La libreria `chromadb` rende pesante l'immagine del componente (circa 1.1 GB) e, sui PC Windows con Smart App Control, la sua parte gRPC può essere bloccata: i test del componente si eseguono in Docker (o in WSL), come annotato in [[stato-avanzamento]] per cargo. Mitigazione possibile, da verificare: il pacchetto leggero `chromadb-client` nell'immagine del server.
- [[brief-ruolo-rag]] § 6 parla di Qdrant (id UUID, `query_points`): con questa decisione quelle indicazioni non si applicano.
