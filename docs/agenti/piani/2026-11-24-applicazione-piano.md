---
tags: [piano, applicazione, implementazione]
stato: proposta
aggiornato: 2026-11-24
---

# Componente Applicazione — Piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Costruire il componente Applicazione (backend Rust, DB SQLite, frontend React, Docker) descritto nel design approvato, sviluppabile e verificabile senza i componenti dei compagni grazie a un agente finto.

**Architecture:** Un crate Rust (`app/backend`) espone `/api/*`, salva su SQLite e fa da tramite allo streaming dell'agente tramite un task in background che traduce gli eventi dell'agente in eventi propri dell'app, li scrive nel DB e li inoltra al browser via SSE. Lo stesso crate contiene l'agente finto (`mock_agente`). Il frontend (`app/frontend`, Vite + React + TS) consuma solo `/api/*`. Un unico container `app` serve API e file statici.

**Tech Stack:** Rust stabile (axum, tokio, tower-http, sqlx con SQLite **senza macro di query**, reqwest con stream, eventsource-stream, serde, chrono, uuid, tracing, thiserror; dev: tempfile, tower, http-body-util) · Node 24 + Vite + React + TypeScript (react-markdown, remark-gfm; dev: vitest, jsdom, @testing-library/react, @testing-library/user-event) · Docker Compose.

**Spec:** [[2026-11-24-applicazione-design]] (`docs/agenti/specs/2026-11-24-applicazione-design.md`). Requisiti: [[requisiti-traccia-c]]. Contratto agente: [[contratto-app-agente]].

## Global Constraints

- **Prima di scrivere qualsiasi codice**, annunciare esplicitamente all'utente: "Ora inizio a scrivere il codice: …" con cosa verrà scritto. Vale all'inizio e a ogni ripresa dopo una fase non di codice (design §15).
- Ogni task termina con una **sosta di spiegazione**: spiegare all'utente il codice del task (cosa fa, perché, come difenderlo alla lavagna) e aggiornare il file di studio indicato in `docs/umani/` (wikilink, frontmatter `tags`/`stato`/`aggiornato`). L'utente sta imparando Rust.
- Codice Rust **didattico**: niente trait generici elaborati, macro proprie, lifetime espliciti non necessari; commenti sul *perché* dove non ovvio.
- SQL **solo** in `app/backend/src/db.rs`; conoscenza del formato dell'agente **solo** in `app/backend/src/agente.rs` (design C4).
- Query con `sqlx::query` / `sqlx::query_as` + `#[derive(sqlx::FromRow)]`, **mai** le macro `query!`/`query_as!` (la build Docker non ha un DB, design C6). `sqlx::migrate!` è ammesso (incorpora i file, non serve un DB).
- Ogni connessione SQLite: `foreign_keys = ON`, journal `WAL`, `create_if_missing = true` (design C7).
- API JSON in `snake_case` e con nomi italiani esattamente come in design §6–§7. Errori non-stream: `{"errore": {"codice": "...", "messaggio": "..."}}`.
- Identificativi: UUID v4 stringa. Date: ISO 8601 UTC (`chrono::Utc::now().to_rfc3339()`).
- Una sola generazione attiva **in tutta l'app** (design §8.3).
- Variabili d'ambiente e default: `APP_PORTA=8080`, `DATABASE_URL=sqlite:///data/conversazioni.db`, `AGENTE_URL=http://agente:8000`, `TIMEOUT_CONNESSIONE_S=5`, `TIMEOUT_PRIMO_EVENTO_S=180`, `TIMEOUT_INATTIVITA_S=120`, `TIMEOUT_TOTALE_S=600`, `RUST_LOG=info`, `APP_CARTELLA_STATICA=./static`.
- Testi esatti per l'utente (copiare alla lettera):
  - titolo provvisorio: `Nuova conversazione`
  - modello senza strumenti: `Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida.`
  - modello non caricato: `non in memoria: la prima risposta sarà più lenta`
  - modello assente: `modello non più disponibile`
  - agente giù: `Agente non raggiungibile`
  - riapertura durante generazione: `Risposta in corso…`
  - altra chat in generazione: `Risposta in corso in un'altra conversazione`
  - stream interrotto lato browser: `Connessione interrotta`
  - codice `nessun_modello`: `Nessun modello selezionato: avvia LM Studio e scegli un modello`
  - recupero all'avvio: `Risposta interrotta dal riavvio del sistema`
  - codice `agente_non_raggiungibile`: `L'agente non è raggiungibile. Verifica che i servizi siano avviati.`
  - codice `timeout_agente`: `L'agente non ha risposto in tempo.`
  - codice `stream_interrotto`: `La risposta si è interrotta inaspettatamente.`
- Commit frequenti; ogni messaggio di commit cita gli ID dei requisiti (es. `UI-P01`) e termina con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Comandi (da root del repo): backend `cargo test --manifest-path app/backend/Cargo.toml`; frontend `npm --prefix app/frontend run test -- --run`.

## Review Focus

1. **Macchina pulita con LM Studio/agente spento**: il primo messaggio (senza modello, o con agente irraggiungibile) produce un errore *dentro la conversazione* e l'interfaccia resta usabile; un secondo invio non riceve 409. → test in Task 6 (`nessun_modello_errore_in_conversazione`, `agente_spento_errore_e_slot_liberato`).
2. **Browser che si disconnette durante la risposta** (scheda chiusa, cambio conversazione): il backend completa e salva tutto. → Task 6 (`disconnessione_browser_risposta_salvata`).
3. **Agente che tace o chiude lo stream senza `done`**: errore `timeout_agente` / `stream_interrotto` salvato, passaggi aperti chiusi in errore, slot liberato. → Task 6 (`silenzio_agente_timeout`, `stream_troncato_errore`).
4. **Riavvio del container durante una generazione**: messaggi e passaggi `in_corso` diventano `errore` all'avvio. → Task 2 (`recupera_interrotti_marca_errore`).
5. **Primo messaggio con caratteri multi-byte** (accenti, emoji) più lungo di 50 caratteri: il titolo si tronca senza panic (in Rust tagliare una `&str` a un indice di byte non valido va in panic). → Task 2 (`titolo_multibyte_non_va_in_panic`).

---

## Struttura dei file

