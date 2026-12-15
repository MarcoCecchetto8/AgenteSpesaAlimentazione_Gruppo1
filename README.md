# Assistente per la spesa e l'alimentazione — Traccia C

Progetto finale ITS: un assistente che chatta e aiuta a scegliere prodotti alimentari confezionati. Confronta valori nutrizionali e Nutri-Score, verifica gli allergeni dichiarati dall'utente e risponde a domande di educazione alimentare citando le *Linee guida per una sana alimentazione* (CREA 2018).

Componenti: modello linguistico locale (LM Studio), agente Python + LangGraph, strumenti esposti via MCP, ricerca documentale (RAG) su database vettoriale, interfaccia web con storico delle conversazioni. Tutto si avvia con `docker compose up`.

> **Stato (2026-12-15):** sistema completo e integrato in `main`: applicazione (backend Rust, frontend React, Docker), agente (Python + LangGraph) con i server MCP `mcp-prodotti` e `mcp-linee-guida`, RAG sulle linee guida CREA 2018. Casi di prova dell'agente e riepilogo in [`valutazione/agente/riepilogo.md`](valutazione/agente/riepilogo.md). Stato dettagliato: [`docs/agenti/stato-avanzamento.md`](docs/agenti/stato-avanzamento.md).

---

## Per la squadra: da dove iniziare

1. **Leggi la guida per la squadra**: [`docs/umani/guida-squadra.md`](docs/umani/guida-squadra.md). Spiega a che punto siamo, chi fa cosa, come far lavorare la tua AI (con il messaggio di avvio da incollare) e il calendario.
2. **Apri `docs/` come vault in Obsidian** (non tutta la cartella del repository). Il punto di ingresso è `docs/00-indice.md`; con Ctrl+G vedi il grafo dei collegamenti.
3. **Leggi la guida passo per passo del tuo ruolo** (scritta anche per la tua AI):
   - Agente e strumenti → [`docs/agenti/brief-ruolo-agente.md`](docs/agenti/brief-ruolo-agente.md)
   - Documenti e retrieval → [`docs/agenti/brief-ruolo-rag.md`](docs/agenti/brief-ruolo-rag.md)
   - Applicazione → [`docs/agenti/specs/2026-11-24-applicazione-design.md`](docs/agenti/specs/2026-11-24-applicazione-design.md)
4. **Se usi un assistente AI** (Claude Code, Codex, Cursor, Copilot…): legge da solo [`AGENTS.md`](AGENTS.md), che contiene le regole comuni. Aprilo nella root del repository e digli per quale ruolo stai lavorando.

## Ruoli

| Ruolo | Cartella | Responsabilità |
|---|---|---|
| Applicazione | `app/`, `docker-compose.yml` | interfaccia web (React), backend (Rust + Axum), database conversazioni (SQLite), integrazione con l'agente, Docker Compose |
| Agente e strumenti | `agente/` | grafo dell'agente (Python + LangGraph, servizio HTTP), prompt, server MCP, strumenti sul catalogo Open Food Facts |
| Documenti e retrieval | `rag/` | acquisizione e pulizia delle linee guida CREA, chunking, metadati, embedding, indicizzazione, strumento di ricerca |

## Struttura del repository

```
AGENTS.md            regole comuni per gli assistenti AI (CLAUDE.md lo importa)
README.md            questo file; diventerà il documento di consegna
docker-compose.yml   avvio del sistema: app, agente + mcp-prodotti, RAG (vectordb, ingest-linee-guida, mcp-linee-guida)
docker-compose.mock.yml       aggiunta: agente finto con scenari scriptati (prove senza LM Studio)
avvia.bat / ferma.bat avvio e arresto con un doppio clic (Windows); avvia.sh per Linux e macOS
.env.example         variabili d'ambiente con i valori predefiniti
docs/                vault Obsidian: solo documentazione .md
  agenti/            fonte di verità: requisiti con ID, decisioni (ADR), contratti, guide dei ruoli, design, piani
  umani/             spiegazioni, glossario, guida per la squadra, materiale di studio
app/                 componente Applicazione
agente/              componente Agente e strumenti (dettagli in agente/AGENTS.md)
rag/                 componente Documenti e retrieval (dettagli in rag/README.md)
data/                dati versionati: linee guida CREA (data/linee-guida/), catalogo Open Food Facts (data/off/)
valutazione/         casi di prova e risultati (valutazione/agente/)
```

