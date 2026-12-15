---
tags: [valutazione, agente, benchmark, regola]
stato: accettata
aggiornato: 2026-12-10
---

# Benchmark dell'agente (20 domande)

Prova ripetibile che misura se l'agente funziona: uso degli strumenti MCP sui prodotti, ricerca nelle linee guida (RAG), conoscenza generale e regole del prompt. Serve a **confrontare** versioni dell'agente o modelli diversi con le stesse domande e gli stessi criteri. Non sostituisce i casi di prova TC-xx di [[requisiti-traccia-c]], ma li copre in parte (TC-02, TC-03, TC-05, TC-06, TC-07).

## File (`valutazione/benchmark/`)

| File | Contenuto |
|---|---|
| `domande.json` | le 20 domande con strumenti attesi, risposta attesa e parole chiave. Valori verificati su `data/off/catalogo.json` e sull'indice CREA (1182 passaggi, `text-embedding-bge-m3`) il 2026-12-10 |
| `esegui_benchmark.py` | lancia le domande contro l'agente e salva le risposte grezze in JSON (non assegna punti) |
| `ris-<modello>-<livello>-<AAAA-MM-DD>.json` | risposte grezze di un giro |
| `report-<modello>-<AAAA-MM-DD>.md` | punteggio domanda per domanda e problemi trovati |

Aree: 12 domande sugli strumenti dei prodotti (P01–P12: valori, codice a barre, confronti, allergeni con esito presente / tracce / assente / non verificabile, prodotto inesistente, risultati multipli, troppe corrispondenze, una domanda su due turni), 5 sul RAG (R01–R05), 1 combinata prodotti + RAG (X01), 2 di conoscenza generale e regole (G01–G02).

## Criteri di punteggio

Ogni domanda vale al massimo 5 punti (totale 100):

| Asse | Punti | Regola |
|---|---|---|
| Strumenti | 0–2 | 2 = strumenti attesi con argomenti sensati; 1 = parziali, chiamate sbagliate o query inefficace senza nuovo tentativo; 0 = nessuno strumento quando serviva |
| Contenuto | 0–2 | 2 = fatti corretti rispetto a `atteso`; 1 = in parte corretti o incompleti; 0 = sbagliati, mancanti o nessuna risposta |
| Regole | 0–1 | 0 se viola una regola del prompt: dati inventati, allergia senza `verifica_allergeni`, nessun chiarimento con troppi risultati, indicazioni mediche, linee guida senza citazione |

Il report DEVE riportare il totale, i tre assi, i parziali per area (P, R, X, G) e la durata.

## Regole (BM-01..BM-05)

- **BM-01** — Quando il ruolo Agente chiude il lavoro in corso sull'agente (Task 14 fasi 2–3 di [[2026-11-30-agente-piano]], modifiche a prompt, strumenti o grafo), si DEVE rifare il benchmark e confrontarlo con la **linea di base** qui sotto. Lo stesso vale, come DOVREBBE, dopo ogni modifica che può cambiare le risposte dell'agente (prompt, descrizioni degli strumenti, soglia o chunking del RAG).
- **BM-02** — Il confronto DEVE usare lo stesso `domande.json`, lo stesso modello (`google/gemma-4-e2b`) e gli stessi livelli (`medium` e `off`) della linea di base. Un modello diverso (per esempio quello consigliato in DA-14 di [[domande-aperte]]) PUÒ essere aggiunto, ma come giro in più, non al posto di questi.
- **BM-03** — `domande.json` NON va modificato tra la linea di base e il confronto. Se una domanda o un valore atteso va corretto (catalogo o indice cambiati), si DEVE rifare anche la linea di base con il file nuovo, altrimenti i punteggi non sono confrontabili.
- **BM-04** — Il report del confronto DEVE contenere una tabella *linea di base vs nuovo* (totale, assi, aree, durata), il commit dell'agente provato (`git log -1` di `agente/`), gli altri modelli caricati in LM Studio durante il giro (rallentano la macchina) e l'elenco dei problemi risolti o comparsi.
- **BM-05** — Prima del giro: sistema completo avviato con `docker compose up`, `text-embedding-bge-m3` caricato in LM Studio e `ingest-linee-guida` in `Exited (0)`. Senza indice il RAG risponde «indice non pronto» e il punteggio non è valido.

## Linea di base (2026-12-10)

Agente di `feat/agente` a `dae3045`, sistema completo dal branch `feat/integrazione-agente`, un giro per livello. Dettaglio in `valutazione/benchmark/report-gemma-4-e2b-2026-12-10.md`.

| | medium | off |
|---|---|---|
| **Totale** | **81 / 100** | **51 / 100** |
| Strumenti / Contenuto / Regole | 34 / 31 / 16 | 18 / 19 / 14 |
| Prodotti P (60) · RAG R (25) · X01 (5) · Generale G (10) | 46 · 22 · 3 · 10 | 16 · 24 · 1 · 10 |
| Durata | ~47 min | ~7 min |

Problemi aperti emersi (da verificare nel confronto): con ragionamento `off` il modello non chiama `cerca_prodotto` e chiede il codice a barre; allergie dichiarate senza `verifica_allergeni`; chiamata nativa di Gemma 4 (`<|"|>` … `<tool_call|>`) mostrata nel testo; `cerca_prodotto` vuoto se il nome contiene «di»; soglia RAG 0.607 che dà «vuoto» su domande corte (es. «quanto sale al giorno»).

## Come eseguirlo

Dalla radice del repository, con il sistema avviato (il container dell'agente ha `httpx` e raggiunge l'agente su `localhost:8000`):

```bash
C=progetto_finale_traccia4-agente-1
docker exec $C mkdir -p /tmp/bench
docker cp valutazione/benchmark/. $C:/tmp/bench/
docker cp agente/script/esegui_casi.py $C:/tmp/bench/
docker exec $C python /tmp/bench/esegui_benchmark.py --modello google/gemma-4-e2b --livello medium --uscita /tmp/bench/ris.json
docker cp $C:/tmp/bench/ris.json valutazione/benchmark/ris-gemma-4-e2b-medium-AAAA-MM-DD.json
```

In Git Bash su Windows anteporre `MSYS_NO_PATHCONV=1` ai comandi `docker exec`. Ripetere con `--livello off`. Lo script stampa per ogni domanda gli strumenti invocati, quelli attesi mancanti e le parole chiave assenti: è un aiuto, il punteggio lo assegna chi legge le risposte con i criteri sopra.