```
.gitignore                         (modifica) target/, node_modules/, dist/, .env, *.db
.env.example                       variabili del componente app (Task 11)
docker-compose.yml                 servizio app + segnaposto commentati per agente/mcp/vectordb (Task 11)
docker-compose.mock.yml            override: servizio mock-agente + AGENTE_URL verso il mock (Task 11)
app/AGENTS.md                      regole del componente (Task 0)
app/Dockerfile                     multi-stage (Task 11)
app/backend/
  Cargo.toml
  migrations/0001_schema_iniziale.sql
  src/lib.rs                       pub mod di tutti i moduli
  src/main.rs                      avvio server
  src/bin/mock_agente.rs           avvio agente finto
  src/config.rs                    Config da env
  src/errori.rs                    ErroreApp → risposta JSON
  src/stato.rs                     StatoApp condiviso
  src/app.rs                       router (API + statici)
  src/titolo.rs                    derivazione titolo
  src/db.rs                        tutte le query
  src/modelli_dati.rs              struct serializzabili (righe DB e risposte API)
  src/cronologia.rs                cronologia da inviare all'agente
  src/agente.rs                    contratto agente: tipi, parsing, traduzione, client HTTP
  src/eventi.rs                    EventoApp (schema stream verso il browser)
  src/generazione.rs               slot globale, task in background, Registratore DB
  src/api/mod.rs, salute.rs, conversazioni.rs, messaggi.rs, modelli.rs
  src/mock.rs                      router dell'agente finto (usato da bin e test)
  tests/comune/mod.rs              helper: DB temporaneo, avvio mock, StatoApp di test
  tests/api_conversazioni.rs
  tests/generazione.rs
app/frontend/
  package.json, vite.config.ts, tsconfig.json, index.html
  src/main.tsx, src/App.tsx, src/stili.css
  src/api/tipi.ts                  tipi TS speculari al JSON del backend
  src/api/client.ts                funzioni fetch
  src/api/sse.ts                   LettoreSse
  src/stato/messaggi.ts            applicaEvento (reducer di un messaggio in streaming)
  src/stato/formato.ts             formattazione durate e riga riassuntiva
  src/componenti/*.tsx             BarraLaterale, VoceConversazione, VistaChat, Intestazione,
                                   SelettoreModello, SelettoreRagionamento, MessaggioUtente,
                                   MessaggioAssistente, ListaPassaggi, Fonti, Metriche, CampoMessaggio
  src/**/*.test.ts(x)
docs/agenti/contratti/contratto-app-agente.md   (modifica, Task 4) proposta v0.1 del formato
docs/umani/studio-*.md                          materiale di studio (soste)
```

---

### Task 0: Prerequisiti, repository Git e regole del componente

**Files:**
- Modify: `.gitignore`
- Create: `app/AGENTS.md`

**Interfaces:** — (nessun codice)

- [ ] **Step 1: Verificare gli strumenti.** Run: `cargo --version; node --version; docker compose version`. Expected: tre versioni. **Al 2026-11-24 Rust NON è installato** su questa macchina: fermarsi e chiedere all'utente di installarlo (vedi nota in fondo al piano) prima di proseguire. Non installare nulla senza il suo consenso.
- [ ] **Step 2: Inizializzare Git** (se non esiste): `git init -b main`. Expected: `Initialized empty Git repository`.
- [ ] **Step 3: Estendere `.gitignore`** con `target/`, `node_modules/`, `dist/`, `.env`, `*.db`, `*.db-wal`, `*.db-shm` (mantenere `.superpowers/`).
- [ ] **Step 4: Scrivere `app/AGENTS.md`**: proprietario = ruolo Applicazione; stack e comandi di test (Global Constraints); regole "codice Rust didattico", "SQL solo in db.rs", "contratto agente solo in agente.rs"; rimando a design e piano; regola dell'annuncio prima del codice e delle soste di spiegazione.
- [ ] **Step 5: Commit iniziale** di tutto ciò che esiste (docs, AGENTS.md, CLAUDE.md, .gitignore). Messaggio: `docs: documentazione iniziale e regole del componente app`.

---

### Task 1: Scheletro backend, configurazione, errori, `/api/salute`

**Files:**
- Create: `app/backend/Cargo.toml`, `src/lib.rs`, `src/main.rs`, `src/config.rs`, `src/errori.rs`, `src/stato.rs`, `src/app.rs`, `src/api/mod.rs`, `src/api/salute.rs`, `tests/comune/mod.rs`, `tests/api_conversazioni.rs`
- Studio: `docs/umani/studio-rust-backend.md`

**Interfaces:**
- Produces:
  - `config::Config { porta: u16, database_url: String, agente_url: String, timeout_connessione: Duration, timeout_primo_evento: Duration, timeout_inattivita: Duration, timeout_totale: Duration, cartella_statica: PathBuf }`; `Config::da_env() -> Result<Config, String>` (default dei Global Constraints; valore non numerico → `Err` con il nome della variabile).
  - `errori::ErroreApp` enum: `NonTrovato(String)`, `Conflitto(String)`, `NonValido(String)`, `AgenteNonRaggiungibile(String)`, `Interno(String)`; `impl IntoResponse` → stato 404/409/422/502/500 e corpo `{"errore":{"codice":"non_trovato"|"conflitto"|"non_valido"|"agente_non_raggiungibile"|"interno","messaggio":...}}`; `impl From<sqlx::Error>` → `Interno`.
  - `stato::StatoApp { db: SqlitePool, config: Arc<Config>, http: reqwest::Client, generazione_attiva: Arc<Mutex<Option<String>>> }` (`#[derive(Clone)]`; `Mutex` di `std::sync`).
  - `app::router(stato: StatoApp) -> axum::Router` — tutte le rotte `/api/*` + file statici (Task 10).
  - `GET /api/salute` → `{"backend":"ok","agente":"ok"|"irraggiungibile","generazione_attiva":null|"<id>"}` (in questo task `agente` vale sempre `"irraggiungibile"`; il controllo reale arriva nel Task 4).
  - `tests/comune/mod.rs`: `async fn stato_di_test(agente_url: &str) -> (StatoApp, tempfile::TempDir)` (DB su file in cartella temporanea, timeout brevi: connessione 1 s, primo evento 2 s, inattività 1 s, totale 5 s); `async fn chiama(router: Router, req: Request<Body>) -> (StatusCode, serde_json::Value)`.

- [ ] **Step 1: Test che fallisce** in `tests/api_conversazioni.rs`:
```rust
#[tokio::test]
async fn salute_risponde_ok() {
    let (stato, _dir) = comune::stato_di_test("http://127.0.0.1:9").await;
    let (codice, corpo) = comune::chiama(app::router(stato), get("/api/salute")).await;
    assert_eq!(codice, StatusCode::OK);
    assert_eq!(corpo["backend"], "ok");
    assert!(corpo["generazione_attiva"].is_null());
}
```
- [ ] **Step 2:** Run backend tests. Expected: errore di compilazione (moduli inesistenti).
- [ ] **Step 3: Implementare** i moduli delle Interfaces. `stato_di_test` in questo task crea il pool con un `SqlitePool` vuoto (lo schema arriva nel Task 2). `main.rs`: legge `Config`, inizializza `tracing_subscriber` con `RUST_LOG`, crea `StatoApp`, ascolta su `0.0.0.0:{porta}`.
- [ ] **Step 4:** Run backend tests. Expected: `salute_risponde_ok ... ok`.
- [ ] **Step 5: Commit** `feat(app): scheletro backend e /api/salute`.
- [ ] **Step 6: Sosta di spiegazione** → `studio-rust-backend.md`: Cargo e crate, `async`/Tokio, Axum (router, handler, stato condiviso), `Result` e `?`, come `ErroreApp` diventa una risposta HTTP.

---

### Task 2: Schema DB, accesso ai dati, titolo, recupero all'avvio

