---
tags: [brief, ruolo, rag, retrieval, mcp, guida]
stato: proposta
aggiornato: 2026-11-28
---

# Brief e guida passo per passo — Ruolo Documenti e retrieval (`rag/`)

Documento per il ruolo Documenti e retrieval **e per l'assistente AI che scrive il codice per lui**. Dice cosa costruire, in che ordine, con quali interfacce esatte e come verificare che funzioni con il resto del sistema. Ogni sezione numerata è un passo, da fare in ordine. Le scelte marcate **[proposta]** sono consigli del ruolo Applicazione: il ruolo RAG le può cambiare, ma DEVE scriverlo (ADR o contratto) e avvisare il gruppo.

> **Per l'assistente AI:** leggi prima `AGENTS.md` (root), [[stato-avanzamento]], [[requisiti-traccia-c]], [[contratto-risultati-ricerca]], [[brief-ruolo-agente]] (§ 8.2, § 10 e § 11: come l'agente chiama il tuo strumento e com'è fatto il compose) e [[domande-aperte]]. Lavori **solo** in `rag/` e `data/linee-guida/` (e nei documenti condivisi quando serve). Non modificare `app/` né `agente/`. La cartella `agent/` o il file `agent.zip`, se li trovi nella root, sono copie vecchie e non versionate: ignorali. Il contratto è in stato `bozza` e diverse decisioni sono in [[domande-aperte]]: **non costruire su una proposta come se fosse decisa**. Al § 2 chiedi al tuo utente, per ogni decisione, se il gruppo l'ha confermata o se vuole procedere sulla proposta sapendo che potrà cambiare.

## 0. Cosa c'è già e cosa manca
- L'**app** è completa e mostra le fonti sotto ogni risposta (UI-05) quando l'agente le invia nell'evento `sources`: la riga è «Fonte: {documento} · direttiva N · sezione … · pagina N», più un collegamento «link» quando `url` non è `null` (mai inviare `""`).
- L'**agente** (ruolo Agente e strumenti) chiamerà `cerca_linee_guida` tramite MCP e inoltrerà all'app solo i risultati che hai restituito (COM-05). Finché il tuo server non è pronto usa un server finto con risultati fissi nella forma del contratto.
- Mancano: corpus, pipeline di ingestion, database vettoriale, server MCP con `cerca_linee_guida`. **Sono il tuo lavoro.**

## 1. Requisiti assegnati
| ID | Sintesi | Sezione |
|---|---|---|
| C-D01 | corpus: *Linee guida per una sana alimentazione*, revisione 2018, CREA | § 4 |
| C-D02 | *(facoltativo)* capitoli del Dossier scientifico, elencati nel README | § 4 |
| C-D03 | metadati per chunk: **direttiva**, **sezione**, **pagina** | § 5 |
| C-D04 | filtro per **direttiva** | § 6, § 7 |
| COM-04 | ricerca come **strumento** dell'agente; chunk con metadati in un **database vettoriale** con **filtri sui metadati** | § 6, § 7 |
| COM-05 | le fonti citate devono essere nei risultati: `chunk_id` stabile | § 5, § 7 |
| C-T01 | `cerca_linee_guida(query, direttiva?, k)` → testo, direttiva, sezione, pagina, punteggio; errore «nessun risultato pertinente» | § 7 |
| COM-08, CONS-02, CONS-03 | DB vettoriale avviato da `docker compose up`; script di ingestion consegnato e comando nel README | § 6, § 8 |
| TC-01, TC-04 | casi di prova: quesito sui documenti; quesito senza evidenze | § 10 |

## 2. Prima del codice: decisioni da chiudere (con il gruppo)
Ogni decisione diventa un ADR in `docs/agenti/decisioni/` o un aggiornamento di [[contratto-risultati-ricerca]], e va tolta da [[domande-aperte]]. **Numerazione degli ADR** per evitare che due branch creino lo stesso numero: ruolo Agente `adr-011`…`adr-019`, ruolo RAG `adr-020`…`adr-029`, ruolo Applicazione `adr-030` in poi.
1. **DA-13 — database vettoriale**. **[proposta]** **Qdrant** come servizio del compose (immagine ufficiale con versione fissata, volume persistente, filtri sui metadati). Alternativa: Chroma in modalità server. Il database deve essere un servizio visibile nel compose (COM-08 lo elenca).
2. **DA-13 — embedding**. Criteri: modello **multilingue** adatto all'italiano, con un limite di token noto (molti modelli si fermano a 512 token: il resto del chunk viene tagliato senza avviso). Esempi da valutare (verificarne nome esatto, lingua, limite e licenza): famiglia *multilingual-e5*, *bge-m3*. Due strade, da scrivere nell'ADR con i compromessi:
   - **LM Studio** (`POST {LM_STUDIO_URL}/v1/embeddings`): immagine leggera, ma ingestion **e ricerca** richiedono LM Studio acceso con quel modello caricato; il README deve elencarlo tra i prerequisiti; con il caricamento automatico di LM Studio il modello di embedding potrebbe far scaricare quello di chat (consiglio: caricare entrambi a mano e scriverlo nel README). **Attenzione:** [[adr-004-scelta-modello-dal-client]] (accettata) dice che solo l'agente parla con LM Studio: questa strada richiede un ADR che lo modifichi, approvato dal gruppo.
   - **modello nel container** (es. con ONNX/fastembed, più leggero di torch + sentence-transformers che supera spesso 1 GB): funziona senza LM Studio. I pesi del modello DEVONO essere inclusi nell'immagine al momento della build: scaricarli al primo avvio richiede internet e fallisce sulla macchina pulita (CONS-06a).
   - In entrambi i casi **lo stesso modello** DEVE essere usato per ingestion e query, con gli eventuali **prefissi** richiesti dal modello (es. `query: ` / `passage: ` per e5): sbagliarli peggiora molto i risultati.
