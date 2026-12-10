---
tags: [contratto, integrazione, applicazione, agente]
stato: accettata
aggiornato: 2026-12-10
---

# Contratto backend app ↔ agente

**Stato `accettata` (2026-12-10)**: v0.1 con la proposta del ruolo Agente (sezione «Proposta del ruolo Agente e strumenti»), approvata dal gruppo e implementata da app e agente. Ogni modifica passa da una nuova proposta (COM-10).

## Vincoli già fissati
- Trasporto: HTTP, JSON ([[adr-002-agente-http-stateless]]).
- L'agente è stateless: ogni richiesta contiene la cronologia completa della sola conversazione selezionata (UI-P02).
- La risposta DEVE permettere all'app di mostrare: testo Markdown (UI-04), fonti con documento, sezione e collegamento ove disponibile (UI-05), strumenti invocati con argomenti, esito e durata (UI-06).
- Le fonti restituite DEVONO essere un sottoinsieme dei passaggi restituiti da `cerca_linee_guida` nel turno (COM-05). [proposta] L'agente DOVREBBE restituire, per ogni fonte, l'identificativo del chunk, così che l'app non debba interpretare il testo.
- Gli errori DEVONO avere una forma strutturata (codice + messaggio leggibile), distinta da una risposta normale, così che l'app li mostri come errore nella conversazione (UI-P03).

## Vincoli da [[adr-004-scelta-modello-dal-client]]
- L'agente DEVE esporre un endpoint di **elenco modelli** (es. `GET /models`) che restituisce solo modelli LLM (esclusi gli embedding), con almeno: identificativo, nome leggibile, `caricato` (bool), `supporta_strumenti` (bool), `ragionamento` (null oppure livelli ammessi + default).
- La richiesta di chat DEVE includere il **modello scelto** e, se il modello lo supporta, il **livello di ragionamento**.
- La risposta è **sempre in streaming** (proposta: Server-Sent Events) con tipi di evento distinti. Bozza dei tipi:
  - `fase` — cambio di fase: `caricamento_modello` | `lettura_prompt` | `ragionamento` | `strumento` | `scrittura`;
  - `thinking_delta` — pezzo di ragionamento, già normalizzato dall'agente;
  - `text_delta` — pezzo di risposta;
  - `tool_start` / `tool_end` — nome, argomenti, esito, durata (UI-06);
  - `sources` — fonti citate (COM-05, UI-05);
  - `metrics` — almeno TTFT e token/s (DA-02);
  - `error` — errore strutturato (UI-P03);
  - `done` — fine dello stream.
- Il thinking NON fa parte della cronologia reinviata all'agente.
- Richieste dell'app all'agente (proposta, da [[2026-11-24-applicazione-design]] §7.2):
  - `text_delta` contiene **solo** il testo della risposta finale; il testo che il modello produce nelle iterazioni intermedie (prima di chiamare strumenti) va inviato come `thinking_delta`;
  - `error` indica un errore **fatale** del turno; il fallimento di un singolo strumento da cui l'agente si riprende arriva come `tool_end` con esito di errore, non come `error`;
  - gli strumenti possono essere eseguiti in parallelo: `tool_start`/`tool_end` di invocazioni diverse possono intrecciarsi, accoppiati dall'identificativo di invocazione;
  - l'evento `fase: strumento` è facoltativo (l'app lo ignora e usa `tool_start`).
- Requisiti derivati da [[adr-006-lista-passaggi]]: ogni evento `fase` DEVE essere emesso a **ogni iterazione** del ciclo (non solo la prima volta); `tool_start` e `tool_end` DEVONO condividere un **identificativo di invocazione** per essere accoppiati; ogni evento DOVREBBE portare un timestamp (ms) per calcolare le durate dei passaggi in modo coerente tra agente e app.

## Proposta v0.1 (dall'app, da discutere con il ruolo Agente e strumenti)

Formato concreto proposto dal ruolo Applicazione, usato anche dall'agente finto (`mock_agente`) dell'app. **Non è ancora concordato**: il ruolo Agente può proporre modifiche; l'app le assorbe in un solo file (`app/backend/src/agente.rs`).

