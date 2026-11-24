---
tags: [studio, streaming, sse, rust, umani]
stato: bozza
aggiornato: 2026-11-24
---

# Studio: lo streaming e il traduttore di eventi (tappa 4)

Questa pagina spiega il codice della tappa 4: `app/backend/src/agente.rs`, `eventi.rs` e `cronologia.rs`. Le regole precise stanno in [[contratto-app-agente]] e nel [[2026-11-24-applicazione-design]] (§7 e §8); qui ci sono i *perché*. Per le basi di Rust vedi [[studio-rust-backend]], per i termini [[glossario]]. Le tappe 5-7 aggiungeranno qui altre sezioni (il flusso completo di una generazione).

## 1. Cos'è SSE (Server-Sent Events)

Una risposta HTTP normale arriva tutta insieme. Con **SSE** il server tiene la connessione aperta e manda la risposta *a pezzi*, man mano che ci sono. Il modello scrive parola per parola: l'utente vede il testo comparire, invece di aspettare 20 secondi davanti a una pagina vuota.

Il formato è testo semplice. Ogni evento ha un nome e dei dati, separati da una riga vuota:

```
event: text_delta
data: {"testo": "Ciao", "ts_ms": 1732440000123}

event: done
data: {}

```

In Rust usiamo la libreria `eventsource-stream`, che legge i byte della risposta e ci restituisce già gli eventi (`ev.event` = nome, `ev.data` = testo JSON):

```rust
let flusso = risposta.bytes_stream().eventsource().map(|evento| match evento {
    Ok(ev) => analizza_evento(&ev.event, &ev.data),
    Err(e) => Err(format!("errore nello stream dell'agente: {e}")),
});
```

**Alla lavagna:** "SSE è HTTP con la connessione lasciata aperta: il server manda eventi `nome + dati` separati da una riga vuota. Lo usiamo due volte: agente -> backend e backend -> browser."

## 2. Perché due schemi di eventi (agente vs app)

Ci sono **due** stream, con due formati diversi:

```
agente (Python)  --eventi dell'agente-->  backend Rust  --eventi dell'app-->  browser
                    fase, tool_start,         |              passaggio_inizio,
                    text_delta, done...       |              testo_delta, fine...
                                        [Traduttore]
```

- Gli **eventi dell'agente** (`EventoAgente`, in `agente.rs`) sono il formato concordato con il collega che fa l'agente.
- Gli **eventi dell'app** (`EventoApp`, in `eventi.rs`) sono il formato che capisce il nostro frontend e che usiamo per scrivere nel database.

Il **traduttore** (`Traduttore`) sta in mezzo. Il vantaggio: se il collega cambia il formato (o passiamo da un agente all'altro), si modifica **solo `agente.rs`**; il resto dell'app e il frontend non si accorgono di nulla. È la regola "il formato dell'agente è noto solo a `agente.rs`". Vedi anche [[adr-008-relay-streaming]] e [[adr-006-lista-passaggi]] (cosa sono i "passaggi").

**Alla lavagna:** "Il traduttore isola il resto dell'app dal formato dell'agente: un cambio di contratto tocca un file solo."

## 3. `enum` e `match`: il cuore del codice

In Rust un `enum` può avere **dati diversi per ogni variante**. Un evento dell'agente è esattamente questo:

```rust
pub enum EventoAgente {
    Fase { fase: String, ts_ms: i64 },
    TextDelta { testo: String, ts_ms: i64 },
    ToolStart { invocazione_id: String, nome: String, argomenti: Value, ts_ms: i64 },
    Done { ts_ms: i64 },
    Sconosciuto, // un tipo che non conosciamo
    // ...
}
```

Con `match` si gestisce ogni variante, e il compilatore **obbliga a non dimenticarne nessuna**:

```rust
match ev {
    EventoAgente::TextDelta { testo, .. } => vec![EventoApp::TestoDelta { testo }],
    EventoAgente::Done { ts_ms } => { /* chiudi tutto, poi Fine */ }
    EventoAgente::Sconosciuto => Vec::new(),
    // ...
}
```

Il `..` significa "gli altri campi non mi servono". Un evento sconosciuto produce una lista vuota: così un agente più nuovo non rompe l'app.

**Parsing con serde.** `analizza_evento(nome, dati)` aggiunge il nome dell'evento al JSON come campo `tipo` e lascia scegliere la variante a serde (`#[serde(tag = "tipo")]`). Se il JSON è rotto restituisce `Err(String)`; se il tipo non esiste, `Sconosciuto`.

Lato app, `EventoApp` usa `#[serde(untagged)]`: nel JSON compaiono **solo i campi**, senza il nome della variante, perché il nome va nella riga `event:` dell'SSE (metodo `nome()`).

**Alla lavagna:** "L'enum con dati per variante rappresenta 'uno tra questi eventi'; il match mi obbliga a gestirli tutti."

## 4. Passaggi e strumenti in parallelo

L'interfaccia mostra una lista di **passaggi** (lettura del prompt, ragionamento, strumenti, scrittura). Le regole (design §7.2) sono:

- Le **fasi** (`lettura_prompt`, `ragionamento`, ...) sono **una alla volta**: una nuova fase chiude la precedente.
- Gli **strumenti** possono essere **più d'uno aperti insieme** (l'agente può chiamare `verifica_allergeni` due volte in parallelo). Si accoppiano per `invocazione_id`: `tool_end` chiude lo strumento con lo stesso id.