3. **DA-12 — trasporto MCP**. **[proposta]** server `mcp-linee-guida` con trasporto **Streamable HTTP**, servizio del compose sulla porta **8002**, percorso `/mcp` (l'agente userà `http://mcp-linee-guida:8002/mcp`). Da concordare con il ruolo Agente.
4. **DA-10 — contratto dei risultati**: confermare o cambiare le parti **[proposta]** di [[contratto-risultati-ricerca]] (punteggio, soglia, forma degli errori, `chunk_id`, numerazione delle pagine), compilare la tabella delle direttive, poi stato → `accettata`.
5. **Corpus versionato o scaricato** (§ 4) e **primo avvio** su macchina pulita (§ 6): scegliere e scrivere nel README.

## 3. Struttura e ambiente [proposta]
```
rag/
├── AGENTS.md                 regole del componente (modello: app/AGENTS.md)
├── pyproject.toml            dipendenze con versioni fissate (o requirements.txt)
├── Dockerfile                immagine unica per ingestion e server MCP
├── rag/
│   ├── estrai.py             testo per pagina + pulizia
│   ├── struttura.py          riconoscimento di direttive e sezioni
│   ├── chunk.py              suddivisione in chunk con metadati e chunk_id
│   ├── embedding.py          calcolo degli embedding
│   ├── indice.py             scrittura e ricerca nel database vettoriale
│   ├── ingestione.py         comando: PDF → chunk → embedding → indice (idempotente)
│   └── server_mcp.py         server MCP con cerca_linee_guida
├── script/
│   └── scarica_pdf.py        da eseguire sul proprio PC: scarica il PDF e ne verifica lo SHA-256
└── tests/                    pytest
data/linee-guida/
├── FONTE.md                  URL ufficiale, data di download, SHA-256, licenza
└── linee-guida-crea-2018.pdf (consigliato: versionato)
```
- Python **3.12**. Librerie consigliate: `pymupdf` (testo per pagina; licenza AGPL, da citare nel README), `qdrant-client` (stessa versione minore del server; usare `query_points`, perché `search` è deprecato), `httpx`, la libreria del modello di embedding scelto, `mcp` (SDK ufficiale, `FastMCP`), `pydantic`, `pytest`. Fissare le versioni e verificare le API citate qui sulla versione installata.
- Branch di lavoro: `feat/rag`, unito a `main` con pull request.
- `rag/AGENTS.md` DEVE contenere: ruolo proprietario, stack, comandi (test, ingestion, avvio del server), regole (es. «stesso modello e stessi prefissi per ingestion e query»).

## 4. Corpus (C-D01, C-D02)
- Scaricare il PDF ufficiale delle *Linee guida per una sana alimentazione* (revisione 2018) dal sito CREA (copia anche su EpiCentro ISS). Annotare in `data/linee-guida/FONTE.md`: URL esatto, data, SHA-256, note d'uso.
- **[proposta]** Versionare il PDF nel repository: l'ingestion non dipende dalla rete (CONS-06a). Lo script `rag/script/scarica_pdf.py` serve a riprodurre il download e verificare lo SHA-256 e si esegue sul proprio PC, non nel container (che monta `data/linee-guida` in sola lettura).
- Dossier scientifico (facoltativo): se usato, elencare i capitoli nel README e valorizzare il campo `documento`.

## 5. Estrazione, struttura, chunk (C-D03)
- **Estrazione** pagina per pagina con `pymupdf`: `page.get_text(sort=True)` (il PDF ha colonne e riquadri); `page.number` parte da 0, quindi `pagina = page.number + 1`. **[proposta]** `pagina` = numero di pagina **del file PDF** (non quello stampato): così `url` può puntare alla pagina con `#page=N`. Scriverlo nel README e nel contratto.
- **Pulizia**: intestazioni e piè di pagina ripetuti, numeri di pagina, sillabazione a fine riga, spazi multipli.
- **Struttura**: ricavare l'elenco delle **direttive** (numero + titolo) e delle **sezioni** dai segnalibri del PDF (`doc.get_toc()`) se presenti, altrimenti dall'indice stampato; ogni pagina eredita direttiva e sezione correnti. Pubblicare la tabella direttiva → titolo in [[contratto-risultati-ricerca]].
- **Chunk** [proposta]: dentro una stessa sezione, **150–350 parole** circa (adattare al limite di token del modello di embedding: il chunk intero deve starci), sovrapposizione del 10–15%; un chunk non attraversa due direttive. Chunk piccoli servono anche all'agente: `k` risultati finiscono nel contesto di un modello locale piccolo.
- Metadati per chunk: `chunk_id`, `documento`, `direttiva` (stringa nuda, es. `"6"`), `direttiva_titolo`, `sezione`, `pagina` (pagina di inizio, intera), `url` (assoluto `https://…`, oppure `null`).
- **`chunk_id` stabile**: deterministico rispetto a documento e posizione (es. `crea2018-d06-p112-02` = direttiva 06, pagina 112, secondo chunk della pagina). Due ingestion dello stesso PDF DEVONO produrre gli stessi id.
- Test pytest: nessun chunk vuoto, ogni chunk ha tutti i metadati, `pagina` intera ≥ 1, `chunk_id` unici e stabili tra due esecuzioni, nessun chunk oltre il limite di token.

## 6. Embedding, indicizzazione e primo avvio (COM-04)
- Collezione (es. `linee_guida_crea_2018`) con vettori della dimensione del modello e i metadati come payload; indice sul campo `direttiva` per il filtro.
- **Id dei punti**: Qdrant accetta solo interi senza segno o UUID. Usare `uuid5(NAMESPACE, chunk_id)` come id e tenere `chunk_id` nel payload.
- **Ingestion idempotente**: rieseguirla non duplica i chunk (upsert sugli id derivati da `chunk_id`, oppure ricreazione della collezione).
- Nome del modello di embedding: salvarlo insieme all'indice (nel nome della collezione o in un punto di servizio, se la versione di Qdrant non ha metadati di collezione) e controllarlo all'avvio del server: modello diverso → errore `indice_non_pronto` con un messaggio chiaro.
- Comando di ingestion, **[proposta]**: `docker compose run --rm mcp-linee-guida python -m rag.ingestione`, scritto nel README.
- **Primo avvio su macchina pulita** (CONS-06a), **[proposta]**: `docker compose up` avvia database e server con l'indice vuoto; il README dice di eseguire una volta il comando di ingestion. Finché l'indice è vuoto lo strumento risponde `indice_non_pronto`. Se gli embedding sono nel container, il server PUÒ eseguire l'ingestion da solo al primo avvio.
- **CONS-06c**: il sistema DEVE avviarsi anche con LM Studio spento. Se gli embedding vengono da LM Studio, ingestion e ricerca falliscono con `embedding_non_disponibile`, ma i container NON vanno in crash.
- **Ordine di avvio**: `depends_on` non aspetta che Qdrant sia pronto. Il server MCP si collega al database alla prima richiesta e riprova, senza chiudersi se il database non c'è ancora.

## 7. Server MCP `mcp-linee-guida` con `cerca_linee_guida` (C-T01, C-D04)
- Parametri, risultato, esito vuoto ed errori come in [[contratto-risultati-ricerca]], nella versione confermata al § 2.
- **Descrizione dello strumento** (la legge il modello): dire **quando** usarlo (domande su alimentazione sana, frequenze di consumo, porzioni, gruppi di alimenti) ed **elencare i valori ammessi di `direttiva`** con il loro titolo, altrimenti il modello invierà «zuccheri» o «Direttiva 6». Parametri in quest'ordine: `query`, `direttiva`, `k` (l'interfaccia mostra nell'etichetta del passaggio il primo valore di testo, quindi la domanda). Un numero inviato per `direttiva` va convertito in stringa, non rifiutato: con `FastMCP` la validazione (pydantic v2) avviene prima della funzione e rifiuta un intero per un campo `str`, quindi annotare il parametro come `str | int` (o equivalente) e convertire nel codice.
- Filtro `direttiva`: valore non in elenco → errore `direttiva_inesistente` con l'elenco dei valori ammessi (non un risultato vuoto silenzioso).
- Punteggio e soglia: come nel contratto; `SOGLIA_PERTINENZA` da variabile d'ambiente, calibrata al § 10 e scritta nel README. Sotto soglia → `esito: "vuoto"` con `motivo` (è TC-04).
- **Errori**: restituire esplicitamente un `CallToolResult(isError=True, ...)` con testo JSON `{"codice", "messaggio"}`; un'eccezione sollevata viene avvolta dall'SDK in un testo non JSON. Gli errori di validazione dei parametri fatti dall'SDK prima della funzione arrivano comunque come testo libero (l'agente li gestisce: [[brief-ruolo-agente]] § 8.2).
- **Server in Docker**: creare `FastMCP` con `host="0.0.0.0"` e `port=8002` **nel costruttore** (con l'host predefinito `127.0.0.1` il server non è raggiungibile dagli altri container e le versioni recenti dell'SDK rifiutano l'intestazione `Host: mcp-linee-guida:8002`); percorso `/mcp`. Verificare sulla versione installata.

## 8. Docker e compose
- `rag/Dockerfile`: `python:3.12-slim`, dipendenze (ed eventuali pesi del modello di embedding, scaricati durante la build), `CMD` che avvia il server MCP.
- Blocco da proporre nella pull request per `docker-compose.yml` (il file è del ruolo Applicazione: ogni ruolo propone il proprio servizio). Le variabili usano la sintassi `${NOME:-default}`: Docker Compose legge da solo il file `.env` della root per sostituirle.
```yaml
  vectordb:
    image: qdrant/qdrant:<versione fissata>
    volumes:
      - vector-data:/qdrant/storage
    restart: unless-stopped
  mcp-linee-guida:
    build: ./rag
    environment:
      QDRANT_URL: http://vectordb:6333
      SOGLIA_PERTINENZA: ${SOGLIA_PERTINENZA:-<valore calibrato>}
      # solo se gli embedding vengono da LM Studio (richiede un ADR che modifica ADR-004):
      LM_STUDIO_URL: ${LM_STUDIO_URL:-http://host.docker.internal:1234}
    volumes:
      - ./data/linee-guida:/data/linee-guida:ro
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      - vectordb
    restart: unless-stopped
# e in fondo al file, dentro `volumes:` (accanto ad app-data):
#   vector-data:
```
- Nessuna porta pubblicata sull'host salvo necessità di debug.
- Aggiungere le variabili nuove in `.env.example`, in una sezione «Variabili del compose (RAG)», con default e commento.

## 9. Integrazione con l'agente
- Concordare con il ruolo Agente: URL del server (`http://mcp-linee-guida:8002/mcp`), nome esatto dello strumento, forma dei risultati, codici d'errore.
- Prova del server da solo: un piccolo script client MCP (o MCP Inspector) che chiama `cerca_linee_guida` con e senza filtro, con una direttiva inesistente e con una domanda fuori tema.
- Prova nel sistema: con l'agente e l'app avviati, la domanda «Con quale frequenza è opportuno consumare dolci?» deve mostrare nella lista dei passaggi una riga `cerca_linee_guida · «…»` con argomenti ed esito, e sotto la risposta la riga «Fonte: … · direttiva N · sezione … · pagina N».

## 10. Valutazione e casi di prova
- Insieme di 10–15 domande con la direttiva attesa (es. dolci → direttiva sugli zuccheri; sale; frutta e verdura; acqua; porzioni). Misurare quante volte la direttiva giusta è nei primi `k` risultati; usarlo per scegliere dimensione dei chunk e soglia.
- Domande **senza** risposta nel documento: sceglierle verificando con una ricerca testuale nel PDF che l'argomento non sia trattato (attenzione: le linee guida parlano anche di diete e integratori, di sicurezza degli alimenti, di peso e attività fisica). Devono dare `esito: "vuoto"`.
- Casi di prova da registrare in `valutazione/` con l'app e un modello vero: **TC-01** (risposta corretta con fonte presente nei risultati) e **TC-04** (dichiarazione di assenza dell'informazione).

## 11. Checklist di consegna
- [ ] Corpus e `FONTE.md` in `data/linee-guida/`; script di download e verifica.
- [ ] Ingestion idempotente con un solo comando, scritto nel README (CONS-02, CONS-03), con i prerequisiti (eventuale modello di embedding in LM Studio).
- [ ] Chunk con `direttiva`, `sezione`, `pagina`, `chunk_id` stabile; filtro per direttiva funzionante.
- [ ] `cerca_linee_guida` conforme a [[contratto-risultati-ricerca]] (contratto `accettata`, tabella delle direttive compilata).
- [ ] Database vettoriale nel compose con volume persistente; il sistema parte anche con LM Studio spento.
- [ ] Test pytest verdi; valutazione del retrieval; TC-01 e TC-04 registrati.
- [ ] ADR (DA-12, DA-13 ed eventuale modifica di ADR-004) scritti e [[domande-aperte]] ripulite.