### `GET {AGENTE_URL}/health`
`200` se il servizio è attivo (non verifica LM Studio).

### `GET {AGENTE_URL}/models`
```json
{"modelli": [
  {"id": "qwen3-8b", "nome": "Qwen3 8B", "caricato": true, "supporta_strumenti": true,
   "ragionamento": {"livelli": ["low", "medium", "high"], "predefinito": "medium"}},
  {"id": "llama-3.2-3b", "nome": "Llama 3.2 3B", "caricato": false, "supporta_strumenti": true, "ragionamento": null}
]}
```
Solo modelli LLM (esclusi gli embedding). Fonte: `GET /api/v1/models` di LM Studio ([[adr-004-scelta-modello-dal-client]]).

### `POST {AGENTE_URL}/chat`
Richiesta:
```json
{"versione": "0.1", "modello": "qwen3-8b", "livello_ragionamento": "medium",
 "messaggi": [{"ruolo": "utente", "contenuto": "Sono allergico alla frutta a guscio…"}]}
```
- `messaggi`: cronologia della sola conversazione, ruoli `utente` | `assistente` **alternati** (l'app unisce messaggi utente consecutivi), senza ragionamento. I messaggi `assistente` possono avere il campo facoltativo `strumenti` (punto 3 della proposta del ruolo Agente, più sotto).
- `livello_ragionamento`: `null` se il modello non ragiona; altrimenti uno di `off | low | medium | high` ([[adr-010-quattro-livelli-pensiero]]). L'agente traduce `off` in `reasoning_effort: "none"` per LM Studio. **Da confermare con il ruolo Agente.**

Risposta: `text/event-stream`. Nome dell'evento SSE = tipo; `data` = JSON con sempre `ts_ms`: **numero intero** (millisecondi dall'epoca Unix), **obbligatorio in ogni evento**. L'agente DEVE convertirlo in intero (Python: `int(time.time() * 1000)`). Per robustezza l'app accetta anche un decimale (lo tronca) e, se `ts_ms` manca, usa l'istante di ricezione.

| Evento | `data` (oltre a `ts_ms`) | Note |
|---|---|---|
| `fase` | `{"fase": "caricamento_modello" \| "lettura_prompt" \| "ragionamento" \| "strumento" \| "scrittura"}` | a **ogni** iterazione del ciclo; `strumento` facoltativo |
| `thinking_delta` | `{"testo": "..."}` | ragionamento **e** testo intermedio del modello prima di chiamare strumenti |
| `text_delta` | `{"testo": "..."}` | **solo** la risposta finale |
| `tool_start` | `{"invocazione_id": "...", "nome": "verifica_allergeni", "argomenti": {...}}` | più strumenti possono essere aperti insieme |
| `tool_end` | `{"invocazione_id": "...", "nome": "...", "esito": "ok" \| "errore" \| "vuoto", "risultato_sintesi": "...", "errore": "..."}` | un fallimento recuperabile è `esito: "errore"`, **non** un evento `error` |
| `sources` | `{"fonti": [{"documento": "...", "direttiva": "...", "sezione": "...", "pagina": 12, "url": null, "chunk_id": "..."}]}` | solo fonti presenti nei risultati di `cerca_linee_guida` (COM-05) |
| `metrics` | `{"ttft_ms": 4100, "token_al_secondo": 23.5, "token_generati": 412, "durata_ms": 18200}` | misurate dall'agente verso LM Studio (proposta DA-16) |
| `error` | `{"codice": "...", "messaggio": "..."}` | errore **fatale** del turno (es. LM Studio spento); messaggio in italiano |
| `done` | `{}` | ultimo evento |

### Come l'app legge davvero lo stream (verificato nel codice il 2026-11-28)
Regole ricavate da `app/backend/src/agente.rs`, `generazione.rs`, `cronologia.rs`, `config.rs`. Un agente che le rispetta funziona con l'app così com'è; dove il codice è più tollerante della tabella sopra, l'agente DEVE comunque seguire la tabella.