Nel traduttore questo si traduce in due campi diversi:

```rust
fase_aperta: Option<FaseAperta>,            // al massimo una
strumenti_aperti: Vec<StrumentoAperto>,     // anche molte
```

La chiusura di uno strumento cerca l'id nel vettore:

```rust
let posizione = self.strumenti_aperti.iter()
    .position(|s| s.invocazione_id == invocazione_id);
```

Un `tool_end` con esito `errore` **non** è un errore del turno: chiude quel passaggio con stato `errore` e la risposta può continuare (l'agente si riprende). Solo l'evento `error` è fatale: chiude tutto, emette `errore` + `fine(errore)` e il traduttore diventa `concluso()`.

**Alla lavagna:** "Le fasi sono un `Option` (una sola), gli strumenti un `Vec` (molti insieme, accoppiati per id)."

### Esempio svolto

Eventi dell'agente (tempi in ms), con `messaggio_id = "m"`. Gli id dei passaggi sono `m-p0`, `m-p1`, ... (abbreviati qui in `p0`, `p1`):

| # | Evento dell'agente | Eventi dell'app emessi |
|---|---|---|
| 1 | `fase lettura_prompt @100` | `passaggio_inizio p0 lettura_prompt (100)` |
| 2 | `fase ragionamento @300` | `passaggio_fine p0 ok (200 ms)`, `passaggio_inizio p1 ragionamento (300)` |
| 3 | `thinking_delta "devo controllare"` | `passaggio_delta p1 "devo controllare"` |
| 4 | `tool_start a verifica_allergeni @400` | `passaggio_inizio p2 strumento (400)` |
| 5 | `tool_start b verifica_allergeni @420` | `passaggio_inizio p3 strumento (420)` |
| 6 | `tool_end b ok @500` | `passaggio_fine p3 ok (80 ms)` |
| 7 | `tool_end a errore @520` | `passaggio_fine p2 errore (120 ms)` (non fatale) |
| 8 | `fase scrittura @600` | `passaggio_fine p1 ok (300 ms)`, `passaggio_inizio p4 scrittura (600)` |
| 9 | `text_delta "Ecco"` | `testo_delta "Ecco"` |
| 10 | `done @900` | `passaggio_fine p4 ok (300 ms)`, `fine completato` |

Nota che il passaggio `p1` (ragionamento) resta aperto durante gli strumenti e si chiude solo quando arriva la fase successiva; gli id seguono l'ordine di apertura (`{messaggio_id}-p{posizione}`).

## 5. Il client: cosa fa `avvia_chat`

- `salute` chiama `GET /health` con un timeout di 2 s: `/api/salute` non deve restare appeso se l'agente è giù.
- `elenco_modelli` chiama `GET /models` e legge `{"modelli": [...]}`.
- `avvia_chat` invia `POST /chat` e restituisce un **flusso** (`impl Stream<...>`): chi lo consuma fa `while let Some(ev) = flusso.next().await`.
- Errori di connessione o risposta non 2xx diventano `ErroreApp::AgenteNonRaggiungibile` (HTTP 502).
- Il timeout di **connessione** sta sul `reqwest::Client` (`connect_timeout`), non sulla richiesta; **non** c'è un timeout totale perché lo stream può durare minuti. I timeout tra un evento e l'altro li gestirà il codice che consuma il flusso (tappa 6).

**Alla lavagna:** "Il timeout di connessione sta sul client, quello totale non c'è perché è uno stream: i timeout per evento li controlla chi legge."

## 6. L'unione dei messaggi utente (`cronologia.rs`)

L'agente non ha memoria ([[adr-002-agente-http-stateless]]): a ogni richiesta mandiamo la cronologia della conversazione. Due regole in `costruisci`:

1. Le risposte dell'assistente in `errore` o `in_corso` **non** si mandano: non sono risposte vere del modello.
2. Escluderle può lasciare **due messaggi utente di fila**. Alcuni template di chat di LM Studio rifiutano ruoli non alternati, quindi li **uniamo in uno** separati da una riga vuota. Non si perde nulla: se nel messaggio fallito dicevi "sono allergico alle noci", l'informazione arriva comunque.

```rust
if ultimo.ruolo == "utente" && m.ruolo == "utente" {
    ultimo.contenuto.push_str("\n\n");
    ultimo.contenuto.push_str(&m.contenuto);
    continue;
}
```

Esempio: `utente "sono allergico alle noci"`, `assistente (errore)`, `utente "quale biscotto?"` diventa un solo messaggio `"sono allergico alle noci\n\nquale biscotto?"`.

**Alla lavagna:** "Escludo gli errori perché non sono risposte del modello, e unisco gli utenti consecutivi per mantenere l'alternanza senza perdere informazioni."

## Domande da saper rispondere
- Perché esiste `EventoApp` se c'è già `EventoAgente`? (sezione 2)
- Cosa succede se arriva un evento di un tipo mai visto? (sezione 3: `Sconosciuto` -> nessun evento)
- Uno strumento che fallisce ferma la risposta? (sezione 4: no, solo l'evento `error` è fatale)
