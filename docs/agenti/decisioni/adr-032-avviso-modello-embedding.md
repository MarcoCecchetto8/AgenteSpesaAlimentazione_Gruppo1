---
tags: [adr, decisione, applicazione, frontend, backend, rag, lm-studio]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-032 — Avviso nell'interfaccia quando manca il modello di embedding del RAG

Eccezione dichiarata alla regola «l'app parla solo con l'agente» ([[architettura]], [[guida-squadra]] § regole). Collegato a [[adr-021-embedding-lm-studio-bge-m3]] e [[adr-030-ingestion-automatica-compose]].

## Contesto
La ricerca nelle linee guida (`cerca_linee_guida`) e l'indicizzazione automatica usano il modello di embedding `text-embedding-bge-m3` in LM Studio ([[adr-021-embedding-lm-studio-bge-m3]]). Se manca, `ingest-linee-guida` termina con `Exited (1)` e lo strumento risponde con un errore, ma l'utente lo scopre solo leggendo i log di Docker o una risposta senza fonti. Successo il 2026-12-10 sulla macchina dell'utente (in LM Studio c'era solo `nomic-embed`).

## Decisione (dell'utente, 2026-12-10)
1. **Il backend dell'app** chiede a LM Studio `GET {LM_STUDIO_URL}/api/v1/models` (lo stesso elenco che usa l'agente), con un timeout di 2 s, e cerca il modello `EMBEDDING_MODEL` per `key`. Esito:
   - `ok`: presente con almeno un elemento in `loaded_instances`;
   - `non_caricato`: presente, nessuna istanza caricata;
   - `mancante`: LM Studio risponde ma il modello non c'è;
   - `sconosciuto`: LM Studio non risponde o il formato non è quello atteso.
   L'app **non** usa LM Studio per altro: la chat passa sempre dall'agente.
2. `GET /api/salute` aggiunge `embedding` (uno dei quattro valori) e `modello_embedding` (il nome atteso). I due controlli di rete (agente e LM Studio) partono insieme (`tokio::join!`).
3. **Interfaccia**: fascia gialla in alto nell'area della chat, visibile in tutte le conversazioni, con `role="status"`, solo per `mancante` e `non_caricato`; dice cosa fare (scaricare/caricare il modello, poi rilanciare `avvia.bat` per indicizzare) e che le domande sui prodotti funzionano lo stesso. Non si chiude a mano: il frontend ricontrolla `/api/salute` ogni 30 s e la fascia sparisce da sola. Con `sconosciuto` non compare (LM Studio spento è già segnalato dagli errori dell'agente).
4. **Configurazione**: `LM_STUDIO_URL` ed `EMBEDDING_MODEL`, stessi nomi e default del RAG (`http://host.docker.internal:1234`, `text-embedding-bge-m3`), passati al servizio `app` nel `docker-compose.yml` insieme a `extra_hosts: host.docker.internal:host-gateway` (necessario su Linux).

## Alternative scartate
- **L'agente espone il dato** (in `/health` o `/models`): architettura più pulita, ma richiede di cambiare `agente/` e [[contratto-app-agente]] con l'approvazione del gruppo; non fattibile entro la consegna.
- **L'app interroga Chroma** per sapere se l'indice esiste: copre ogni causa ma non dice quale, quindi l'avviso non saprebbe cosa chiedere all'utente; e aggiunge comunque un collegamento app → RAG.

## Conseguenze
- Un secondo collegamento in uscita dell'app (verso LM Studio, sola lettura). Se il modello è presente ma l'indice non è ancora costruito (indicizzazione in corso o fallita prima), la fascia non compare: quel caso resta visibile solo nei log (`docker compose logs ingest-linee-guida`).
- Test: backend `lmstudio.rs` (unitari) e `salute_avvisa_se_manca_il_modello_di_embedding`, `salute_embedding_ok_se_caricato` (`tests/api_conversazioni.rs`); frontend `AvvisoEmbedding.test.tsx`.