**Richiesta `/chat`**
- Il corpo ha sempre le quattro chiavi `versione` (`"0.1"`), `modello`, `livello_ragionamento` (stringa oppure `null`, chiave sempre presente), `messaggi`.
- `messaggi`: ruoli `"utente"` / `"assistente"`, nessun messaggio di sistema (il prompt di sistema è dell'agente). Le risposte dell'assistente non completate (errore, interrotte) sono escluse; i messaggi utente rimasti consecutivi sono uniti con `"\n\n"`. L'ultimo elemento è sempre la domanda nuova.
- `livello_ragionamento` può valere `off | low | medium | high | null`; conversazioni vecchie possono contenere ancora `"on"`: l'agente DOVREBBE trattarlo come «livello predefinito del modello» (campo omesso verso LM Studio).
- Se la conversazione non ha un modello, l'app non chiama l'agente (errore `nessun_modello`).

**`/health` e `/models`**
- `/health`: conta solo lo stato 2xx entro **2 s** (fisso); il corpo non è letto.
- `/models`: risposta entro **10 s** (fisso). Chiave `modelli` obbligatoria. Per ogni modello `id`, `nome` (string), `caricato`, `supporta_strumenti` (bool) sono obbligatori; `ragionamento` è `null`, assente oppure `{"livelli": [...], "predefinito": "..."}` con **entrambi** i campi. **Un solo modello malformato fa fallire l'intero elenco** (l'interfaccia mostra «Agente non raggiungibile»). L'app è chiamata a ogni avvio e a ogni cambio di conversazione: nessuna cache lato app.

