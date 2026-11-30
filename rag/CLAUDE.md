# CLAUDE.md — Ruolo Documenti e retrieval (`rag/`, Traccia C)

## Contesto del progetto
Progetto di gruppo (3 persone): assistente agentico per la spesa e l'alimentazione (Traccia C).
Specifiche: `PF_ARTI_Assistente_agentico_con_recupero_doc.pdf` (cartella sopra il repository). Consegna: 16 dicembre.

- Agente e strumenti: grafo dell'agente, prompt, server MCP (FastMCP), strumenti sui prodotti.
- **Documenti e retrieval (io)**: ingestion Linee guida CREA 2018, chunking, metadati, embedding,
  ChromaDB, funzione `cerca_linee_guida`, valutazione del retrieval. Codice in `rag/`.
- Applicazione: interfaccia web, database conversazioni, `docker-compose.yml`.

## Regole di lavoro
- Lavoro SOLO in `rag/`. Non modificare `app/`, `agente/`, il CLAUDE.md della radice né il `docker-compose.yml`:
  le modifiche per gli altri ruoli si propongono, non si fanno.
- `retrieval/` contiene solo il catalogo prodotti, in attesa di decisione del gruppo: non spostarlo né cancellarlo.
- Non implementare come definitivi i contratti di altri in stato "bozza" o "proposta".
- `tests/eval_queries.json` è CONGELATO: non modificarlo.
- Nessun commit e nessun push senza richiesta esplicita.
- In caso di dubbi o incoerenze con i requisiti: chiedere, non supporre.
- Documenti in `bozze-docs/` (da spostare in `docs/agenti/`): frontmatter YAML con `tags`, `stato`
  (bozza | proposta | accettata | superata) e `aggiornato` (data ISO); wikilink `[[nome-file]]`; nomi file
  in kebab-case; italiano; stile normativo DEVE/DOVREBBE/PUÒ. Il numero dell'ADR sul modello di embedding
  è ancora da assegnare: usare `adr-NNN-modello-embedding`.

## Interfacce (non cambiare senza accordo del gruppo)
Firma e formato di `cerca_linee_guida(query, direttiva=None, k=4)`: `docs/agenti/contratti/contratto-risultati-ricerca.md`
(stato: proposta) e `rag/README.md`.

## Stack
- Python 3.12+ (venv `.venv` nella radice del repo), moduli eseguiti con `python -m rag.<modulo>`.
- PDF: `pymupdf`. Embedding: LM Studio (`/v1/embeddings`, client `openai`), modello `text-embedding-bge-m3`,
  senza prefissi; soglia 0.607. Tutto configurabile da `.env` (vedi `.env.example`).
- Vector DB: ChromaDB 1.5.9 (client e immagine docker con la stessa versione), metrica cosine.
  `CHROMA_HOST` vuoto = indice locale in `rag/data/chroma/`. La collezione registra il modello usato.

## File
```
rag/
  config.py        variabili d'ambiente
  direttive.py     direttive 0-13 -> titolo e intervallo di pagine PDF
  ingest.py        PDF -> pulizia -> sezioni -> chunk -> embedding -> Chroma (idempotente, sostituzione sicura)
  vettori.py       client LM Studio (embedding) e Chroma, controllo del modello dell'indice
  search.py        cerca_linee_guida
  tests/           pytest senza LM Studio; eval_compare.py + eval_queries.json (congelato)
  bozze-docs/      contratto, brief, domande aperte proposte
```

## Comandi (dalla radice del repository)
```
.venv\Scripts\activate
python -m rag.ingest --dry-run                       # statistiche chunk, senza LM Studio
python -m rag.ingest                                 # indicizza solo se serve (idempotente)
python -m rag.ingest --reset                         # ricostruisce comunque (cambio di modello)
python -m rag.search "quante volte mangiare dolci" --direttiva 6
python -m pytest rag/tests retrieval/tests
python -m rag.tests.eval_compare --collezione-produzione
```

## Stile
- Codice e commenti in italiano, snake_case, type hints, funzioni piccole e testabili.
- Nessun segreto nel codice (tutto da .env).
- Prima di dire "funziona", eseguire i test e una ricerca di prova.
