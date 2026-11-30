# AGENTS.md — Componente `rag/` (Documenti e retrieval)

Valgono anche le istruzioni comuni dell'`AGENTS.md` della radice. Specifiche: `PF_ARTI_Assistente_agentico_con_recupero_doc.pdf`
(cartella sopra il repository). Consegna: 16 dicembre.

## Ruolo proprietario
**Documenti e retrieval**: ingestion delle Linee guida CREA 2018, pulizia, chunking, metadati, embedding,
ChromaDB, strumento `cerca_linee_guida` (server MCP `mcp-linee-guida`), valutazione del retrieval.
Gli altri ruoli: Agente e strumenti (`agente/`), Applicazione (`app/` + `docker-compose.yml`).

## Stack
- Python 3.12 (immagine `python:3.12-slim`), moduli eseguiti con `python -m rag.<modulo>`.
- PDF: `pymupdf`, in `data/linee-guida/linee_guida_2018.pdf` (provenienza in `data/linee-guida/FONTE.md`).
- Embedding: LM Studio, client `openai`, modello `text-embedding-bge-m3` senza prefissi, soglia 0.607.
  `LM_STUDIO_URL` è senza `/v1` (es. `http://host.docker.internal:1234`): il codice lo aggiunge.
- Vector DB: ChromaDB 1.5.9 (client e immagine docker con la stessa versione), metrica cosine.
  `CHROMA_HOST` vuoto = indice locale in `rag/data/chroma/`. La collezione registra il modello usato.
- Server MCP: `mcp==1.30.0` (FastMCP), Streamable HTTP su `0.0.0.0:8002/mcp`.
- Tutto configurabile da `.env` (vedi `rag/.env.example` e `rag/README.md`).

## Comandi (dalla radice del repository)
Test e ingestion si eseguono **nel container** (su Windows chromadb non si carica in locale).
Immagine di sviluppo `rag-dev` (build: `docker build -f rag/Dockerfile -t rag-dev .`; pytest è in `requirements.txt`)
con il repository montato in `/app`; da Git Bash anteporre `MSYS_NO_PATHCONV=1` e usare `$(pwd -W)`.
Da Git Bash usare `MSYS_NO_PATHCONV=1` nei `docker run`/`docker compose run` con `-v`.
```
# test (senza LM Studio)
docker run --rm -v "$(pwd -W):/app" -w /app rag-dev python -m pytest rag/tests -q -p no:cacheprovider

# ingestion: automatica con docker compose up (servizio ingest-linee-guida, ADR-030; idempotente, poi termina)
docker compose up --build vectordb ingest-linee-guida mcp-linee-guida
#   ricostruzione forzata (obbligatoria dopo un cambio di modello):
docker compose run --rm ingest-linee-guida python -m rag.ingest --reset
#   indice locale in rag/data/chroma/ (sviluppo, senza Chroma):
docker run --rm -v "$(pwd -W):/app" -w /app -e LM_STUDIO_URL=http://host.docker.internal:1234 rag-dev python -m rag.ingest

# prova del server MCP del compose con un vero client (4 chiamate a cerca_linee_guida)
docker compose run --rm -v ./rag:/app/rag mcp-linee-guida python -m rag.script.prova_mcp

# server MCP (porta 8002, /mcp); è anche il CMD dell'immagine
docker run --rm -p 8002:8002 -v "$(pwd -W):/app" -w /app -e LM_STUDIO_URL=http://host.docker.internal:1234 rag-dev python -m rag.server_mcp

# ricerca di prova e valutazione
docker run --rm -v "$(pwd -W):/app" -w /app -e LM_STUDIO_URL=http://host.docker.internal:1234 rag-dev python -m rag.search "quante volte mangiare dolci" --direttiva 6
docker run --rm -v "$(pwd -W):/app" -w /app -e LM_STUDIO_URL=http://host.docker.internal:1234 rag-dev python -m rag.tests.eval_compare --collezione-produzione
```

## Regole
- **Stesso modello e stessi prefissi per ingestion e query** (`EMBEDDING_MODEL`, `EMBEDDING_PREFISSO_DOC/QUERY`).
  Cambiando modello: ingestion con `--reset` e ricalibrazione della soglia con `eval_compare`.
- **Liste di valutazione congelate**: `rag/tests/eval_queries.json`, `eval_extra.json`, `eval_fuori_tema_extra.json`
  non si modificano; verifica con `sha256sum -c rag/tests/liste-congelate.sha256`.
- **Nessuna modifica fuori da `rag/` e `data/linee-guida/`**: per `app/`, `agente/`, `docker-compose.yml`,
  `docs/` e i file della radice le modifiche si propongono, non si fanno.
- Il catalogo prodotti (`retrieval/`) è nel branch `catalogo-off`, non in `feat/rag` (escluso con `.git/info/exclude`):
  non aggiungerlo a questo branch né cancellarlo.
- Non implementare come definitivi i contratti di altri in stato "bozza" o "proposta".
- Interfaccia da non cambiare senza accordo del gruppo: `cerca_linee_guida(query, direttiva=None, k=4)`,
  formato in `docs/agenti/contratti/contratto-risultati-ricerca.md` e `rag/README.md`.
- Nessun commit e nessun push senza richiesta esplicita. In caso di dubbi: chiedere, non supporre.
- Documenti del ruolo nel vault: contratto in `docs/agenti/contratti/contratto-risultati-ricerca.md`, brief in
  `docs/agenti/brief-ruolo-rag.md`, ADR-020..023 (Chroma, embedding e soglia, MCP, chunking e valutazione).
  In `bozze-docs/` restano rapporto e domande proposte: frontmatter YAML con `tags`, `stato`
  (bozza | proposta | accettata | superata) e `aggiornato` (data ISO); wikilink `[[nome-file]]`; nomi file in
  kebab-case; italiano; stile normativo DEVE/DOVREBBE/PUÒ.

## File
```
rag/
  config.py        variabili d'ambiente
  direttive.py     direttive 0-13 -> titolo e intervallo di pagine PDF
  ingest.py        PDF -> pulizia -> sezioni -> chunk -> embedding -> Chroma (idempotente, sostituzione sicura)
  vettori.py       client LM Studio (embedding) e Chroma, controllo del modello dell'indice
  search.py        cerca_linee_guida
  server_mcp.py    server MCP mcp-linee-guida
  script/          prova_mcp.py: client MCP di prova contro il servizio del compose
  tests/           pytest senza LM Studio; eval_compare.py + liste di valutazione congelate
  bozze-docs/      rapporto di valutazione, domande aperte proposte
```

## Stile
- Codice e commenti in italiano, snake_case, type hints, funzioni piccole e testabili.
- Nessun segreto nel codice (tutto da `.env`).
- Prima di dire "funziona", eseguire i test e una ricerca di prova.