**Stream SSE**
- `POST /chat` DEVE rispondere **sempre `200`** con lo stream, anche per errori: qualunque stato non 2xx (compreso un 422 di validazione automatica) diventa per l'utente «L'agente non è raggiungibile» e il corpo viene scartato. Gli errori vanno inviati come evento `error` dentro lo stream (es. `codice: "richiesta_non_valida"`).
- Ogni evento DEVE avere la riga `event: <tipo>` e una riga `data:` con un **oggetto** JSON. Un evento senza `event:` vale `message` ed è ignorato; un `data` non valido o un campo obbligatorio mancante/di tipo sbagliato fa **scartare quell'evento** (il turno prosegue). Il `Content-Type` non è controllato, ma DOVREBBE essere `text/event-stream`.
- Campi obbligatori per tipo (oltre a `ts_ms`): `fase` → `fase`; `thinking_delta`, `text_delta` → `testo`; `tool_start` → `invocazione_id`, `nome`; `tool_end` → `invocazione_id`, `nome`, `esito` (un `tool_end` senza `nome` viene scartato e lo strumento risulta in errore a fine turno); `sources` → `fonti`, e in ogni fonte `documento` (una fonte senza `documento` fa scartare **l'intero** evento); `error` → `codice`, `messaggio`. Tutto il resto è facoltativo.
- Eventi con nome sconosciuto: ignorati. **Battito**: le righe di commento SSE (`: keepalive`) **non** azzerano il timeout di inattività; per tenere viva la connessione durante un'attesa lunga l'agente PUÒ mandare `event: ping` / `data: {"ts_ms": …}` (ignorato, ma azzera il timer).
- Tipi dei campi: `pagina`, `ttft_ms`, `token_generati`, `durata_ms` DEVONO essere **interi** (un `12.0` o `"12"` fa scartare l'intero evento); `token_al_secondo` può essere decimale; `risultato_sintesi` ed `errore` di `tool_end` DEVONO essere stringhe o `null` (un oggetto fa scartare l'evento); nelle fonti `documento` è una stringa e `direttiva`, `sezione`, `url`, `chunk_id` DEVONO essere **stringhe** o `null` (un `"direttiva": 6` numerico fa scartare l'intero evento `sources`; un `url` vuoto `""` produce un collegamento vuoto: usare `null`). `argomenti` di `tool_start` è un oggetto JSON: l'app **conserva l'ordine delle chiavi** e l'interfaccia mostra nell'etichetta del passaggio il **primo valore di tipo stringa**, quindi l'argomento più significativo va per primo.
- `fase`: valori riconosciuti `caricamento_modello`, `lettura_prompt`, `ragionamento`, `scrittura`. Ogni `fase` riconosciuta **chiude** il passaggio di fase aperto e ne apre uno nuovo, anche se dello stesso tipo (due `fase: ragionamento` = due righe «Ragionamento»). `fase: strumento` e valori sconosciuti sono ignorati. Gli strumenti NON chiudono la fase aperta.
- `thinking_delta` senza una fase `ragionamento` aperta: l'app apre da sola un passaggio di ragionamento.
- `text_delta` non apre passaggi: l'agente DEVE mandare `fase: scrittura` prima del primo `text_delta`, altrimenti la durata della scrittura finisce nel passaggio precedente.
- `tool_end` è accoppiato a `tool_start` **per `invocazione_id`**, mai per ordine. `esito`: solo `"errore"` marca il passaggio in errore; usare esattamente `ok | errore | vuoto`.
- `sources`: i valori di `direttiva`, `sezione` e `pagina` vanno inviati **nudi** (`"direttiva": "6"`, non `"Direttiva 6"`): l'interfaccia scrive da sola «direttiva 6 · sezione … · pagina 12». Più eventi `sources` si sommano.
- `metrics`: se arrivano più eventi vale l'ultimo. L'interfaccia mostra `ttft_ms`, `token_al_secondo`, `durata_ms`; modello e livello li aggiunge l'app.
- `error`: errore fatale; l'app chiude passaggi e strumenti aperti come errore e mostra `messaggio` **così com'è** all'utente (scriverlo in italiano, comprensibile). Dopo `error` non serve `done`; gli eventi successivi sono ignorati.
- `done`: chiude il turno; strumenti ancora aperti vengono marcati in errore. Uno stream che finisce senza `done` né `error` diventa l'errore `stream_interrotto`.

**Timeout dell'app** (configurabili nel `.env` dell'app; valori predefiniti)
| Variabile | Default | Cosa misura |
|---|---|---|
| `TIMEOUT_CONNESSIONE_S` | 5 | sola connessione TCP a ogni richiesta |
| `TIMEOUT_PRIMO_EVENTO_S` | 180 | dall'inizio del turno al **primo evento** ricevuto (qualunque: valido, sconosciuto o malformato) |
| `TIMEOUT_INATTIVITA_S` | 120 | dopo ogni evento ricevuto, silenzio massimo prima del successivo |
| `TIMEOUT_TOTALE_S` | 600 | durata massima dell'intero turno |
Ogni timeout chiude il turno con l'errore `timeout_agente`. Attenzione: i 180 s valgono **solo fino al primo evento**; da lì in poi ogni attesa (caricamento del modello, elaborazione della domanda, primo token, strumenti lenti) ha al massimo **120 s**. Conseguenza per l'agente: mandare subito la prima `fase` e poi un `ping` ogni 15–30 s durante ogni attesa lunga.

**Codici d'errore prodotti dall'app** (oltre a quelli che invia l'agente, mostrati così come sono): `agente_non_raggiungibile`, `timeout_agente`, `stream_interrotto`, `nessun_modello`, `errore_interno`, `interrotto`. Prima proposta per i codici dell'agente (DA-18), superata dall'elenco definitivo al punto 2 della proposta del ruolo Agente: `lm_studio_non_raggiungibile`, `lm_studio_errore`, `lm_studio_interrotto`, `modello_non_trovato`, `richiesta_non_valida`, `limite_iterazioni`, `errore_interno_agente`.

**Cronologia con la sintesi degli strumenti**: dei turni precedenti l'app reinvia, oltre ai testi, il campo `strumenti` (nome, argomenti, esito, `risultato_sintesi`), non i risultati completi. Se servono di nuovo i valori dettagliati, l'agente DEVE richiamare gli strumenti.

**Riferimenti eseguibili**: l'agente finto `app/backend/src/mock.rs` (scenari normale, `[errore]`, `[strumento-ko]`, `[tronca]`, `[silenzio]`); l'agente vero in `agente/` (servizio `agente` del `docker-compose.yml`). L'agente ponte temporaneo `ponte.rs` è stato tolto il 2026-12-10 (revert di `46edb2e`).

## Proposta del ruolo Agente e strumenti (2026-11-30) — approvata dal gruppo
Risposta del ruolo Agente a DA-10 e DA-18. Dettagli in [[2026-11-30-agente-design]]; decisioni in [[adr-014-strumenti-nella-cronologia]] e [[adr-015-troncamento-cronologia]]. Approvata dal gruppo (comunicato dall'utente del ruolo Applicazione il 2026-12-10); punto 3 implementato nel backend dell'app (`db::messaggi_per_cronologia`, `cronologia::costruisci`, test `cronologia_con_gli_strumenti_dei_turni_precedenti`).

1. **Formato v0.1 confermato senza modifiche** dal ruolo Agente: endpoint, eventi, campi, tipi, `ts_ms` intero, regole di «Come l'app legge davvero lo stream», traduzione di `livello_ragionamento` ([[adr-010-quattro-livelli-pensiero]]: `off` → `reasoning_effort: "none"`, `low|medium|high` invariati, `null`/`"on"` → campo omesso). L'agente usa `event: ping` durante le attese lunghe.
2. **Codici d'errore definitivi dell'agente** (evento `error`): `richiesta_non_valida`, `lm_studio_non_raggiungibile`, `modello_non_trovato`, `caricamento_modello_fallito`, `contesto_superato`, `lm_studio_errore`, `lm_studio_interrotto`, `risposta_vuota`, `risposta_modello_non_valida`, `limite_iterazioni`, `tempo_esaurito`, `errore_interno_agente`. Quando si usa ciascuno e il messaggio per l'utente: design § 15. L'app non deve cambiare nulla (tratta il codice come stringa libera). L'agente finto può continuare a usare `lm_studio_non_raggiungibile`, che è nell'elenco.
3. **Nuovo campo facoltativo `strumenti` nei messaggi `assistente` della richiesta `/chat`** (modifica del backend dell'app, frontend invariato):
   ```json
   {"ruolo": "assistente", "contenuto": "…",
    "strumenti": [{"nome": "cerca_prodotto", "argomenti": {"nome": "Oro Saiwa"},
                   "esito": "ok", "risultato_sintesi": "1 prodotto: Oro Saiwa · Saiwa · 8001234567890"}]}
   ```
   - Fonte: tabella `passaggi` (tipo `strumento`) del messaggio, nell'ordine di `posizione`: `strumento_nome` → `nome`; `argomenti_json` → `argomenti` (oggetto); da `esito_json`: `esito` e `risultato_sintesi` (stringa o `null`).
   - Solo per i messaggi già inclusi nella cronologia (stato `completato`); chiave assente o lista vuota se il messaggio non ha strumenti.
   - Facoltativo in entrambe le direzioni: un agente che non lo conosce lo ignora; senza il campo l'agente vero funziona lo stesso.
   - Lavoro stimato per il ruolo Applicazione: una query in `db.rs`, un campo facoltativo in `cronologia.rs` (`MessaggioAgente`), test, questa riga del contratto.
4. **Garanzia dell'agente su `risultato_sintesi`**: stringa breve (≤ 300 caratteri) leggibile da una persona; per gli strumenti dei prodotti contiene nome, marca e codice a barre dei prodotti; per `cerca_linee_guida` le etichette «dir. N p. P» dei passaggi trovati. Esempi: design § 10.1.
5. **Configurazione**: se le misure con il modello consigliato lo richiedono, il ruolo Agente proporrà di alzare `TIMEOUT_TOTALE_S` nel `.env.example`; il limite interno dell'agente (`TEMPO_MASSIMO_TURNO_S`) resta sempre inferiore.

## Decisioni chiuse (2026-12-10)
- Conferma della v0.1 (DA-10, DA-18): data dal ruolo Agente il 2026-11-30 e approvata dal gruppo → contratto `accettata`.
- Troncamento della cronologia (DA-11): l'app continua a inviare tutta la cronologia; il troncamento lo fa l'agente per la sola richiesta corrente ([[adr-015-troncamento-cronologia]]).
- Codici d'errore definitivi dell'agente (DA-18): punto 2 della proposta del ruolo Agente.
