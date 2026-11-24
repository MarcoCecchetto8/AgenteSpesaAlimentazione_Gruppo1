---
tags: [studio, rust, backend, umani]
stato: bozza
aggiornato: 2026-11-24
---

# Studio: il backend Rust (tappa 1)

Questa pagina spiega il codice della tappa 1 (`app/backend/`): lo scheletro del server, la configurazione, gli errori e la rotta `GET /api/salute`. Il *perché* dello stack è in [[adr-001-stack-applicazione]] e nel [[2026-11-24-applicazione-design]]; i termini nuovi sono nel [[glossario]].

> Nota sul nostro PC Windows: `cargo` qui **non gira direttamente**, perché Smart App Control di Windows blocca i programmi non firmati che Cargo compila ed esegue durante la build (gli "script di build" delle dipendenze). Per questo compiliamo e testiamo dentro **WSL** (un Linux dentro Windows), che non ha quel blocco. Il comando è in `app/AGENTS.md`. Il codice non cambia: è lo stesso Rust.

## 1. Cargo e crate

- **Cargo** è il gestore del progetto Rust: scarica le dipendenze, compila, lancia i test.
- Un **crate** è un'unità di compilazione: una *libreria* (`src/lib.rs`) o un *eseguibile* (`src/main.rs`).
- `Cargo.toml` elenca nome, edizione e dipendenze. Il nostro pacchetto si chiama `app`, quindi la libreria si chiama `app` e i test scrivono `app::router(...)`.
- Perché libreria **e** eseguibile? I test di integrazione (cartella `tests/`) possono usare solo una libreria. Quindi tutta la logica sta in `lib.rs`, e `main.rs` è sottile: legge la configurazione, crea lo stato, avvia il server.
- Il file `lib.rs` elenca i moduli (`pub mod config;` ...): un **modulo** è un file `.rs` del crate. `pub` significa "visibile da fuori".
- `reqwest` è dichiarato senza TLS (`default-features = false`): l'agente si raggiunge in `http` semplice dentro Docker Compose, quindi non serve OpenSSL.

**Alla lavagna:** "La logica è in una libreria così posso testarla; il main è solo l'avvio."

## 2. `async` e Tokio

```rust
#[tokio::main]
async fn main() { ... }
```

- Una funzione `async` non esegue subito: restituisce un *futuro*, cioè "un lavoro da fare". Con `.await` si dice "aspetta il risultato, e intanto lascia lavorare gli altri".
- Rust non ha un esecutore incluso: **Tokio** è il motore che porta avanti i futuri. `#[tokio::main]` avvia Tokio e gli dà il nostro `main`.
- Perché serve? Il server gestisce molte richieste contemporanee (e, più avanti, risposte in streaming) con pochi thread: mentre una aspetta il DB o l'agente, le altre procedono.

**Alla lavagna:** "`await` non blocca il thread: sospende solo questo compito."

## 3. Axum: router, handler, stato condiviso

```rust
Router::new()
    .route("/api/salute", get(api::salute::salute))
    .with_state(stato)
```

- Il **router** associa metodo + percorso a un **handler** (una funzione `async`).
- L'handler dichiara cosa vuole ricevere tramite i suoi parametri (*estrattori*): `State(stato): State<StatoApp>` significa "dammi lo stato condiviso".
- Lo **stato condiviso** (`StatoApp` in `stato.rs`) contiene pool del DB, configurazione, client HTTP e l'id della generazione attiva. Axum ne clona una copia a ogni richiesta, quindi i campi sono pensati per essere economici da clonare: `SqlitePool` e `reqwest::Client` lo sono già, `Arc<...>` condivide un unico valore tra le copie.
- `Arc<Mutex<Option<String>>>`: `Arc` = proprietà condivisa; `Mutex` = una sola richiesta alla volta può modificarlo; `Option` = "c'è una generazione attiva oppure no".
- L'handler restituisce `Json<Value>`: Axum lo trasforma in risposta `200` con corpo JSON.

**Alla lavagna:** "Il router smista le richieste; lo stato è la cassetta degli attrezzi che ogni handler riceve."

## 4. `Result` e `?`

`Result<T, E>` vale `Ok(valore)` oppure `Err(errore)`: Rust non ha eccezioni, l'errore è parte del tipo. In `config.rs`:

```rust
let porta = numero("APP_PORTA", 8080)?;
```

Il `?` significa: "se è `Ok`, prendi il valore; se è `Err`, esci subito dalla funzione restituendo quell'errore". È la scorciatoia di un `match` lungo. Se una variabile non è un numero, `Config::da_env()` restituisce `Err("APP_PORTA deve essere un numero ...")` e `main` stampa il messaggio ed esce. Questo vale solo per gli errori di configurazione: gli altri passaggi dell'avvio (aprire il database, aprire la porta) usano `expect`/`unwrap`, che invece **fanno andare in panic** il programma, cioè lo fanno terminare di colpo. È voluto (*fail fast*, "fallisci subito"): all'avvio, se manca il database o la porta è occupata, l'app non può fare nulla di utile, quindi è meglio che si fermi subito con un messaggio chiaro (e Docker la riavvierà o ce lo mostrerà nei log) piuttosto che andare avanti rotta. Dentro gli handler, invece, `unwrap` non si usa: lì un errore deve diventare una risposta HTTP, non spegnere il server.

Lo stesso schema vale per gli handler: restituiranno `Result<Json<...>, ErroreApp>` e useranno `?` sulle query al DB.

**Alla lavagna:** "`?` = se va male, propaga l'errore a chi mi ha chiamato."

## 5. Come `ErroreApp` diventa una risposta HTTP

`errori.rs` definisce un `enum` con le cinque famiglie di errore:

| Variante | HTTP | `codice` nel JSON |
|---|---|---|
| `NonTrovato` | 404 | `non_trovato` |
| `Conflitto` | 409 | `conflitto` |
| `NonValido` | 422 | `non_valido` |
| `AgenteNonRaggiungibile` | 502 | `agente_non_raggiungibile` |
| `Interno` | 500 | `interno` |

Due **trait** (interfacce) rendono tutto automatico:

1. `impl IntoResponse for ErroreApp`: dice ad Axum come trasformare l'errore in risposta. Un `match` sceglie stato e codice, poi costruisce `{"errore": {"codice": ..., "messaggio": ...}}`.
2. `impl From<sqlx::Error> for ErroreApp`: il `?` converte da solo un errore del database in `Interno`. Così nell'handler basta scrivere `query(...).fetch_all(&db).await?`.

Un handler che restituisce `Err(ErroreApp::NonTrovato("...".into()))` produce quindi un `404` con il JSON giusto, senza codice ripetuto.

**Alla lavagna:** "Un solo punto decide come ogni errore appare al client: tutti gli handler usano lo stesso formato."

## Vedi anche
- [[_umani-indice]]
