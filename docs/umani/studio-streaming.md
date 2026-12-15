---
tags: [studio, streaming, sse, rust, umani]
stato: bozza
aggiornato: 2026-12-10
---

# Studio: lo streaming e il traduttore di eventi (tappa 4)

Questa pagina spiega il codice della tappa 4: `app/backend/src/agente.rs`, `eventi.rs` e `cronologia.rs`. Le regole precise stanno in [[contratto-app-agente]] e nel [[2026-11-24-applicazione-design]] (§7 e §8); qui ci sono i *perché*. Per le basi di Rust vedi [[studio-rust-backend]], per i termini [[glossario]]. La tappa 5 (agente finto) è alla sezione 7; le tappe 6-7 aggiungeranno qui il flusso completo di una generazione.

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

### 6.1 Gli strumenti dei turni precedenti (2026-12-10)

**Il problema.** Al primo turno l'agente chiama `cerca_prodotto` e trova il codice a barre di Oro Saiwa. Al secondo turno ("e contiene latte?") l'agente, che non ha memoria, riceveva solo i testi: il codice a barre era sparito, e i modelli piccoli non lo ricopiano bene nel testo. Il ruolo Agente ha proposto ([[adr-014-strumenti-nella-cronologia]]) di rimandare anche una **sintesi** degli strumenti usati; il gruppo l'ha approvata nel [[contratto-app-agente]].

**Dove stanno i dati.** Li avevamo già: ogni strumento è una riga della tabella `passaggi` (tipo `strumento`) con `strumento_nome`, `argomenti_json` ed `esito_json`. Serviva solo rileggerli.

**Tre pezzi di codice:**

