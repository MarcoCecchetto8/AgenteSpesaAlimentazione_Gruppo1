---
tags: [brief, ruolo, rag, retrieval]
stato: proposta
aggiornato: 2026-11-24
---

# Brief del ruolo Documenti e retrieval

## Responsabilità
Il ruolo DEVE fornire la ricerca nelle *Linee guida per una sana alimentazione – CREA 2018*:
acquisizione del PDF, pulizia, chunking, metadati (direttiva, sezione, pagina), embedding,
indicizzazione nel database vettoriale e funzione di ricerca `cerca_linee_guida`,
secondo [[contratto-risultati-ricerca]]. Il codice si trova in `rag/`.

Non rientrano nel ruolo: grafo e prompt dell'agente, server MCP, strumenti sui prodotti,
interfaccia web, database delle conversazioni, `docker-compose.yml`.
L'assegnazione del catalogo prodotti è ancora in discussione: per ora `catalogo.db`, `fetch_off.py`
e i relativi test restano in `retrieval/` (vedi [[domande-aperte]]).

## Consegne

| Consegna | Stato |
|---|---|
| PDF CREA 2018 in `rag/data/raw/` | fatto |
| Ingestion: pulizia, sezioni da titoli in grassetto, chunk da circa 900 caratteri con 150 di sovrapposizione, circa 1100 chunk | fatto |
| `cerca_linee_guida` con stati ok / nessun_risultato / errore | fatto |
| Test automatici senza LM Studio | fatto |
| Valutazione: 15 domande pertinenti e 9 fuori tema, lista congelata | fatto |
| Scelta del modello di embedding | proposta, vedi [[adr-NNN-modello-embedding]] |
| Indice di produzione con il modello scelto | in corso |
| Blocco di docker-compose per `chroma` e `ingest` | proposto in `rag/README.md` al ruolo Applicazione |
| Sezione del rapporto di valutazione (casi di prova e limiti) | da fare |

## Dipendenze

| Da / verso | Cosa |
|---|---|
| ← LM Studio (ambiente) | modello di embedding caricato e server attivo; dai container si raggiunge tramite `host.docker.internal` |
| → Agente e strumenti | usa `cerca_linee_guida` e DEVE rispettare gli obblighi del consumatore definiti nel contratto |
| ↔ Applicazione | servizi `chroma` e `ingest` nel compose, volume dell'indice, variabili d'ambiente |
| ↔ Gruppo | modalità di invocazione e proprietà del catalogo prodotti: vedi [[domande-aperte]] |

## Uso da parte dell'agente

Modalità **non ancora decisa** ([[domande-aperte]]). Le opzioni sono tre:

1. **Import Python** nel processo del server MCP (FastMCP):
   `from rag.search import cerca_linee_guida`. È l'ipotesi concordata a voce all'inizio.
   L'immagine dell'agente DEVE includere `rag/` e le sue dipendenze.
2. **Server MCP dedicato** del ruolo RAG: l'agente si collega a due server MCP.
3. **Servizio HTTP**: un container in più, e il server MCP fa da intermediario.

In ogni caso il formato dei risultati resta quello del contratto.

## Limiti noti
- Le tabelle del PDF diventano testo lineare.
- Le sezioni sono riconosciute dal grassetto: qualche intestazione di tabella può risultare come sezione.
- La soglia di pertinenza non basta a escludere tutte le domande fuori ambito (vedi [[adr-NNN-modello-embedding]]).