## Come lavoriamo (sintesi)

- **Un branch per ruolo** (`feat/applicazione`, `feat/agente`, `feat/rag`), unito a `main` tramite pull request. `main` contiene solo cose che funzionano.
- **Non si modificano le cartelle degli altri ruoli** senza accordo.
- **Tutto ciò che collega due componenti passa dai contratti** in `docs/agenti/contratti/`: prima si propone la modifica al contratto, il gruppo la approva, poi si implementa.
- **Ogni decisione tecnica diventa un ADR** in `docs/agenti/decisioni/`. Le questioni non ancora decise stanno in `docs/agenti/domande-aperte.md`.
- Dettagli in [`docs/umani/guida-squadra.md`](docs/umani/guida-squadra.md).

## Scadenze

| Data | Cosa |
|---|---|
| 2026-12-01 *(proposta, slittata dal 27/11)* | contratti tra componenti concordati (formato agente ↔ app, risultati della ricerca) |
| 2026-12-03 | checkpoint del backend Rust — superato il 2026-11-24 |
| 2026-12-10 *(proposta)* | sistema integrato e casi di prova TC-01..TC-07 eseguiti |
| 2026-12-16 | **consegna** del repository e presentazione alla lavagna |

Calendario completo: [`docs/umani/guida-squadra.md`](docs/umani/guida-squadra.md) § 9.

---

## Applicazione

Interfaccia web (React) e backend (Rust + Axum) con lo storico delle conversazioni in SQLite. Un solo container serve sia l'interfaccia sia le API.

**Avvio con l'agente finto** (non servono LM Studio né l'agente vero; scenari scriptati):

```
docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build
```

Il file base avvia anche i servizi RAG, che l'agente finto non usa: per avviare solo app e agente finto (più veloce, senza errori di LM Studio nei log) aggiungi `app mock-agente` in fondo al comando.

Poi apri `http://localhost:8080`. Per provare scenari diversi scrivi nel messaggio una di queste parole chiave (definite in `app/backend/src/mock.rs`); senza parole chiave si ottiene la risposta normale con strumenti, fonti e tabella:

- `[errore]`: l'agente fallisce dopo il primo strumento (errore fatale del turno).
- `[silenzio]`: l'agente smette di inviare eventi senza chiudere (prova del timeout).
- `[tronca]`: lo stream finisce a metà, senza `done` (errore `stream_interrotto`).
- `[strumento-ko]`: uno strumento fallisce ma la risposta si completa lo stesso.

**Avvio con un doppio clic** (Windows): `avvia.bat` nella cartella del progetto. Controlla che Docker sia acceso (se no apre Docker Desktop), avvisa se LM Studio non risponde, esegue `docker compose up -d --build`, aspetta l'app e apre `http://localhost:8080`. `ferma.bat` esegue `docker compose down` (conversazioni e indice restano). Su Linux e macOS: `./avvia.sh`.

