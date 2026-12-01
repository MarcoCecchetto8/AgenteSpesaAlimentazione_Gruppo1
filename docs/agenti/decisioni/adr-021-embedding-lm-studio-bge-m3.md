---
tags: [adr, decisione, rag, embedding, lm-studio, soglia]
stato: accettata
aggiornato: 2026-12-01
---

# ADR-021 — Embedding da LM Studio con `text-embedding-bge-m3` e soglia di pertinenza 0.607
**Accettata il 2026-12-01**: approvata dal ruolo Applicazione (Mattia).

Risponde alla seconda metà di **DA-13** in [[domande-aperte]] (dove si calcolano gli embedding). **Modifica [[adr-004-scelta-modello-dal-client]]**: oltre al servizio agente, anche il server `mcp-linee-guida` chiama LM Studio, **solo** per gli embedding.

## Contesto
- Gli embedding servono all'ingestion (un vettore per chunk) e a ogni ricerca (un vettore per domanda); DEVE essere usato lo stesso modello in entrambi i casi (COM-04).
- [[brief-ruolo-rag]] § 2 lascia due strade: embedding da **LM Studio** (immagine leggera, ma LM Studio deve essere acceso con il modello caricato) o **modello nel container** (pesi da includere nell'immagine).
- [[adr-004-scelta-modello-dal-client]] (accettata) stabilisce che il servizio agente è l'unico componente che parla con LM Studio: la strada LM Studio richiede questo ADR, approvato dal gruppo.

## Decisione (proposta dal ruolo Documenti e retrieval)
1. Gli embedding si calcolano in **LM Studio** (`POST {LM_STUDIO_URL}/v1/embeddings`), modello **`text-embedding-bge-m3`** (multilingue), **senza prefissi**.
2. Il server `mcp-linee-guida` è il secondo componente autorizzato a chiamare LM Studio, **solo** per `/v1/embeddings`; tutto il resto di [[adr-004-scelta-modello-dal-client]] resta valido.
3. La soglia di pertinenza (`SOGLIA_PERTINENZA`) vale **0.607**, sulla scala del `punteggio` di [[contratto-risultati-ricerca]] (similarità coseno).
4. Timeout: **15 s** per l'embedding di una domanda, **senza tentativi ripetuti** (se LM Studio non risponde, la ricerca restituisce `embedding_non_disponibile` in circa 15 s); **120 s** per un lotto di chunk durante l'ingestion, con 3 tentativi per lotto.
5. L'indice registra il modello usato: una ricerca con un modello configurato diverso dà `indice_non_pronto` (vettori non confrontabili) e l'ingestion senza ricostruzione esplicita si ferma con un errore.

## Confronto dei modelli (valutazione del 2026-11-24, lista `eval_queries` congelata, indice iniziale di 1094 chunk)
| Metrica | `text-embedding-nomic-embed-text-v1.5` | **`text-embedding-bge-m3`** |
|---|---|---|
| Top-1 corretto (15 domande) | 13/15 | **14/15** |
| Top-3 corretto | 14/15 | **15/15** |
| Top-1 nella direttiva giusta | 14/15 | **15/15** |
| Punteggio minimo delle pertinenti | 0.72 | 0.62 |
| Punteggio massimo delle fuori tema | 0.73 | 0.56 |
| **Margine** (min pertinenti − max fuori tema) | **−0.008** (le due zone si sovrappongono) | **+0.066** |
| Costruzione dell'indice | 186 s | 276 s |

nomic è addestrato soprattutto su testi inglesi e richiede i prefissi `search_document: ` / `search_query: `; con bge-m3 una soglia separa le domande pertinenti da quelle fuori tema di quella lista, con nomic no.

## Scelta della soglia (tre liste congelate, indice finale di 1182 chunk)
Calibrata su 23 domande pertinenti e 17 fuori tema ([[adr-023-chunking-e-valutazione-rag]]), con i punteggi esatti del primo risultato:

| Soglia | Pertinenti scartate | Fuori tema accettate |
|---|---|---|
| 0.59 | 0/23 | 3/17 (G04 0.603, G05 0.611, G06 0.661) |
| **0.607 (adottata)** | **0/23** | **2/17 (G05, G06)** |
| 0.618 (minimo di errori, massimo margine) | 1/23 (X06, il cui primo risultato era comunque errato) | 1/17 (G06) |

0.607 non scarta domande pertinenti. Le differenze con 0.59 e 0.618 riguardano 1–2 domande e sono entro il rumore, perché la soglia è calibrata sulle stesse domande con cui è misurata. **Nessuna soglia separa del tutto le due classi**: G06 («Quanti passi al giorno bisogna fare per stare in forma?», 0.661) supera 20 pertinenti su 23.

## Motivazione
- Qualità: bge-m3 è migliore di nomic su tutte le misure e separa le fuori tema della lista originale.
- Peso dell'immagine: il modello resta in LM Studio, che il progetto usa già (COM-01); nessun peso da includere nell'immagine.
- CONS-06c: senza LM Studio il sistema parte comunque; la ricerca risponde `embedding_non_disponibile` entro circa 15 s e l'ingestion con l'indice già costruito non ha bisogno di LM Studio (verificato in Docker il 2026-11-26).

## Conseguenze
- **Prerequisito del README della radice**: LM Studio con `text-embedding-bge-m3` caricato e server attivo, oltre al modello di chat. Se i container non raggiungono `host.docker.internal:1234`, attivare "Serve on Local Network" nelle Server Settings di LM Studio.
- Rischio da verificare nel sistema integrato: con il caricamento automatico, LM Studio potrebbe scaricare il modello di chat per caricare quello di embedding (o viceversa). Consiglio per il README: caricare entrambi a mano.
- L'elenco dei modelli dell'app esclude già i modelli di embedding (`capabilities` assente, [[adr-004-scelta-modello-dal-client]]): bge-m3 non compare nel selettore.
- Cambiando modello di embedding DEVONO essere rifatte l'ingestion e la calibrazione della soglia.
- [[adr-004-scelta-modello-dal-client]] riceve una riga di rimando a questo ADR.