1. `modelli_dati.rs`: `MessaggioStorico` riceve `id` e un campo `strumenti` con `#[sqlx(skip)]` (non è una colonna: sqlx lo lascia vuoto, lo riempiamo noi), come già `passaggi` e `fonti` in `Messaggio`.
2. `db.rs`, `messaggi_per_cronologia`: dopo la query dei messaggi, per ogni risposta **completata** dell'assistente una seconda query legge i suoi passaggi strumento in ordine di `posizione`. Gli altri messaggi si saltano con `continue`: non andrebbero comunque all'agente.
3. `cronologia.rs`: `strumento_per_agente` traduce una riga in `{nome, argomenti, esito, risultato_sintesi}`:
   ```rust
   let nome = s.strumento_nome.clone()?;   // `?` su un Option: se è None esce con None
   let argomenti = s.argomenti_json.as_deref()
       .and_then(|testo| serde_json::from_str::<Value>(testo).ok())
       .filter(|v| v.is_object())
       .unwrap_or_else(|| Value::Object(serde_json::Map::new()));
   ```
   È una **catena di Option**: `as_deref` passa da `Option<String>` a `Option<&str>`; `and_then` prova a leggere il JSON (`.ok()` trasforma l'errore in `None`); `filter` tiene il valore solo se è un oggetto; `unwrap_or_else` mette `{}` in tutti i casi andati male. Niente `unwrap()` che potrebbe far crollare il server per un dato rovinato.

**Campo facoltativo nel JSON.** In `MessaggioAgente`:
```rust
#[serde(default, skip_serializing_if = "Vec::is_empty")]
pub strumenti: Vec<StrumentoAgente>,
```
`skip_serializing_if` toglie la chiave quando la lista è vuota: i messaggi dell'utente restano `{"ruolo", "contenuto"}` come prima, e un agente vecchio che non conosce il campo non si accorge di niente. `default` fa il contrario in lettura: un JSON senza la chiave diventa una lista vuota. `risultato_sintesi` è `Option<String>`: `None` diventa `null`, come chiede il contratto.

**Test.** Quattro test unitari in `cronologia.rs` (formato del contratto, dati mancanti o rovinati, chiave assente, `null`) e uno d'integrazione in `tests/generazione.rs` (`cronologia_con_gli_strumenti_dei_turni_precedenti`): due turni con l'agente finto, poi si legge dal mock l'ultima richiesta ricevuta e si controlla il campo `strumenti`.

**Alla lavagna:** "L'agente è stateless, quindi a ogni turno gli rimandiamo la conversazione; da oggi anche la sintesi degli strumenti usati, letta dalla tabella `passaggi` che avevamo già. Il campo è facoltativo: se è vuoto non compare nel JSON."

## 7. L'agente finto (`mock.rs`)

**A cosa serve.** L'agente vero (Python + LangGraph) richiede LM Studio acceso e un modello caricato. Per sviluppare l'interfaccia e per scrivere test ripetibili non possiamo dipendere da lui: sarebbe lento e non potremmo *far fallire* il modello a comando. Il **mock** è un piccolo server (`app/backend/src/mock.rs`) che parla lo stesso formato ([[contratto-app-agente]], proposta v0.1) e recita scenari decisi da noi.

**Perché non riusa i tipi di `agente.rs`.** Il mock costruisce il JSON a mano con `json!`. Se usasse gli stessi tipi del client, un errore nel parser sarebbe presente da entrambe le parti e i test passerebbero lo stesso. Scritto "dal di fuori", il mock è una controparte indipendente: il test `il_client_vero_legge_il_mock` verifica che il client vero capisca davvero il formato.

**Gli scenari.** Si scelgono scrivendo una parola chiave nell'*ultimo* messaggio dell'utente:

| Parola chiave | Cosa fa il mock | Cosa dimostra |
|---|---|---|
| (nessuna) | scenario normale: ragionamento, 3 strumenti (2 in parallelo), fonti, testo Markdown con tabella, metriche, `done` | il flusso completo e l'accoppiamento start/end per id |
| `[strumento-ko]` | uno strumento finisce con `esito: "errore"`, ma la risposta si completa | TC-05: errore di uno strumento segnalato, risposta non fermata (non è un evento `error`) |
| `[errore]` | evento `error` fatale dopo il primo strumento, poi lo stream finisce | UI-P03: messaggio di errore nella conversazione, interfaccia ancora utilizzabile |
| `[silenzio]` | dopo `fase lettura_prompt` non arriva più nulla, ma la connessione resta aperta | UI-P03: timeout di inattività (l'agente "si blocca") |
| `[tronca]` | un `text_delta` e poi la connessione si chiude, senza `done` | UI-P03: stream interrotto inaspettatamente |

Il modello `m-lento` aggiunge in testa la fase `caricamento_modello`, per vedere come l'interfaccia mostra un modello non ancora in memoria.

**Come si avvia.** Dalla root del repository:

```
cargo run --manifest-path app/backend/Cargo.toml --bin mock_agente
```

Ascolta sulla porta 8000 (`MOCK_PORTA`) con 40 ms tra un evento e l'altro (`MOCK_RITARDO_MS`). Con `curl -N` si vedono gli eventi arrivare uno alla volta; `GET /ultima-richiesta` mostra l'ultimo corpo ricevuto da `/chat` (utile nei test per controllare cosa l'app invia).

**Come si costruisce uno stream in Rust.** Lo scenario è una semplice lista (`Vec`) di coppie (nome evento, dati JSON). Poi:

```rust
let eventi = stream::iter(passi).then(move |(nome, mut dati)| async move {
    tokio::time::sleep(ritardo).await;           // pausa tra un evento e l'altro
    dati["ts_ms"] = json!(chrono::Utc::now().timestamp_millis());
    Ok(Event::default().event(nome).data(dati.to_string()))
});
```

- `stream::iter` trasforma la lista in un flusso;
- `.then` esegue, per ogni elemento, un blocco asincrono: qui aspetta e poi crea l'evento SSE (così l'ora `ts_ms` è quella reale dell'invio);
- `Sse::new(flusso)` dice ad axum di mandare ogni elemento appena è pronto, senza aspettare la fine.

Per `[silenzio]` si aggiunge `.chain(stream::pending())`: `pending` è un flusso che non produce mai nulla e non finisce mai, quindi la connessione resta aperta. Per `[tronca]` basta il contrario: il flusso finisce subito. Non usiamo `keep_alive` di axum, che manderebbe commenti periodici e impedirebbe al timeout di inattività dell'app di scattare.

## 8. La generazione in background (`generazione.rs`, tappa 6)

Regole precise: [[2026-11-24-applicazione-design]], §8. Qui il *perché* del codice.

**`tokio::spawn`: un lavoro che vive per conto suo.** La richiesta HTTP del browser dura finché il browser ascolta; la risposta del modello può durare minuti e deve essere salvata comunque. Quindi `avvia` non fa il lavoro: lo lancia con `tokio::spawn(async move { ... })` e torna subito. `async move` *sposta* dentro il task tutto ciò che gli serve (stato, canale, guardia): da quel momento il task è il loro unico proprietario.

**Il canale `mpsc`.** `mpsc::channel(256)` crea due estremità: `tx` (trasmettitore) resta al task, `rx` (ricevitore) va all'handler HTTP, che ne legge gli eventi e li scrive nello stream verso il browser. 256 è la capacità: se il browser è lento il task aspetta, ma non si accumulano eventi all'infinito.

**Perché il task continua se il browser se ne va.** Quando il browser chiude la pagina, l'handler HTTP sparisce e `rx` viene distrutto. Da quel momento `tx.send(...)` restituisce un errore. Il task lo *ignora* (`let _ = tx.send(ev).await;`) e prosegue: legge l'agente e scrive nel DB fino in fondo. Tornando alla conversazione l'utente trova la risposta completa (design §8.2). Per questo ogni evento va **prima** al DB e **poi** al canale: l'invio al browser può fallire senza conseguenze (si ignora e si prosegue); anche una scrittura nel DB può fallire, ma in quel caso l'errore viene registrato nei log e il task continua comunque, perché la risposta del modello non deve fermarsi per un problema di salvataggio.

**`Registratore`.** Riceve gli stessi `EventoApp` che vanno al browser e decide cosa scrivere: un passaggio si scrive quando si *chiude* (con il testo di ragionamento accumulato in memoria), la risposta parziale a ogni chiusura di passaggio, `Fine` chiude il messaggio. Nessuna scrittura per token. Se una scrittura fallisce si registra l'errore nei log e si va avanti: fermarsi perderebbe il resto della risposta.

**`Drop`: la garanzia che lo slot si libera.** C'è una sola generazione in tutta l'app. Lo "slot" è un `Mutex<Option<String>>`; `occupa_slot` lo riempie e restituisce una `GuardiaSlot`. La guardia implementa `Drop`, cioè Rust chiama il suo metodo `drop` *automaticamente* quando la guardia esce di scena, per fine normale, per `?` su un errore, e anche se il task va in panic. Non possiamo dimenticarci di liberare lo slot, perché non c'è nessuna istruzione "libera" da dimenticare. Il lucchetto del `Mutex` si tiene solo un istante e mai attraverso un `.await`.

**I quattro timeout** (valori in [[2026-11-24-applicazione-design]] §8.1, configurabili via variabili d'ambiente):

```
tempo ->  0 s        connessione      primo evento         inattività         inattività
          |--richiesta--|                                                                 
          |-- connessione (5 s): agente spento -> errore rapido --|   (la scadenza la fa `connect_timeout` di reqwest, impostato sul Client condiviso; non è codice di generazione.rs)
          |------------ primo evento (180 s dalla richiesta) -----|
                                   evento1 |--- inattività (120 s) ---| evento2 |--- 120 s ---| ...
          |================== durata totale (10 min): vale sempre, qualunque cosa succeda ==================|
```

Il codice li riduce a una sola idea: *una scadenza assoluta per ogni attesa*. Prima dell'attesa si calcola `min(adesso + timeout, scadenza_totale)` e si usa `timeout_at(scadenza, flusso.next())`. Scaduta l'attesa, `Traduttore::interrompi("timeout_agente", ...)` chiude i passaggi aperti con errore e produce `Errore` + `Fine`. Stesso meccanismo se lo stream finisce senza `done` (`stream_interrotto`) o se la connessione fallisce (`agente_non_raggiungibile`).

**Un dettaglio sottile: `Fine` libera lo slot prima di partire.** Il task libera la guardia *prima* di inviare `Fine` al browser. Altrimenti il frontend, ricevuto `fine`, potrebbe reinviare subito un messaggio e prendersi un 409 per colpa di pochi microsecondi.

**Alla lavagna**
- `tokio::spawn` = "lancia questo lavoro in background e non aspettarlo; il lavoro possiede ciò che ha spostato dentro con `move`".
- `mpsc` = "tubo con due estremità: il task scrive da una, l'handler HTTP legge dall'altra; se chi legge sparisce, chi scrive se ne accorge ma non si ferma".
- `Drop` = "il compilatore chiama `drop` al posto mio quando la guardia muore, panic compreso: lo slot non può restare occupato".
- Timeout = "ogni attesa ha una scadenza assoluta: la più vicina tra *primo evento / inattività* e *durata totale*".

## 9. Dal canale al browser: l'endpoint SSE (`api/messaggi.rs`, tappa 7)

Regole: [[2026-11-24-applicazione-design]] §7 e §7.1. Qui il *perché*.

**Come Axum trasforma un canale in una risposta SSE.** `generazione::avvia` restituisce il ricevitore `rx` del canale. Due passaggi:
1. `ReceiverStream::new(rx)` lo rende un *flusso* asincrono (`Stream`): una sequenza di valori che arrivano nel tempo. Un `Receiver` da solo non sa farlo.
2. `.map(|ev| Event::default().event(ev.nome()).data(ev.dati_json()))` trasforma ogni `EventoApp` in un evento SSE; `Sse::new(flusso)` imposta `content-type: text/event-stream` e scrive ogni evento come `event: nome`, `data: json`, riga vuota.

L'handler restituisce `Sse<...>` subito: Axum invia gli header e poi scrive un evento ogni volta che il task ne manda uno. Quando il task finisce, `tx` viene distrutto, il canale si chiude, il flusso termina e la risposta HTTP si chiude da sola. Se il task muore senza inviare `fine` (panic) succede lo stesso: per questo il frontend considera *interrotto* ogni stream che finisce senza `fine`.

**Il keep-alive.** `KeepAlive::new().interval(15 s)`: se per 15 secondi non passa nessun evento (il modello sta ragionando a lungo), Axum scrive una riga di commento (`: ` seguita da testo). Il browser la ignora, ma proxy e rete vedono traffico e non chiudono la connessione per inattività.

**Perché gli errori di validazione sono JSON e non eventi.** Il primo byte di una risposta contiene il codice HTTP. Se apriamo lo stream, il codice è già `200` e non si può più cambiare. Per questo `avvia` controlla *tutto prima* di restituire il canale (404 conversazione sconosciuta, 422 testo vuoto o JSON rotto, 409 generazione già in corso) e l'handler esce con `?` restituendo il normale errore `{"errore": {...}}` con il suo codice HTTP. Il browser distingue così "richiesta rifiutata" (codice 4xx, nessuno stream) da "richiesta accettata ma andata male" (200 + evento `errore` + `fine`, ad esempio agente spento: il DB contiene già il messaggio in errore).

**Verifica a mano** (`curl -N` disattiva il buffer di curl, così gli eventi si vedono arrivare uno alla volta, a distanza di ~40 ms con il mock):

```
$ curl -N -X POST localhost:8080/api/conversazioni/<id>/messaggi -H "content-type: application/json" -d '{"testo":"ciao"}'
event: avvio
data: {"messaggio_utente_id":"6a6ade1b-...","messaggio_assistente_id":"2ecfcc0d-...","titolo":"ciao"}

event: passaggio_inizio
data: {"passaggio_id":"2ecfcc0d-...-p0","tipo":"lettura_prompt","inizio_ms":1795538034984}

event: passaggio_fine
data: {"passaggio_id":"2ecfcc0d-...-p0","stato":"ok","durata_ms":42}

event: passaggio_delta
data: {"passaggio_id":"2ecfcc0d-...-p1","testo":"Devo controllare "}
...
```

**Gli altri due endpoint.** `GET /api/modelli` inoltra l'elenco dell'agente ([[adr-004-scelta-modello-dal-client]]): `elenco_modelli` restituisce già l'errore 502 `agente_non_raggiungibile`, quindi l'handler è una riga con `?`. `GET /api/salute` interroga davvero l'agente e riporta `generazione_attiva`.

**Alla lavagna**
- `Stream` = "valori che arrivano nel tempo"; `ReceiverStream` = "il mio canale visto come flusso".
- Errori di validazione = JSON con codice 4xx *prima* dello stream, perché dopo il `200` il codice non si cambia.
- Keep-alive = "un battito ogni 15 s perché nessuno chiuda la linea mentre il modello pensa".

## 9.1 Il pulsante «Ferma» (2026-12-10)

**Il problema.** La generazione è un task in background che continua anche se il browser smette di leggere (§8). Per fermarla davvero serve un modo di **parlare al task da fuori**: l'endpoint `POST /api/conversazioni/{id}/interrompi` gira in un altro handler, su un'altra richiesta HTTP. Decisione: [[adr-031-pulsante-ferma]].

**Il campanello: `tokio::sync::Notify`.** Lo slot della generazione in corso (`stato.rs`) ora contiene una struct invece del solo id:
```rust
pub struct GenerazioneAttiva {
    pub conversazione_id: String,
    pub ferma: Arc<Notify>,   // il campanello, condiviso tra endpoint e task
}
```
`Arc` perché lo tengono in mano due parti diverse (lo slot e il task). L'endpoint chiama `ferma.notify_one()`; il task aspetta con `ferma.notified().await`. Dettaglio importante: se nessuno sta aspettando quando si suona, `notify_one` lascia un **gettone** e la prossima `notified()` lo trova subito. Così un clic che arriva mentre il task sta scrivendo nel database non va perso. Il campanello è nuovo per ogni turno: un clic arrivato tardi non può fermare il turno dopo.

**Aspettare due cose insieme: `tokio::select!`.**
```rust
let prossimo = tokio::select! {
    _ = ferma.notified() => None,
    esito = timeout_at(scadenza_attesa, flusso.next()) => Some(esito),
};
```
`select!` avvia entrambe le attese e prende **la prima che finisce**, abbandonando l'altra. Se vince il campanello, il Traduttore chiude i passaggi aperti ed emette `errore` (codice `interrotto`) + `fine`, esattamente come per un timeout: il Registratore salva il testo arrivato fin lì. Uscendo dal ciclo `flusso` viene distrutto, la connessione HTTP con l'agente si chiude e l'agente smette di lavorare.

**Perché non bastava l'`AbortController` del browser.** Quello interrompe solo la *lettura*: il backend andrebbe avanti fino alla fine e lo slot resterebbe occupato (nessun altro messaggio possibile).

**Alla lavagna:** "Il pulsante chiama un endpoint che suona un campanello (`Notify`) salvato nello slot della generazione. Il task ascolta il campanello e l'agente insieme con `select!`: se suona chiude il turno come un errore `interrotto`, salva il parziale e chiude la connessione con l'agente."

## 9.2 L'avviso sul modello di embedding (`lmstudio.rs`, 2026-12-10)

**Il problema.** Senza `text-embedding-bge-m3` in LM Studio la ricerca nelle linee guida non funziona, ma l'utente se ne accorgeva solo dai log di Docker. Decisione: [[adr-032-avviso-modello-embedding]].

**Come lo scopriamo.** `lmstudio::stato_embedding` fa `GET /api/v1/models` su LM Studio (timeout 2 s) e passa il JSON a `valuta`, una funzione **pura** (niente rete) facile da testare:
```rust
let trovato = modelli.iter().find(|m| m.get("key").and_then(Value::as_str) == Some(modello));
match trovato {
    None => StatoEmbedding::Mancante,
    Some(m) => if istanze > 0 { StatoEmbedding::Ok } else { StatoEmbedding::NonCaricato },
}
```
Ogni problema di rete o di formato diventa `Sconosciuto`: meglio nessun avviso che un avviso sbagliato.

**Un enum che diventa una stringa.** `#[serde(rename_all = "snake_case")]` fa uscire `StatoEmbedding::NonCaricato` come `"non_caricato"` nel JSON di `/api/salute`: il frontend lo usa come tipo TypeScript `"ok" | "non_caricato" | "mancante" | "sconosciuto"`.

**Due attese insieme: `tokio::join!`.** `/api/salute` controlla agente e LM Studio *in parallelo*:
```rust
let (agente_vivo, embedding) = tokio::join!(agente::salute(...), lmstudio::stato_embedding(...));
```
A differenza di `select!` (§9.1), `join!` aspetta **tutti** i risultati. Con entrambi spenti la risposta arriva in 2 s invece di 4.

**Frontend.** `App.tsx` chiama `/api/salute` all'avvio e poi ogni 30 s (`setInterval`) e passa il risultato al componente `AvvisoEmbedding`, che disegna la fascia gialla solo per `mancante` e `non_caricato`.

**Alla lavagna:** "L'app chiede a LM Studio solo l'elenco dei modelli, in lettura, per avvisare l'utente se manca il modello di embedding. È un'eccezione dichiarata in un ADR: la chat passa sempre dall'agente."

## 10. L'ordine delle chiavi JSON (`preserve_order`)

Nella lista dei passaggi, una riga di strumento mostra il nome e l'argomento principale, per esempio `cerca_prodotto · «Oro Saiwa»`. L'interfaccia prende **il primo argomento di tipo testo** dell'oggetto `argomenti` che l'agente ha mandato.

Il problema: di default `serde_json` tiene gli oggetti in una `BTreeMap`, cioè **in ordine alfabetico**. Se l'agente manda `{"nome": "Oro Saiwa", "categoria": "biscotti"}`, il backend lo rileggeva e lo salvava come `{"categoria": "biscotti", "nome": "Oro Saiwa"}`, e la riga diventava `cerca_prodotto · «biscotti»`.

La soluzione è una riga in `Cargo.toml`: `serde_json = { version = "1", features = ["preserve_order"] }`. Con questa *feature* gli oggetti usano una mappa che ricorda l'ordine di inserimento, quindi le chiavi restano nell'ordine scelto dall'agente. Il test `argomenti_conservano_l_ordine_dell_agente` in `agente.rs` lo controlla.

> **Alla lavagna:** "Una *feature* di Cargo accende una parte opzionale di una libreria. Qui cambia la struttura dati dietro gli oggetti JSON: da ordinata per chiave a ordinata per arrivo."

## Domande da saper rispondere
- Perché l'etichetta di uno strumento mostra il nome del prodotto e non la categoria? (sezione 10: `preserve_order`)
- Perché un testo vuoto dà 422 JSON mentre un agente spento dà 200 con un evento `errore`? (sezione 9)
- Cosa fa il keep-alive? (sezione 9)
- Cosa succede alla risposta se l'utente chiude il browser a metà? (sezione 8: il task continua e salva)
- Perché lo slot si libera anche se il task va in panic? (sezione 8: `Drop`)
- Perché prima il DB e poi il canale? (sezione 8)
- Perché esiste `EventoApp` se c'è già `EventoAgente`? (sezione 2)
- Cosa succede se arriva un evento di un tipo mai visto? (sezione 3: `Sconosciuto` -> nessun evento)
- Uno strumento che fallisce ferma la risposta? (sezione 4: no, solo l'evento `error` è fatale)
- Perché il mock non usa i tipi di `agente.rs`? (sezione 7: controparte indipendente)
- Come si simula un agente che si blocca senza chiudere la connessione? (sezione 7: `stream::pending()`, niente `keep_alive`)