**Avvio normale** (sistema completo: app, agente con i server MCP `mcp-prodotti` e `mcp-linee-guida`, RAG; serve LM Studio in esecuzione sull'host, vedi «Prerequisiti» più sotto):

```
docker compose up --build
```

La porta 8080 è pubblicata solo su `127.0.0.1` (l'app non ha autenticazione e tiene dati sensibili); per una demo da un altro dispositivo della rete cambia `ports` in `docker-compose.yml` come spiegato nel commento.

Se l'agente non risponde l'app parte lo stesso e mostra "Agente non raggiungibile" (CONS-06c). Le conversazioni stanno nel volume `app-data` e sopravvivono a `docker compose down`; `docker compose down -v` le cancella.

**Variabili d'ambiente**: tutte facoltative, con i default elencati e commentati in [`.env.example`](.env.example) (copialo in `.env` per cambiarle): `APP_PORTA`, `DATABASE_URL`, `AGENTE_URL`, `TIMEOUT_CONNESSIONE_S`, `TIMEOUT_PRIMO_EVENTO_S`, `TIMEOUT_INATTIVITA_S`, `TIMEOUT_TOTALE_S`, `RUST_LOG`.

**Formato di API ed eventi**: API dell'app e eventi SSE verso il browser in [`docs/agenti/specs/2026-11-24-applicazione-design.md`](docs/agenti/specs/2026-11-24-applicazione-design.md) (§7); formato tra app e agente in [`docs/agenti/contratti/contratto-app-agente.md`](docs/agenti/contratti/contratto-app-agente.md).

**Test** (dalla root del repository):

```
cargo test --manifest-path app/backend/Cargo.toml
npm --prefix app/frontend run test -- --run
```

Su alcune macchine Windows (Smart App Control attivo) `cargo` deve girare dentro WSL perché i build script vengono bloccati: il comando completo e le spiegazioni sono in [`app/AGENTS.md`](app/AGENTS.md).

---

## Consegna *(in costruzione)*

Sezioni richieste dalla traccia (CONS-03), da completare insieme:

- **Prerequisiti**: Docker con Docker Compose; **LM Studio ≥ 0.4.8** in esecuzione sull'host con il server locale attivo; almeno un modello addestrato per l'uso di strumenti; il modello di embedding **`text-embedding-bge-m3`** scaricato e caricato in LM Studio (serve all'indicizzazione e a ogni ricerca nelle linee guida). Consiglio: caricare **a mano** sia il modello di chat sia quello di embedding, perché con il caricamento automatico LM Studio potrebbe scaricare l'uno per caricare l'altro. Se i container non raggiungono `host.docker.internal:1234`, attivare **"Serve on Local Network"** nelle Server Settings di LM Studio.
- **Configurazione**: facoltativa. Tutte le variabili hanno un default; per cambiarle copiare [`.env.example`](.env.example) in `.env` (sezione «Variabili del compose (RAG)» per embedding, soglia e collezione).
- **Ingestion dei documenti**: **automatica**. A ogni `docker compose up` il servizio `ingest-linee-guida` porta l'indice delle linee guida allo stato atteso e termina ([ADR-030](docs/agenti/decisioni/adr-030-ingestion-automatica-compose.md)). La prima volta servono da 4 a 11 minuti con LM Studio acceso e `text-embedding-bge-m3` caricato; nel frattempo lo strumento di ricerca risponde «indice non pronto». Negli avvii successivi, con le stesse sorgenti, ci mette pochi secondi. `docker compose ps` lo mostra come `Exited (0)`: è normale. Con `Exited (1)` il motivo è in `docker compose logs ingest-linee-guida` (di solito LM Studio spento o modello non caricato): basta rilanciare `docker compose up`. Ricostruzione forzata, obbligatoria dopo un cambio di modello di embedding: `docker compose run --rm ingest-linee-guida python -m rag.ingest --reset`. L'indice sta nel volume `chroma-data` (sopravvive a `docker compose down`; `down -v` lo cancella). Dettagli della pipeline in [`rag/README.md`](rag/README.md).
- **Numeri di pagina delle fonti**: la «pagina» mostrata sotto le risposte è la pagina **del file PDF** (da 1), e il collegamento «link» apre il PDF proprio lì. Il numero **stampato** sulla pagina è più basso di uno: pagina 92 = pagina stampata 91. Chi consulta la copia cartacea deve cercare quel numero.
- **Dati strutturati**: catalogo Open Food Facts scaricato una volta e versionato in `data/off/catalogo.json` (101 prodotti: biscotti, cereali, yogurt, bevande) con la tassonomia degli allergeni `data/off/allergeni_off.json`; nessuna chiamata a Open Food Facts a runtime ([ADR-003](docs/agenti/decisioni/adr-003-catalogo-off-versionato.md), [ADR-016](docs/agenti/decisioni/adr-016-catalogo-off-json-grezzo.md)). Script di generazione: `agente/script/scarica_catalogo.py` (comandi in `agente/AGENTS.md`). Gli strumenti `cerca_prodotto`, `verifica_allergeni` e `confronta_prodotti` stanno nel server MCP `mcp-prodotti`.
- **Avvio**: doppio clic su `avvia.bat` (Windows) o `./avvia.sh` (Linux/macOS), oppure `docker compose up --build` (sei servizi: `app`, `agente`, `mcp-prodotti`, `vectordb`, `ingest-linee-guida`, `mcp-linee-guida`; l'indicizzazione termina da sola), poi `http://localhost:8080`. Scegliere il modello di chat dal selettore in alto.
- **Modello consigliato** (scelto dal gruppo): **`openai/gpt-oss-20b`** con livello di ragionamento **basso** (`low`), quello provato nei casi di prova ([`valutazione/agente/riepilogo.md`](valutazione/agente/riepilogo.md)): prima parola in circa 3 secondi e circa 35 secondi per una domanda con strumenti su un PC con solo processore e 48 GB di RAM; usa quasi sempre gli strumenti. Contesto consigliato in LM Studio: 16k. Si può scegliere un altro modello dal selettore: l'agente non dipende dal modello e i suoi controlli (codici a barre non inventati, avviso sui numeri senza fonte) valgono per tutti; un modello che non chiama gli strumenti però risponde a memoria, e l'agente può solo segnalarlo. Livelli di ragionamento più alti rendono le risposte molto più lente su questo hardware.
- **Strumenti MCP** (server `mcp-prodotti`, catalogo locale; `cerca_linee_guida` è del server `mcp-linee-guida`):

  | Strumento | Parametri | Risultato | Errori |
  |---|---|---|---|
  | `cerca_prodotto` | `nome` **oppure** `codice_a_barre`; `categoria` facoltativa (biscotti, cereali, yogurt, bevande): se nella categoria non c'è niente la ricerca si ripete su tutte | `ok` con prodotti e valori per 100 g/ml, `vuoto`, `troppe_corrispondenze` (più di 5) | `parametri_non_validi`, `catalogo_non_disponibile` |
  | `verifica_allergeni` | `codice_a_barre`; `allergeni` (nomi in italiano, come li scrive l'utente) | per ogni allergene `presente` / `tracce` / `assente` / `non verificabile`, con il campo del prodotto da cui deriva, il motivo e una spiegazione scritta dal codice; mai «assente» senza dati | `parametri_non_validi`, `prodotto_non_trovato`, `catalogo_non_disponibile` |
  | `confronta_prodotti` | `codici_a_barre` (da 2 a 5, diversi) | per ogni valore minimo, massimo e differenza, ordine per Nutri-Score, prodotti esclusi per dato assente (i calcoli li fa il codice) | `parametri_non_validi`, `prodotto_non_trovato`, `catalogo_non_disponibile` |
  | `cerca_linee_guida` | `query`; `k` e `direttiva` facoltativi | passaggi con direttiva, sezione e pagina, oppure `vuoto` | vedi [`contratto-risultati-ricerca.md`](docs/agenti/contratti/contratto-risultati-ricerca.md) |
- **Formato concordato tra i componenti**: [`contratto-app-agente.md`](docs/agenti/contratti/contratto-app-agente.md) e [`contratto-risultati-ricerca.md`](docs/agenti/contratti/contratto-risultati-ricerca.md).

## Fonti e licenze dei dati

- *Linee guida per una sana alimentazione*, revisione 2018 — CREA (documento pubblico e gratuito).
- Open Food Facts — dati con licenza **ODbL** (Open Database License); attribuzione obbligatoria.