**Files:**
- Create: `app/backend/migrations/0001_schema_iniziale.sql`, `src/db.rs`, `src/modelli_dati.rs`, `src/titolo.rs`
- Modify: `src/main.rs` (migrazioni + `recupera_interrotti` all'avvio), `tests/comune/mod.rs` (pool reale)
- Test: unit test in `src/titolo.rs`; `tests/api_conversazioni.rs` (test DB)
- Studio: `docs/umani/studio-database.md`

**Interfaces:**
- Consumes: `StatoApp`, `ErroreApp` (Task 1).
- Produces:
  - Schema = design §6, con: `CHECK` sui valori di `ruolo`, `stato`, `tipo`; `UNIQUE(conversazione_id, posizione)` su `messaggi`; `UNIQUE(messaggio_id, posizione)` su `passaggi` e `fonti`; FK con `ON DELETE CASCADE`; indice su `conversazioni(aggiornata_il)`.
  - `titolo::deriva_titolo(testo: &str) -> String`
  - `db::connetti(url: &str) -> Result<SqlitePool, sqlx::Error>` (pragma + `sqlx::migrate!("./migrations")`).
  - Struct in `modelli_dati.rs` (`Serialize`, `FromRow` dove sono righe): `Conversazione`, `ConversazioneSintesi { id, titolo, aggiornata_il, modello_id }`, `Messaggio` (colonne §6 + `passaggi: Vec<Passaggio>`, `fonti: Vec<Fonte>` con `#[sqlx(skip)]`), `Passaggio`, `Fonte`, `ConversazioneCompleta { #[serde(flatten)] conversazione: Conversazione, messaggi: Vec<Messaggio> }`, `ModificaConversazione { titolo: Option<String>, modello_id: Option<Option<String>>, livello_ragionamento: Option<Option<String>> }`, `MessaggioStorico { ruolo: String, contenuto: String, stato: String }`, `Turno { messaggio_utente_id, messaggio_assistente_id, titolo, modello_id: Option<String>, livello_ragionamento: Option<String> }`, `PassaggioDaSalvare { id, posizione: i64, tipo, stato, inizio_ms: i64, durata_ms: Option<i64>, testo: Option<String>, strumento_nome: Option<String>, strumento_invocazione_id: Option<String>, argomenti_json: Option<String>, esito_json: Option<String> }`, `FonteDati { documento, direttiva, sezione, pagina: Option<i64>, url, chunk_id }` (`Deserialize` + `Serialize`, campi tranne `documento` opzionali), `MetricheDati { ttft_ms, token_al_secondo: Option<f64>, token_generati, durata_ms }` (opzionali).
  - Funzioni in `db.rs` (tutte `async`, primo parametro `&SqlitePool`, ritorno `Result<_, sqlx::Error>`):
    `crea_conversazione(modello_id: Option<&str>, livello: Option<&str>) -> Conversazione` ·
    `ultimo_modello_usato() -> Option<(String, Option<String>)>` (conversazione con `aggiornata_il` più recente e `modello_id` non NULL) ·
    `elenca_conversazioni() -> Vec<ConversazioneSintesi>` (ordine `aggiornata_il DESC`) ·
    `leggi_conversazione(id) -> Option<ConversazioneCompleta>` (messaggi per `posizione`, passaggi e fonti per `posizione`) ·
    `aggiorna_conversazione(id, &ModificaConversazione) -> Option<Conversazione>` (titolo → `titolo_manuale = 1`; aggiorna `aggiornata_il`) ·
    `elimina_conversazione(id) -> bool` ·
    `inizia_turno(conversazione_id, testo) -> Turno` (una transazione: messaggio utente `completato`, messaggio assistente vuoto `in_corso` con modello/livello correnti, `aggiornata_il`, titolo derivato se primo messaggio e `titolo_manuale = 0`) ·
    `messaggi_per_cronologia(conversazione_id) -> Vec<MessaggioStorico>` ·
    `salva_passaggio(messaggio_id, &PassaggioDaSalvare)` · `salva_fonti(messaggio_id, &[FonteDati])` (posizioni progressive dopo le esistenti) ·
    `aggiorna_contenuto(messaggio_id, contenuto)` · `salva_metriche(messaggio_id, &MetricheDati)` ·
    `concludi_messaggio(messaggio_id, stato: &str, contenuto: &str, errore: Option<(&str, &str)>)` ·
    `segna_errore_immediato(messaggio_id, codice, messaggio)` (stato `errore` senza contenuto) ·
    `recupera_interrotti() -> u64` (messaggi `in_corso` → `errore`, codice `interrotto`, testo `Risposta interrotta dal riavvio del sistema`; passaggi `in_corso` → `errore`; ritorna i messaggi aggiornati).

- [ ] **Step 1: Test unitari del titolo** (in `src/titolo.rs`):
```rust
assert_eq!(deriva_titolo("  Ciao   mondo \n"), "Ciao mondo");
assert_eq!(deriva_titolo(""), "Nuova conversazione");
assert_eq!(deriva_titolo("   "), "Nuova conversazione");
let lungo = "Sono allergico alla frutta a guscio quale biscotto posso comprare oggi";
let t = deriva_titolo(lungo);
assert!(t.ends_with('…') && t.chars().count() <= 51 && !t.contains("  "));
assert_eq!(t, "Sono allergico alla frutta a guscio quale biscotto…");
// titolo_multibyte_non_va_in_panic (Review Focus 5)
let t = deriva_titolo(&"àèìòù🍪".repeat(20));
assert_eq!(t.chars().count(), 51); // 50 caratteri senza spazi + "…"
```
Regola: spazi normalizzati; se ≤ 50 caratteri (non byte) si restituisce così; altrimenti taglio all'ultimo spazio entro i primi 50 caratteri + `…`; senza spazi, taglio a 50 caratteri + `…`.
- [ ] **Step 2: Test DB che falliscono** in `tests/api_conversazioni.rs` (via funzioni `db::`):
  - `crea_e_leggi_conversazione`: dopo `crea_conversazione(None, None)` → `titolo == "Nuova conversazione"`, `leggi_conversazione` restituisce 0 messaggi.
  - `elenco_ordinato_per_attivita`: crea A, crea B, `inizia_turno(A, "ciao")` → elenco `[A, B]`.
  - `inizia_turno_imposta_titolo_e_modello`: conversazione con modello `"m1"`, livello `"medium"` → `Turno.titolo == "ciao"`, messaggio assistente `in_corso` con `modello_id == "m1"`; secondo turno non cambia il titolo; dopo `aggiorna_conversazione(titolo: "X")` un nuovo turno non lo sovrascrive.
  - `eliminazione_a_cascata`: turno + `salva_passaggio` + `salva_fonti`, poi `elimina_conversazione` → `SELECT COUNT(*)` su messaggi, passaggi, fonti = 0.
  - `recupera_interrotti_marca_errore` (Review Focus 4): dopo `inizia_turno`, `recupera_interrotti()` restituisce 1 e il messaggio ha `stato == "errore"`, `errore_messaggio == "Risposta interrotta dal riavvio del sistema"`.
  - `ultimo_modello_usato_restituisce_il_piu_recente`.
- [ ] **Step 3:** Run backend tests. Expected: FAIL (funzioni inesistenti).
- [ ] **Step 4: Implementare** migrazione, `db.rs`, `modelli_dati.rs`, `titolo.rs`; `stato_di_test` usa `db::connetti("sqlite://<tempdir>/test.db")`; `main.rs` chiama `db::connetti` e poi `recupera_interrotti` loggando il numero.
- [ ] **Step 5:** Run backend tests. Expected: tutti PASS.
- [ ] **Step 6: Commit** `feat(app): schema SQLite e accesso ai dati (UI-P01)`.
- [ ] **Step 7: Sosta di spiegazione** → `studio-database.md`: SQLite e file su volume, migrazioni, FK e cascata (perché `foreign_keys = ON`), transazioni (`inizia_turno`), perché niente macro `query!`, il caso del titolo multi-byte.

---

### Task 3: API delle conversazioni (traguardo del checkpoint 2026-12-03)

**Files:**
- Create: `src/api/conversazioni.rs`
- Modify: `src/api/mod.rs`, `src/app.rs`
- Test: `tests/api_conversazioni.rs`
- Studio: `docs/umani/studio-rust-backend.md` (sezione API)

**Interfaces:**
- Consumes: funzioni `db::` (Task 2), `ErroreApp`, `StatoApp`.
- Produces (design §7): `GET /api/conversazioni` → `[ConversazioneSintesi]`; `POST /api/conversazioni` corpo opzionale `{modello_id?, livello_ragionamento?}` → 201 `Conversazione` (senza modello nel corpo usa `ultimo_modello_usato`); `GET /api/conversazioni/{id}` → `ConversazioneCompleta` | 404; `PATCH /api/conversazioni/{id}` corpo `{titolo?, modello_id?, livello_ragionamento?}` → 200 | 404 | 422; `DELETE /api/conversazioni/{id}` → 204 | 404 | 409 se `generazione_attiva == Some(id)`.

- [ ] **Step 1: Test che falliscono** (via `comune::chiama`):
  - `post_crea_201_e_appare_in_elenco`.
  - `post_senza_modello_eredita_ultimo`: crea A con `{"modello_id":"m1","livello_ragionamento":"high"}`, poi `POST` vuoto → `modello_id == "m1"`, `livello_ragionamento == "high"`.
  - `get_inesistente_404` con `corpo["errore"]["codice"] == "non_trovato"`.
  - `patch_titolo_vuoto_422`: `{"titolo":"   "}` → 422 `non_valido`; `{"titolo": "x".repeat(101)}` → 422.
  - `patch_cambia_modello`: `{"modello_id":"m2","livello_ragionamento":null}` → modello `m2`, livello `null`.
  - `delete_204_poi_404`.
  - `delete_in_generazione_409`: impostare `*stato.generazione_attiva.lock().unwrap() = Some(id)` → 409 `conflitto`.
- [ ] **Step 2:** Run. Expected: FAIL (404 su tutte le rotte).
- [ ] **Step 3: Implementare** gli handler; validazione titolo: `trim()` non vuoto e ≤ 100 caratteri.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit** `feat(app): API conversazioni (UI-01, UI-02, UI-E02)`.
- [ ] **Step 6: Verifica checkpoint**: `cargo run --manifest-path app/backend/Cargo.toml` con `DATABASE_URL=sqlite://./tmp.db`, poi con `curl` creare, elencare, leggere, rinominare ed eliminare; riavviare il server e verificare che i dati restano. Riportare all'utente l'esito rispetto al checkpoint del 2026-12-03 (design C5).
- [ ] **Step 7: Sosta di spiegazione**: estrattori Axum (`Path`, `Json`, `State`), codici HTTP scelti e perché, `Option<Option<T>>` per distinguere "campo assente" da "campo null".

---

### Task 4: Contratto agente — tipi, parsing, traduzione, client

**Files:**
- Create: `src/agente.rs`, `src/eventi.rs`, `src/cronologia.rs`
- Modify: `docs/agenti/contratti/contratto-app-agente.md` (proposta v0.1), `src/api/salute.rs` (controllo reale dell'agente)
- Test: unit test in `src/agente.rs`, `src/cronologia.rs`
- Studio: `docs/umani/studio-streaming.md`

**Interfaces:**
- Produces — **formato dell'agente, proposta v0.1** (da scrivere nel contratto, stato `bozza`, come proposta per i compagni):
  - `GET {AGENTE_URL}/health` → 200.
  - `GET {AGENTE_URL}/models` → `{"modelli":[{"id","nome","caricato":bool,"supporta_strumenti":bool,"ragionamento":null|{"livelli":[..],"predefinito":".."}}]}`.
  - `POST {AGENTE_URL}/chat` corpo `{"versione":"0.1","modello":"..","livello_ragionamento":null|"..","messaggi":[{"ruolo":"utente"|"assistente","contenuto":".."}]}` → `text/event-stream` con eventi (nome SSE = tipo, `data` JSON, ogni `data` ha `ts_ms`): `fase {fase}`, `thinking_delta {testo}`, `text_delta {testo}`, `tool_start {invocazione_id, nome, argomenti}`, `tool_end {invocazione_id, nome, esito: "ok"|"errore"|"vuoto", risultato_sintesi?, errore?}`, `sources {fonti: [FonteDati]}`, `metrics {ttft_ms?, token_al_secondo?, token_generati?, durata_ms?}`, `error {codice, messaggio}`, `done {}`.
  - `agente::EventoAgente` enum con le varianti sopra + `Sconosciuto`; `agente::analizza_evento(nome: &str, dati: &str) -> Result<EventoAgente, String>`.
  - `agente::ModelloAgente` (`Serialize + Deserialize`, campi come sopra); `agente::elenco_modelli(http: &reqwest::Client, agente_url: &str) -> Result<Vec<ModelloAgente>, ErroreApp>`; `agente::salute(http, agente_url) -> bool` (timeout 2 s); `agente::avvia_chat(http, config: &Config, richiesta: &RichiestaChat) -> Result<impl Stream<Item = Result<EventoAgente, String>>, ErroreApp>` (usa `connect_timeout`; errori di connessione → `AgenteNonRaggiungibile`).
  - `agente::RichiestaChat { versione: String, modello: String, livello_ragionamento: Option<String>, messaggi: Vec<MessaggioAgente> }`, `cronologia::MessaggioAgente { ruolo: String, contenuto: String }`.
  - `cronologia::costruisci(storico: &[MessaggioStorico]) -> Vec<MessaggioAgente>`.
  - `eventi::EventoApp` enum, design §7.1: `Avvio { messaggio_utente_id, messaggio_assistente_id, titolo }`, `PassaggioInizio { passaggio_id, tipo, inizio_ms, strumento_nome: Option, argomenti: Option<Value> }`, `PassaggioDelta { passaggio_id, testo }`, `PassaggioFine { passaggio_id, stato, durata_ms, esito: Option<Value> }`, `TestoDelta { testo }`, `Fonti { fonti: Vec<FonteDati> }`, `Metriche { modello_id, livello_ragionamento, ttft_ms, token_al_secondo, token_generati, durata_ms }`, `Errore { codice, messaggio }`, `Fine { stato }`. Metodi: `nome(&self) -> &'static str` (`avvio`, `passaggio_inizio`, …, `fine`) e `dati_json(&self) -> String` (solo i campi, senza tag: `#[serde(untagged)]`). Enum `TipoPassaggio` (`caricamento_modello`, `lettura_prompt`, `ragionamento`, `strumento`, `scrittura`) e `StatoPassaggio` (`ok`, `errore`) serializzati in `snake_case`.
  - `agente::Traduttore::new(messaggio_id: &str, modello_id: &str, livello: Option<&str>)`; `traduci(&mut self, ev: EventoAgente) -> Vec<EventoApp>`; `interrompi(&mut self, codice: &str, messaggio: &str) -> Vec<EventoApp>`; `concluso(&self) -> bool`. `passaggio_id = format!("{messaggio_id}-p{posizione}")`, posizioni da 0.

- [ ] **Step 1: Test di `cronologia::costruisci`** (h = helper che crea `MessaggioStorico`):
```rust
// esclude assistente in errore e in_corso, unisce utenti consecutivi
let s = [h("utente","sono allergico alle noci","completato"), h("assistente","","errore"),
         h("utente","quale biscotto?","completato"), h("assistente","","in_corso")];
let c = costruisci(&s);
assert_eq!(c.len(), 1);
assert_eq!(c[0].contenuto, "sono allergico alle noci\n\nquale biscotto?");
```
più `alterna_normalmente` (utente/assistente/utente completati → 3 messaggi invariati).
- [ ] **Step 2: Test del `Traduttore`** (design §7.2), uno per regola, con eventi costruiti a mano e `ts_ms` espliciti:
  - `fase_chiude_la_precedente`: `fase lettura_prompt @100`, `fase ragionamento @300` → `[Inizio(p0 lettura_prompt, 100), Fine(p0 ok, 200), Inizio(p1 ragionamento, 300)]`.
  - `fase_strumento_ignorata` → `[]`.
  - `strumenti_paralleli`: `tool_start a`, `tool_start b`, `tool_end b`, `tool_end a` → due Inizio, poi Fine di p(b) e di p(a) accoppiati per id, la fase aperta resta aperta.
  - `thinking_senza_fase_apre_ragionamento` → `[Inizio(ragionamento), Delta]`.
  - `tool_end_errore_non_e_fatale`: `esito "errore"` → `Fine(stato errore)` e nessun `Errore`; `concluso() == false`.
  - `error_fatale`: con una fase e uno strumento aperti → due `Fine(errore)`, `Errore{codice,messaggio}`, `Fine{stato:"errore"}`; `concluso() == true`; eventi successivi → `[]`.
  - `done_chiude_e_completa`: fase aperta → `Fine(ok)`; strumento aperto → `Fine(errore)`; poi `Fine{stato:"completato"}`.
  - `tool_end_senza_start` → `[Inizio, Fine]`.
  - `metrics_diventa_metriche` con `modello_id` e livello del costruttore.
  - `interrompi_dopo_concluso_non_fa_nulla`.
  - `analizza_evento_sconosciuto` → `Sconosciuto`; JSON malformato → `Err`.
- [ ] **Step 3:** Run. Expected: FAIL.
- [ ] **Step 4: Implementare** `cronologia.rs`, `eventi.rs`, `agente.rs` (stream: `reqwest` `bytes_stream()` + `eventsource_stream::Eventsource`, ogni evento → `analizza_evento`). `/api/salute` usa `agente::salute`.
- [ ] **Step 5:** Run. Expected: PASS.
- [ ] **Step 6: Aggiornare il contratto**: in `contratto-app-agente.md` aggiungere la sezione "Proposta v0.1 (dall'app)" con il formato sopra, stato del file invariato (`bozza`); aggiornare `aggiornato`.
- [ ] **Step 7: Commit** `feat(app): contratto agente, traduzione eventi e cronologia (COM-10, UI-P02)`.
- [ ] **Step 8: Sosta di spiegazione** → `studio-streaming.md`: cos'è SSE, perché due schemi di eventi (agente vs app) e il traduttore in mezzo, `enum` + `match` in Rust, strumenti in parallelo, unione dei messaggi utente.

---

### Task 5: Agente finto (`mock_agente`)

**Files:**
- Create: `src/mock.rs`, `src/bin/mock_agente.rs`
- Modify: `tests/comune/mod.rs`
- Test: `src/mock.rs` (unit), uso nei test del Task 7

**Interfaces:**
- Consumes: formato v0.1 (Task 4).
- Produces:
  - `mock::router(ritardo_ms: u64) -> axum::Router` con `GET /health`, `GET /models`, `POST /chat` e l'endpoint di test `GET /ultima-richiesta` (ultimo corpo ricevuto su `/chat`, usato dal Task 6).
  - Modelli fissi: `m-completo` (caricato, strumenti, ragionamento `["low","medium","high"]`/`"medium"`), `m-semplice` (caricato, strumenti, ragionamento null), `m-lento` (non caricato, strumenti, ragionamento null), `m-senza-strumenti` (caricato, `supporta_strumenti: false`).
  - Scenari, scelti dall'ultimo messaggio utente: contiene `[errore]` → errore fatale dopo il primo strumento; `[silenzio]` → nessun evento dopo `fase lettura_prompt`, connessione tenuta aperta; `[tronca]` → chiude dopo un `text_delta` senza `done`; `[strumento-ko]` → uno strumento con `esito "errore"` e risposta completata; altrimenti **scenario normale**: (`fase caricamento_modello` solo per `m-lento`), `fase lettura_prompt`, `fase ragionamento` + 3 `thinking_delta`, `tool_start` ×2 paralleli (`cerca_prodotto`), `tool_end` ×2, `fase ragionamento` + 1 `thinking_delta`, `tool_start`/`tool_end` `verifica_allergeni`, `sources` (1 fonte con `documento`, `direttiva`, `sezione`, `pagina`), `fase scrittura` + `text_delta` che compongono un testo Markdown con una tabella, `metrics`, `done`. Ritardo `ritardo_ms` tra eventi.
  - Binario: porta da `MOCK_PORTA` (default 8000), ritardo da `MOCK_RITARDO_MS` (default 40).
  - `tests/comune/mod.rs`: `async fn avvia_mock() -> String` (porta 0 su `127.0.0.1`, ritardo 0, restituisce l'URL base).

- [ ] **Step 1: Test che fallisce**: `scenario_normale_termina_con_done` — chiamare `/chat` sul router con `tower::ServiceExt::oneshot`, leggere il corpo, verificare che l'ultimo evento sia `done`, che compaiano 3 `tool_start` e che ogni `invocazione_id` di `tool_start` abbia un `tool_end`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3: Implementare** `mock.rs` (stream con `async_stream` o `futures::stream::unfold` + `tokio::time::sleep`) e il binario.
- [ ] **Step 4:** Run. Expected: PASS. Run manuale: `cargo run --manifest-path app/backend/Cargo.toml --bin mock_agente` e `curl -N -X POST localhost:8000/chat -d '{...}'` mostra eventi progressivi.
- [ ] **Step 5: Commit** `feat(app): agente finto per sviluppo e test`.
- [ ] **Step 6: Sosta di spiegazione** (`studio-streaming.md`): a cosa serve l'agente finto, come gli scenari dimostrano TC-05 e UI-P03 senza LM Studio.

---

### Task 6: Generazione — slot globale, task in background, Registratore

**Files:**
- Create: `src/generazione.rs`
- Test: `tests/generazione.rs`

**Interfaces:**
- Consumes: `db::*` (Task 2), `agente::{avvia_chat, Traduttore, RichiestaChat}`, `cronologia::costruisci`, `eventi::EventoApp` (Task 4), `comune::avvia_mock` (Task 5).
- Produces:
  - `generazione::GuardiaSlot` — creata da `generazione::occupa_slot(stato: &StatoApp, conversazione_id: &str) -> Result<GuardiaSlot, ErroreApp>` (`Conflitto` se lo slot è occupato); `impl Drop` rimette `None` (vale anche in caso di panic del task).
  - `generazione::avvia(stato: StatoApp, conversazione_id: String, testo: String) -> Result<tokio::sync::mpsc::Receiver<EventoApp>, ErroreApp>`: valida (404 conversazione, 422 testo vuoto dopo `trim`), occupa lo slot, `db::inizia_turno`, invia `Avvio` sul canale, fa `tokio::spawn` del task che **possiede la guardia**, restituisce il ricevitore (capacità 256).
  - Comportamento del task (design §8): senza `modello_id` → `segna_errore_immediato(nessun_modello)` + `Errore` + `Fine`; altrimenti `avvia_chat` con `cronologia::costruisci(messaggi_per_cronologia(..))` escluso il turno corrente; cicla sugli eventi con `tokio::time::timeout` (primo evento: `timeout_primo_evento`; successivi: `timeout_inattivita`; scadenza globale `timeout_totale`); scaduto → `Traduttore::interrompi("timeout_agente", ...)`; stream finito senza conclusione → `interrompi("stream_interrotto", ...)`; errore di connessione → `interrompi("agente_non_raggiungibile", ...)`. Ogni `EventoApp` va prima al `Registratore` e poi sul canale; un errore di invio (browser disconnesso) viene **ignorato**.
  - `generazione::Registratore::new(db: SqlitePool, messaggio_id: String)`; `async fn applica(&mut self, ev: &EventoApp) -> Result<(), sqlx::Error>`: accumula testo risposta e testo dei passaggi di ragionamento in memoria; a `PassaggioFine` → `db::salva_passaggio` (con il testo accumulato, argomenti dall'`Inizio`) + `db::aggiorna_contenuto` del parziale; `Fonti` → `salva_fonti`; `Metriche` → `salva_metriche`; `Errore` → memorizza; `Fine` → `concludi_messaggio`.

- [ ] **Step 1: Test che falliscono** in `tests/generazione.rs` (stato di test con `AGENTE_URL` del mock; conversazione con modello `m-completo`; helper `raccogli(rx) -> Vec<EventoApp>` fino a `Fine`):
  - `scenario_normale_salva_tutto`: eventi terminano con `Fine{completato}`; nel DB il messaggio assistente è `completato`, `contenuto` contiene `|` (tabella), ha 1 fonte, metriche valorizzate, passaggi in ordine con tipi `[lettura_prompt, ragionamento, strumento, strumento, ragionamento, strumento, scrittura]`, il primo ragionamento ha `testo` non vuoto; slot di nuovo `None`.
  - `secondo_invio_durante_generazione_409`: con ritardo del mock > 0 (avviare un mock dedicato con `ritardo_ms = 50`), due `avvia` di fila → il secondo `Err(Conflitto)`, anche su un'altra conversazione.
  - `nessun_modello_errore_in_conversazione` (Review Focus 1): conversazione senza modello → eventi `[Avvio, Errore{codice:"nessun_modello"}, Fine{errore}]`; messaggio `errore` con il testo esatto dei Global Constraints; slot liberato.
  - `agente_spento_errore_e_slot_liberato` (Review Focus 1): `AGENTE_URL = http://127.0.0.1:9` → `Errore{agente_non_raggiungibile}`, `Fine{errore}`; un secondo `avvia` subito dopo **non** è `Conflitto`.
  - `disconnessione_browser_risposta_salvata` (Review Focus 2): `avvia` e `drop(rx)` subito; attendere (polling sul DB ogni 20 ms, max 3 s) → messaggio `completato` con contenuto e passaggi.
  - `silenzio_agente_timeout` (Review Focus 3): messaggio `[silenzio]` → `Errore{timeout_agente}`; passaggio `lettura_prompt` salvato con `stato errore`.
  - `stream_troncato_errore` (Review Focus 3): `[tronca]` → `Errore{stream_interrotto}`, contenuto parziale salvato.
  - `strumento_ko_risposta_completata`: `[strumento-ko]` → `Fine{completato}`, un passaggio `strumento` con `stato errore`.
  - `cronologia_inviata_senza_errori`: un turno `[errore]`, poi un nuovo messaggio normale; `GET {mock}/ultima-richiesta` (endpoint di test del mock che restituisce l'ultimo corpo ricevuto su `/chat`) → `messaggi` contiene **un solo** messaggio `utente`, con i due testi uniti da `"\n\n"`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3: Implementare** `generazione.rs`.
- [ ] **Step 4:** Run. Expected: PASS (tutti i test del crate).
- [ ] **Step 5: Commit** `feat(app): generazione in background con salvataggio incrementale (UI-P02, UI-P03, UI-E01)`.
- [ ] **Step 6: Sosta di spiegazione** (`studio-streaming.md`): `tokio::spawn`, canali `mpsc`, perché il task continua se il browser se ne va, `Drop` come garanzia di rilascio dello slot, i quattro timeout.

---

### Task 7: Endpoint di streaming, elenco modelli, salute completa

**Files:**
- Create: `src/api/messaggi.rs`, `src/api/modelli.rs`
- Modify: `src/api/mod.rs`, `src/api/salute.rs`, `src/app.rs`
- Test: `tests/generazione.rs`

**Interfaces:**
- Consumes: `generazione::avvia`, `agente::elenco_modelli`, `agente::salute`.
- Produces: `POST /api/conversazioni/{id}/messaggi` corpo `{"testo": ".."}` → `200 text/event-stream` (`axum::response::sse::Sse` su `ReceiverStream`, ogni `EventoApp` → `Event::default().event(ev.nome()).data(ev.dati_json())`, keep-alive 15 s) | 404 | 409 | 422 come JSON di errore **prima** di aprire lo stream; `GET /api/modelli` → `[ModelloAgente]` | 502 `agente_non_raggiungibile`; `GET /api/salute` con `agente` reale e `generazione_attiva`.

- [ ] **Step 1: Test che falliscono**:
  - `post_messaggio_stream_sse`: via `comune::chiama_stream` (nuovo helper che restituisce stato, `content-type` e corpo testuale) → 200, `content-type` inizia con `text/event-stream`, il corpo contiene `event: avvio` all'inizio e `event: fine` alla fine.
  - `post_messaggio_vuoto_422`, `post_messaggio_conversazione_inesistente_404`.
  - `modelli_proxy`: 4 modelli dal mock, `m-senza-strumenti` con `supporta_strumenti == false`.
  - `modelli_agente_spento_502`.
  - `salute_con_agente_ok`: con il mock → `agente == "ok"`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3: Implementare** gli handler.
- [ ] **Step 4:** Run. Expected: PASS. Verifica manuale: backend + mock avviati, `curl -N -X POST localhost:8080/api/conversazioni/<id>/messaggi -H "content-type: application/json" -d '{"testo":"ciao"}'` mostra gli eventi arrivare progressivamente.
- [ ] **Step 5: Commit** `feat(app): streaming SSE verso il browser e proxy modelli`.
- [ ] **Step 6: Sosta di spiegazione** (`studio-streaming.md`): come Axum trasforma un canale in una risposta SSE; perché gli errori di validazione sono JSON e non eventi.

---

### Task 8: Frontend — base, API client, lettore SSE, barra laterale

**Files:**
- Create: `app/frontend/` (Vite React TS), `src/api/tipi.ts`, `src/api/client.ts`, `src/api/sse.ts`, `src/api/sse.test.ts`, `src/componenti/BarraLaterale.tsx`, `src/componenti/VoceConversazione.tsx`, `src/App.tsx`, `src/stili.css`
- Studio: `docs/umani/studio-frontend.md`

**Interfaces:**
- Consumes: API §7 (Task 3, 7).
- Produces:
  - `tipi.ts`: tipi speculari a `ConversazioneSintesi`, `Conversazione`, `ConversazioneCompleta`, `Messaggio`, `Passaggio`, `Fonte`, `ModelloAgente`, `Salute`, ed `EventoStream` = unione discriminata `{ tipo: "avvio" | "passaggio_inizio" | … | "fine", dati: … }` con i campi di design §7.1.
  - `client.ts`: `salute()`, `elencoConversazioni()`, `creaConversazione(corpo?)`, `leggiConversazione(id)`, `modificaConversazione(id, corpo)`, `eliminaConversazione(id)`, `elencoModelli()`, `inviaMessaggio(id, testo, suEvento: (e: EventoStream) => void, segnale: AbortSignal): Promise<void>` (errore HTTP → `ErroreApi { stato, codice, messaggio }`).
  - `sse.ts`: `class LettoreSse { aggiungi(pezzo: string): { evento: string; dati: string }[] }` — accumula testo, separa gli eventi su riga vuota (`\n\n`, anche `\r\n\r\n`), ignora righe di commento (`:` keep-alive), unisce più righe `data:`.
  - `vite.config.ts`: proxy `/api` → `http://localhost:8080` in sviluppo.
- [ ] **Step 1: Test `sse.test.ts`** che falliscono:
```ts
const l = new LettoreSse();
expect(l.aggiungi("event: testo_delta\ndata: {\"te")).toEqual([]);
expect(l.aggiungi("sto\":\"ciao\"}\n\n")).toEqual([{ evento: "testo_delta", dati: '{"testo":"ciao"}' }]);
expect(l.aggiungi(": keep-alive\n\n")).toEqual([]);
expect(l.aggiungi("event: fine\r\ndata: {\"stato\":\"completato\"}\r\n\r\n")).toHaveLength(1);
```
- [ ] **Step 2:** Run frontend tests. Expected: FAIL.
- [ ] **Step 3: Implementare** progetto Vite, tipi, client, lettore SSE; layout a due colonne; `BarraLaterale` con pulsante "Nuova conversazione" (UI-01), elenco dalla più recente con voce aperta evidenziata (UI-02), menu Rinomina (prompt inline, validazione come il backend) ed Elimina (con `window.confirm`; se era aperta, area destra vuota).
- [ ] **Step 4:** Run frontend tests. Expected: PASS. Verifica manuale con `npm --prefix app/frontend run dev` + backend: creare, selezionare, rinominare, eliminare.
- [ ] **Step 5: Commit** `feat(app): frontend base e barra laterale (UI-01, UI-02, UI-E02)`.
- [ ] **Step 6: Sosta di spiegazione** → `studio-frontend.md`: componenti React, stato, `fetch`, perché un lettore SSE scritto a mano invece di `EventSource`.

---

### Task 9: Frontend — conversazione, streaming, lista passaggi, fonti, metriche

**Files:**
- Create: `src/stato/messaggi.ts`, `src/stato/messaggi.test.ts`, `src/stato/formato.ts`, `src/stato/formato.test.ts`, `src/componenti/VistaChat.tsx`, `MessaggioUtente.tsx`, `MessaggioAssistente.tsx`, `ListaPassaggi.tsx`, `Fonti.tsx`, `Metriche.tsx`, `CampoMessaggio.tsx`, `src/componenti/MessaggioAssistente.test.tsx`, `src/componenti/CampoMessaggio.test.tsx`
- Modify: `src/App.tsx`

**Interfaces:**
- Consumes: `client.ts`, `EventoStream` (Task 8).
- Produces:
  - `messaggi.ts`: `type MessaggioVista` (= `Messaggio` del backend + per ogni passaggio `espanso: boolean`); `applicaEvento(m: MessaggioVista, e: EventoStream): MessaggioVista` (puro).
  - `formato.ts`: `formattaDurata(ms: number): string` (`"0,05 s"`, `"18,2 s"`, `"1 min 05 s"`; virgola decimale; < 1 s → due decimali, < 60 s → un decimale); `rigaRiassunto(passaggi): string` → `"9 passaggi · 4 strumenti · 18,2 s"` (durata = somma delle durate; singolare `"1 passaggio"`, `"1 strumento"`).
  - Stato globale in `App` (`useReducer`): conversazioni, selezionata, `generazioneAttiva: string | null` (inizializzata da `/api/salute`), modelli, `agenteRaggiungibile`.
- [ ] **Step 1: Test che falliscono**:
  - `messaggi.test.ts`: `passaggio_inizio` di tipo `ragionamento` aggiunge un passaggio `in_corso` con `espanso: true`; `passaggio_delta` accoda al passaggio con quel `passaggio_id`; `passaggio_fine` lo chiude con `espanso: false` e durata; due strumenti aperti insieme si chiudono indipendentemente; `testo_delta` accoda al contenuto; `errore` imposta `errore_codice`/`errore_messaggio`; `fine {stato:"errore"}` → `stato: "errore"`; evento sconosciuto → oggetto invariato.
  - `formato.test.ts`: i valori d'esempio sopra.
  - `MessaggioAssistente.test.tsx`: contenuto `"| a | b |\n|---|---|\n| 1 | 2 |"` → esiste un elemento `table`; contenuto `"<script>alert(1)</script>"` → nessun elemento `script` nel DOM e il testo è visibile come testo; un link Markdown ha `target="_blank"` e `rel="noopener noreferrer"`; messaggio completato → riga riassuntiva visibile e lista chiusa; click sulla riga → lista aperta; click su un passaggio strumento → argomenti ed esito visibili.
  - `CampoMessaggio.test.tsx`: Invio chiama `onInvia` con il testo e svuota il campo; Maiusc+Invio inserisce un a capo e non invia; con `disabilitato` il pulsante è disabilitato e Invio non invia; testo solo spazi → non invia.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3: Implementare**: messaggi utente a destra e colorati, assistente a sinistra (UI-03); `MessaggioAssistente` nell'ordine lista passaggi → Markdown (`react-markdown` + `remark-gfm`, componente `a` personalizzato) → `Fonti` (documento, direttiva/sezione, pagina, link; UI-05) → `Metriche` (modello, livello, primo token, tok/s, durata) → riquadro errore; durante lo streaming la lista è aperta, il passaggio di ragionamento in corso è espanso e scorre (ADR-006); invio: messaggio utente mostrato subito, poi `inviaMessaggio` con `AbortController`; `generazioneAttiva` globale; cambio conversazione durante lo stream → `abort()` (il backend prosegue); errore di rete durante lo stream → testo `Connessione interrotta` e modalità polling; riapertura con messaggio `in_corso` → testo `Risposta in corso…` e ricarica ogni 2 s finché lo stato cambia; altre conversazioni durante una generazione → campo disabilitato con `Risposta in corso in un'altra conversazione`; indicatore di attesa visibile durante la generazione (UI-04).
- [ ] **Step 4:** Run. Expected: PASS. Verifica manuale con mock: scenario normale (lista che si allunga, ragionamento che scorre e si chiude, tabella, fonte, metriche), `[errore]`, `[silenzio]`, `[strumento-ko]`, chiusura della scheda a metà e riapertura.
- [ ] **Step 5: Commit** `feat(app): conversazione in streaming con lista passaggi (UI-03..UI-07, ADR-006)`.
- [ ] **Step 6: Sosta di spiegazione** (`studio-frontend.md`): reducer puro e perché è testabile, come il frontend segue gli eventi, Markdown sicuro.

---

### Task 10: Frontend — selettori di modello e ragionamento

**Files:**
- Create: `src/componenti/Intestazione.tsx`, `SelettoreModello.tsx`, `SelettoreRagionamento.tsx`, `src/componenti/SelettoreModello.test.tsx`
- Modify: `src/App.tsx`, `src/componenti/VistaChat.tsx`

**Interfaces:**
- Consumes: `elencoModelli`, `modificaConversazione` (Task 8), stato globale (Task 9).
- Produces: `SelettoreModello({ modelli, selezionato, agenteRaggiungibile, onCambia })`, `SelettoreRagionamento({ ragionamento, valore, onCambia })` (non renderizzato se `ragionamento` è `null`).
- [ ] **Step 1: Test che falliscono** (`SelettoreModello.test.tsx`):
  - modello con `supporta_strumenti: false` → elemento con `aria-disabled="true"`; click → compare il testo esatto `Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida.` e `onCambia` **non** è chiamato; lo stesso con tasto Invio e con Spazio sull'elemento a fuoco.
  - modello `caricato: false` → testo `non in memoria: la prima risposta sarà più lenta`.
  - `selezionato` non presente in `modelli` (elenco ottenuto) → testo `modello non più disponibile`.
  - `agenteRaggiungibile: false` → testo `Agente non raggiungibile` e nessuna opzione selezionabile.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3: Implementare** i selettori; cambio → `PATCH` immediato; un modello con ragionamento appena scelto imposta il livello `predefinito`; invio bloccato **solo** se l'elenco è stato ottenuto e il modello della conversazione non c'è (design §9); elenco modelli ricaricato all'avvio e a ogni cambio di conversazione.
- [ ] **Step 4:** Run. Expected: PASS. Verifica manuale con i 4 modelli del mock.
- [ ] **Step 5: Commit** `feat(app): selettori di modello e ragionamento (ADR-004)`.
- [ ] **Step 6: Sosta di spiegazione** (`studio-frontend.md`): `aria-disabled` vs `disabled`, accessibilità da tastiera.

---

### Task 11: Docker, compose, configurazione, verifica finale

**Files:**
- Create: `app/Dockerfile`, `docker-compose.yml`, `docker-compose.mock.yml`, `.env.example`, `app/.dockerignore`
- Modify: `src/app.rs` (file statici), `README.md` (sezione Applicazione: avvio, variabili, formato API/eventi con rimando ai documenti)
- Studio: `docs/umani/studio-docker.md`

**Interfaces:**
- Consumes: tutto.
- Produces: `app::router` serve `config.cartella_statica` con `tower_http::services::ServeDir` e fallback su `index.html` per i percorsi non `/api`; immagine con `/app/backend` (server), `/app/mock_agente`, `/app/static`; servizio `app` (porta `8080:8080`, volume `app-data:/data`, `env_file` opzionale, nessun `depends_on` bloccante); override mock: servizio `mock-agente` (stessa immagine, `command: /app/mock_agente`, `MOCK_PORTA=8000`) e `AGENTE_URL=http://mock-agente:8000` per `app`. Servizi `agente`, `mcp-*`, `vectordb` presenti come blocchi commentati con rimando a DA-12/DA-13.
- [ ] **Step 1: Test che fallisce**: `statici_con_fallback` — con una cartella temporanea contenente `index.html`, `GET /qualsiasi/percorso` → 200 con il contenuto di `index.html`; `GET /api/inesistente` → 404 JSON.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3: Implementare** il servizio statico, `Dockerfile` multi-stage (node → `npm ci && npm run build`; rust → build release con cache delle dipendenze, es. `cargo-chef`; runtime `debian:bookworm-slim` con `ca-certificates`), compose, override, `.env.example` con le variabili dei Global Constraints.
- [ ] **Step 4:** Run backend tests. Expected: PASS.
- [ ] **Step 5: Verifica CONS-06** (riportare l'esito all'utente):
  - (a) `docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build` → `http://localhost:8080` mostra l'app; scenario normale funziona.
  - (b) creare due conversazioni, `docker compose down` (senza `-v`) e `up` → entrambe presenti e separate (CONS-06b).
  - (c) `docker compose up` **senza** override (agente inesistente) → app avviata, `Agente non raggiungibile`, invio di un messaggio → errore nella conversazione, interfaccia usabile (CONS-06c).
- [ ] **Step 6: Commit** `feat(app): Docker multi-stage e compose (COM-08, CONS-06)`.
- [ ] **Step 7: Sosta di spiegazione** → `studio-docker.md`: build multi-stage, volumi, `host.docker.internal`, override del compose, come rifare le verifiche CONS-06 alla lavagna.

---

## Nota per l'esecutore: Rust non installato

Al 2026-11-24 `cargo` non è presente su questa macchina (Node 24, Docker 29 e Git 2.56 sì). Prima del Task 1 l'utente deve scegliere e autorizzare una delle due strade:
- **rustup locale** (consigliato per lo sviluppo e per imparare): installazione da https://rustup.rs; su Windows la toolchain predefinita `msvc` richiede i "Build Tools di Visual Studio" con il carico di lavoro C++.
- **solo Docker**: test ed esecuzione dentro `rust:1-bookworm` con volumi per la cache di cargo; più lento e meno comodo per l'editor.
