# Assistente per la spesa e l'alimentazione — Traccia C

Progetto finale ITS: un assistente che chatta e aiuta a scegliere prodotti alimentari confezionati. Confronta valori nutrizionali e Nutri-Score, verifica gli allergeni dichiarati dall'utente e risponde a domande di educazione alimentare citando le *Linee guida per una sana alimentazione* (CREA 2018).

Componenti: modello linguistico locale (LM Studio), agente Python + LangGraph, strumenti esposti via MCP, ricerca documentale (RAG) su database vettoriale, interfaccia web con storico delle conversazioni. Tutto si avvia con `docker compose up`.

> **Stato (2026-11-28):** il componente Applicazione (backend Rust, frontend React, Docker) è completo e in `main`; mancano l'agente e la parte RAG dei compagni, per i quali ci sono guide passo per passo (sotto). Stato dettagliato: [`docs/agenti/stato-avanzamento.md`](docs/agenti/stato-avanzamento.md). Le sezioni di consegna (prerequisiti, ingestion, avvio) sono **in costruzione** e verranno completate prima del 16 dicembre.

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
docker-compose.yml   avvio del sistema (per ora solo l'app; gli altri servizi in arrivo)
docker-compose.mock.yml       aggiunta: agente finto con scenari scriptati (prove senza LM Studio)
docker-compose.lmstudio.yml   aggiunta TEMPORANEA: agente ponte verso LM Studio, senza strumenti
.env.example         variabili d'ambiente con i valori predefiniti
docs/                vault Obsidian: solo documentazione .md
  agenti/            fonte di verità: requisiti con ID, decisioni (ADR), contratti, guide dei ruoli, design, piani
  umani/             spiegazioni, glossario, guida per la squadra, materiale di studio
app/                 componente Applicazione
agente/              (da creare) componente Agente e strumenti
rag/                 (da creare) componente Documenti e retrieval
data/                (da creare) corpus (data/linee-guida/) e catalogo prodotti (data/off/) versionati
valutazione/         (da creare) casi di prova e rapporto di valutazione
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

Poi apri `http://localhost:8080`. Per provare scenari diversi scrivi nel messaggio una di queste parole chiave (definite in `app/backend/src/mock.rs`); senza parole chiave si ottiene la risposta normale con strumenti, fonti e tabella:

- `[errore]`: l'agente fallisce dopo il primo strumento (errore fatale del turno).
- `[silenzio]`: l'agente smette di inviare eventi senza chiudere (prova del timeout).
- `[tronca]`: lo stream finisce a metà, senza `done` (errore `stream_interrotto`).
- `[strumento-ko]`: uno strumento fallisce ma la risposta si completa lo stesso.

**Avvio con l'agente ponte** (TEMPORANEO: chat vera con un modello di LM Studio, ma senza strumenti né fonti; richiede LM Studio acceso con il server sulla porta 1234):

```
docker compose -f docker-compose.yml -f docker-compose.lmstudio.yml up --build
```

**Avvio normale** (richiede l'agente vero, definito dagli altri ruoli, e LM Studio in esecuzione sull'host):

```
docker compose up --build
```

La porta 8080 è pubblicata solo su `127.0.0.1` (l'app non ha autenticazione e tiene dati sensibili); per una demo da un altro dispositivo della rete cambia `ports` in `docker-compose.yml` come spiegato nel commento.

Se l'agente non c'è l'app parte lo stesso e mostra "Agente non raggiungibile" (CONS-06c). Le conversazioni stanno nel volume `app-data` e sopravvivono a `docker compose down`; `docker compose down -v` le cancella.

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

- **Prerequisiti**: Docker con Docker Compose; **LM Studio ≥ 0.4.8** in esecuzione sull'host con il server locale attivo; almeno un modello addestrato per l'uso di strumenti.
- **Configurazione**: copiare `.env.example` in `.env` (in arrivo).
- **Ingestion dei documenti**: comando da definire (ruolo Documenti e retrieval).
- **Dati strutturati**: catalogo Open Food Facts scaricato una volta e versionato; script di generazione (ruolo Agente e strumenti).
- **Avvio**: `docker compose up`, poi `http://localhost:8080`.
- **Formato concordato tra i componenti**: [`contratto-app-agente.md`](docs/agenti/contratti/contratto-app-agente.md) e [`contratto-risultati-ricerca.md`](docs/agenti/contratti/contratto-risultati-ricerca.md).

## Fonti e licenze dei dati

- *Linee guida per una sana alimentazione*, revisione 2018 — CREA (documento pubblico e gratuito).
- Open Food Facts — dati con licenza **ODbL** (Open Database License); attribuzione obbligatoria.
