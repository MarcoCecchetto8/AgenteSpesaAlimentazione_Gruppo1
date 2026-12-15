---
tags: [spec, design, applicazione, frontend, backend, database, docker]
stato: accettata
approvato: 2026-11-24
aggiornato: 2026-12-10
---

# Design — Componente Applicazione (frontend, backend, DB conversazioni, Docker Compose)

Documento per chi pianifica e implementa il componente **Applicazione** del monorepo ([[adr-007-monorepo]]). Fonte dei requisiti: [[requisiti-traccia-c]]. Decisioni vincolanti: [[adr-001-stack-applicazione]], [[adr-002-agente-http-stateless]], [[adr-004-scelta-modello-dal-client]], [[adr-005-funzionalita-interfaccia]], [[adr-006-lista-passaggi]], [[adr-008-relay-streaming]].

Rivisto da un revisore indipendente il 2026-11-24 ("builder check"); le sue domande sono state risolte nelle sezioni 7.1, 7.2, 8 (punti 1, 3), 8.3, 9 e 15.

Legenda: **[utente]** = deciso dall'utente; **[Claude]** = scelta di Claude non ancora contestata (correggibile); **[builder]** = lasciato a chi implementa.

---

## 1. Intento e perché

Il componente Applicazione è l'unica parte del sistema che l'utente finale vede e l'unica che **ricorda**: l'agente è stateless ([[adr-002-agente-http-stateless]]). Deve:
- offrire la chat richiesta dalla traccia (sezione UI di [[requisiti-traccia-c]]);
- rendere **visibile e verificabile** il lavoro dell'agente (passaggi, ragionamento, strumenti, fonti, metriche), perché in presentazione il gruppo deve dimostrare i casi di prova TC-01..TC-07 e spiegare i limiti "in modo puntuale";
- restare **utilizzabile in ogni condizione di errore** (modello spento, agente irraggiungibile, timeout): CONS-06c è verificato esplicitamente;
- essere scritto in modo che chi lo ha costruito (che **sta imparando Rust**) e i compagni lo sappiano spiegare alla lavagna (ORG-01).

## 2. Obiettivi, non-obiettivi, anti-obiettivi

**Obiettivi**
- G1. Tutti i requisiti UI-01..UI-07, UI-P01..UI-P03, UI-E01, UI-E02 soddisfatti.
- G2. Streaming di fasi, ragionamento, strumenti e testo, con salvataggio incrementale ([[adr-008-relay-streaming]]).
- G3. Scelta del modello per conversazione, modificabile a metà, con livello di ragionamento ([[adr-004-scelta-modello-dal-client]]).
- G4. `docker compose up` su macchina pulita avvia l'intero sistema (CONS-06a), con persistenza su volume (UI-P01, CONS-06b).
- G5. Sviluppabile **senza aspettare i compagni**, grazie a un agente finto che rispetta [[contratto-app-agente]].

**Non-obiettivi**
- Autenticazione, utenti, profili, autorizzazioni (COM-09).
- Modifica/rigenerazione dei messaggi, esportazione delle chat. (Il pulsante "interrompi generazione" era qui: aggiunto il 2026-12-10, vedi [[adr-031-pulsante-ferma]].)
- Prestazioni del backend oltre il necessario: la latenza è dominata dal modello.
- Responsività mobile curata (basta che non si rompa).

**Anti-obiettivi** (renderebbero il lavoro un fallimento anche se "funziona")
- L'interfaccia si blocca o resta in attesa infinita quando il modello o l'agente non rispondono.
- Una risposta mostrata all'utente non viene salvata, o riaprendo la chat appare diversa da come era.
- Il browser chiama direttamente l'agente o LM Studio.
- Il codice Rust usa astrazioni avanzate (trait generici elaborati, macro proprie, lifetime espliciti non necessari) che l'autore non sa spiegare.
- Il componente dipende da un dettaglio di implementazione dell'agente non scritto nel contratto.

## 3. Vincoli

- C1. Stack: React + TypeScript (Vite) per il frontend; Rust + Axum + Tokio + sqlx + reqwest + serde per il backend; SQLite. [utente per React/Rust/SQLite; Claude per Vite+TS]
- C2. Il backend serve anche la build statica del frontend: **un solo container `app`**.
- C3. Il browser parla solo con il backend (`/api/*`).
- C4. Il contratto con l'agente è in stato `bozza` ([[contratto-app-agente]]): il backend DEVE isolare il codice che dipende dal formato degli eventi in **un solo modulo**, così che una modifica del contratto tocchi un solo file.
- C5. **Checkpoint 2026-12-03**: se il backend Rust non crea/elenca/recupera conversazioni e messaggi su SQLite, si passa a FastAPI mantenendo frontend, schema DB e API identici ([[adr-001-stack-applicazione]]). Per questo l'API HTTP qui definita è il vero contratto del frontend e non deve contenere nulla di specifico di Rust.
- C6. `sqlx` con macro `query!` verifica le query a compile time contro un database: in Docker la build NON ha un DB. Usare la **modalità offline** (`cargo sqlx prepare`, cartella `.sqlx/` versionata) oppure le funzioni `query`/`query_as` senza macro. [builder, ma la build Docker DEVE funzionare senza DB]
- C7. SQLite: `PRAGMA foreign_keys = ON` su **ogni** connessione (altrimenti `ON DELETE CASCADE` non funziona) e journal mode WAL.

## 4. Approcci considerati

Vedi [[adr-008-relay-streaming]]. Sintesi:
- **A — scelto [utente]**: backend come tramite SSE con task in background indipendente dal browser e salvataggio di ogni passaggio appena concluso.
- B — tramite con salvataggio solo a fine risposta: scartato (perde il parziale, legato alla connessione).
- C — browser collegato direttamente all'agente: scartato (viola ADR-004, memoria nel browser).
- D — WebSocket: scartato (bidirezionalità inutile, più complesso di SSE).

## 5. Struttura delle cartelle

```
app/
├── AGENTS.md                  regole specifiche del componente (stack, comandi, "codice Rust didattico")
├── Dockerfile                 multi-stage: node (build frontend) → rust (build backend) → runtime slim
├── frontend/                  Vite + React + TypeScript
└── backend/                   crate Rust
    ├── Cargo.toml
    ├── migrations/            migrazioni sqlx, applicate all'avvio
    ├── .sqlx/                 metadati query per build offline (se si usano le macro)
    └── src/
        ├── main.rs            avvio: config, pool DB, migrazioni, recupero messaggi interrotti, router
        ├── config.rs          variabili d'ambiente
        ├── db.rs              funzioni di accesso ai dati (nessun SQL fuori da qui)
        ├── api/               handler HTTP (conversazioni, messaggi, modelli, salute)
        ├── agente.rs          UNICO modulo che conosce il contratto con l'agente (C4)
        ├── generazione.rs     task in background: consuma eventi, inoltra, salva
        ├── errori.rs          tipo di errore dell'app → risposta HTTP JSON
        └── bin/mock_agente.rs agente finto (sezione 11)
```
Nomi dei file e suddivisione interna: [builder], purché `agente.rs` resti l'unico punto dipendente dal contratto e `db.rs` l'unico con SQL.

## 6. Modello dati (SQLite)

Identificativi: stringhe UUID v4 generate dal backend [Claude] (evitano collisioni e non rivelano conteggi; semplici da passare in URL). Date: testo ISO 8601 UTC [Claude].

### `conversazioni`
| Colonna | Tipo | Note |
|---|---|---|
| `id` | TEXT PK | UUID |
| `titolo` | TEXT NOT NULL | default "Nuova conversazione"; derivato dal primo messaggio ([[adr-005-funzionalita-interfaccia]] §3) |
| `titolo_manuale` | INTEGER NOT NULL DEFAULT 0 | 1 se rinominata: il titolo derivato non lo sovrascrive più |
| `modello_id` | TEXT NULL | modello corrente (per conversazione, [[adr-004-scelta-modello-dal-client]]) |
| `livello_ragionamento` | TEXT NULL | NULL se il modello non ragiona |
| `creata_il` | TEXT NOT NULL | |
| `aggiornata_il` | TEXT NOT NULL | aggiornata a ogni nuovo messaggio, rinomina e cambio modello |

Ordinamento elenco (UI-02 "dalla più recente"): `aggiornata_il DESC` = ultima attività [Claude].

### `messaggi`
| Colonna | Tipo | Note |
|---|---|---|
| `id` | TEXT PK | UUID |
| `conversazione_id` | TEXT NOT NULL FK → conversazioni ON DELETE CASCADE | |
| `posizione` | INTEGER NOT NULL | ordine cronologico nella conversazione (UNIQUE con conversazione_id) |
| `ruolo` | TEXT NOT NULL | `utente` \| `assistente` |
| `contenuto` | TEXT NOT NULL | testo; per l'assistente cresce durante lo streaming (vedi §8) |
| `stato` | TEXT NOT NULL | `in_corso` \| `completato` \| `errore` (per l'utente sempre `completato`) |
| `errore_codice`, `errore_messaggio` | TEXT NULL | valorizzati se `stato = errore` |
| `modello_id`, `livello_ragionamento` | TEXT NULL | effettivamente usati (solo assistente) |
| `ttft_ms`, `durata_ms` | INTEGER NULL | metriche (solo assistente) |
| `token_al_secondo` | REAL NULL | |
| `token_generati` | INTEGER NULL | |
| `creato_il` | TEXT NOT NULL | |

### `passaggi` ([[adr-006-lista-passaggi]])
| Colonna | Tipo | Note |
|---|---|---|
| `id` | TEXT PK | |
| `messaggio_id` | TEXT NOT NULL FK → messaggi ON DELETE CASCADE | solo messaggi dell'assistente |
| `posizione` | INTEGER NOT NULL | ordine cronologico |
| `tipo` | TEXT NOT NULL | `caricamento_modello` \| `lettura_prompt` \| `ragionamento` \| `strumento` \| `scrittura` |
| `stato` | TEXT NOT NULL | `in_corso` \| `ok` \| `errore` |
| `inizio_ms` | INTEGER NOT NULL | timestamp evento (dall'agente) |
| `durata_ms` | INTEGER NULL | valorizzata alla chiusura |
| `testo` | TEXT NULL | testo del ragionamento (solo `ragionamento`) |
| `strumento_nome` | TEXT NULL | solo `strumento` |
| `strumento_invocazione_id` | TEXT NULL | id che accoppia `tool_start`/`tool_end` |
| `argomenti_json` | TEXT NULL | argomenti dello strumento |
| `esito_json` | TEXT NULL | esito/sintesi restituita dall'agente in `tool_end` |

### `fonti`
| Colonna | Tipo | Note |
|---|---|---|
| `id` | TEXT PK | |
| `messaggio_id` | TEXT NOT NULL FK → messaggi ON DELETE CASCADE | |
| `posizione` | INTEGER NOT NULL | ordine/numero di citazione `[1]`, `[2]`… |
| `documento` | TEXT NOT NULL | es. "Linee guida per una sana alimentazione 2018" |
| `direttiva`, `sezione` | TEXT NULL | |
| `pagina` | INTEGER NULL | |
| `url` | TEXT NULL | collegamento, se disponibile (UI-05) |
| `chunk_id` | TEXT NULL | per tracciare COM-05 |

Lo schema di `fonti` dipende da [[contratto-risultati-ricerca]] (bozza): i campi sopra sono il minimo richiesto da UI-05 e C-T01.

## 7. API HTTP del backend (verso il browser)

Tutte sotto `/api`. JSON con `snake_case` [Claude]. Errori non-stream: `{"errore": {"codice": "...", "messaggio": "..."}}` con messaggio in italiano leggibile dall'utente.

| Metodo e percorso | Scopo | Risposte principali |
|---|---|---|
| `GET /api/salute` | stato del backend, raggiungibilità dell'agente, generazione in corso, modello di embedding ([[adr-032-avviso-modello-embedding]]) | 200 `{backend: "ok", agente: "ok" \| "irraggiungibile", generazione_attiva: id \| null, embedding: "ok" \| "non_caricato" \| "mancante" \| "sconosciuto", modello_embedding: "text-embedding-bge-m3"}` |
| `GET /api/modelli` | inoltra l'elenco modelli dell'agente | 200 elenco ([[adr-004-scelta-modello-dal-client]]); 502/504 se agente irraggiungibile → la UI mostra l'errore ma resta usabile in lettura |
| `GET /api/conversazioni` | elenco (id, titolo, aggiornata_il, modello_id) | 200 |
| `POST /api/conversazioni` | crea conversazione vuota (UI-01) | 201; se il corpo non indica un modello, usa quello della conversazione aggiornata più di recente [Claude] |
| `GET /api/conversazioni/{id}` | conversazione completa: messaggi con passaggi e fonti | 200; 404 |
| `PATCH /api/conversazioni/{id}` | rinomina e/o cambio modello e livello | 200; 404; 422 (titolo vuoto dopo trim o > 100 caratteri) |
| `DELETE /api/conversazioni/{id}` | elimina con cascata | 204; 404; 409 se la generazione in corso è di questa conversazione [Claude] |
| `POST /api/conversazioni/{id}/messaggi` | invia messaggio e riceve lo stream | `200 text/event-stream`; 404; 409 generazione già in corso nell'app (§8.3); 422 testo vuoto. Modello mancante → stream con `errore` (§8 punto 1) |
| `POST /api/conversazioni/{id}/interrompi` | pulsante «Ferma»: interrompe la risposta in corso ([[adr-031-pulsante-ferma]]) | 204; 409 se in quella conversazione non c'è una risposta in corso. Lo stream della risposta si chiude con `errore` (codice `interrotto`) e `fine` |

### 7.1 Stream verso il browser: schema di proprietà dell'app [Claude]
Lo stream verso il browser ha uno **schema proprio dell'app**, indipendente dal formato dell'agente: `agente.rs` traduce gli eventi dell'agente in questi eventi interni, che pilotano **sia** le scritture nel DB **sia** l'inoltro al browser. Così una modifica del contratto con l'agente tocca solo `agente.rs` (C4) e il frontend non cambia nemmeno passando a FastAPI (C5).

Formato SSE (`event: <tipo>` + `data: <JSON>`), letto con `fetch` + `ReadableStream` (non `EventSource`, che non supporta POST). Il frontend ignora i tipi sconosciuti.

| Evento | Dati | Quando |
|---|---|---|
| `avvio` | `{messaggio_utente_id, messaggio_assistente_id, titolo}` | subito, generato dal backend (il titolo aggiorna l'elenco al primo messaggio) |
| `passaggio_inizio` | `{passaggio_id, tipo, inizio_ms, strumento_nome?, strumento_invocazione_id?, argomenti?}` | si apre un passaggio; `passaggio_id` generato dal backend |
| `passaggio_delta` | `{passaggio_id, testo}` | pezzo di ragionamento del passaggio `ragionamento` aperto |
| `passaggio_fine` | `{passaggio_id, stato: "ok" \| "errore", durata_ms, esito?}` | si chiude un passaggio |
| `testo_delta` | `{testo}` | pezzo della risposta finale |
| `fonti` | `{fonti: [{documento, direttiva?, sezione?, pagina?, url?, chunk_id?}]}` | fonti citate |
| `metriche` | `{modello_id, livello_ragionamento?, ttft_ms?, token_al_secondo?, token_generati?, durata_ms?}` | fine risposta |
| `errore` | `{codice, messaggio}` | errore fatale del turno (messaggio in italiano per l'utente) |
| `fine` | `{stato: "completato" \| "errore"}` | ultimo evento, sempre presente |

Se l'agente è irraggiungibile, va in timeout o lo stream si chiude senza `done`, il backend genera da sé `errore` + `fine`.

### 7.2 Regole di traduzione eventi agente → eventi app (in `agente.rs`) [Claude]
Il ciclo reale dell'agente può avere più iterazioni e **strumenti eseguiti in parallelo** (il `ToolNode` di LangGraph lo fa di default; l'esempio della traccia richiede `verifica_allergeni` ×2). Regole:
1. **Passaggi di fase** (`caricamento_modello`, `lettura_prompt`, `ragionamento`, `scrittura`): al massimo **uno aperto alla volta**. Un evento `fase` chiude quello aperto e ne apre uno nuovo. L'evento `fase: strumento` dell'agente viene **ignorato**: i passaggi di strumento nascono solo da `tool_start`.
2. **Passaggi di strumento**: possono essere **aperti più di uno contemporaneamente**, ciascuno identificato dall'`invocazione_id` dell'agente. `tool_start` apre, `tool_end` con lo stesso id chiude. `tool_end` senza `tool_start` → passaggio creato già chiuso. Strumenti ancora aperti a fine stream → chiusi con `stato = errore`.
3. `thinking_delta` → accodato al passaggio `ragionamento` aperto; se non ce n'è uno, il backend lo apre implicitamente.
4. `text_delta` → sempre e solo testo della **risposta finale**. Il contratto con l'agente DEVE garantire che il testo prodotto dal modello nelle iterazioni intermedie (prima di chiamare uno strumento) arrivi come `thinking_delta` e non come `text_delta` (richiesta aggiunta in [[contratto-app-agente]]).
5. `error` dell'agente = **errore fatale del turno**. Il fallimento di un singolo strumento da cui l'agente si riprende (TC-05) NON è un `error`: arriva come `tool_end` con esito di errore e il passaggio si chiude con `stato = errore`, mentre la risposta può completarsi normalmente (richiesta aggiunta in [[contratto-app-agente]]).
6. Ordine degli eventi nel DB e nel browser = ordine di arrivo; la `posizione` del passaggio è assegnata all'apertura.

## 8. Flusso di una generazione (cuore del componente)

1. **Validazione**: conversazione esistente (404); testo non vuoto (422); **nessuna generazione attiva in tutta l'app** (409, vedi §8.3). Il modello **non** è un requisito per accettare il messaggio: se `modello_id` è NULL, il messaggio viene comunque salvato e il turno termina subito con un errore nella conversazione (codice `nessun_modello`, "Nessun modello selezionato: avvia LM Studio e scegli un modello"). Così su una macchina pulita con LM Studio spento l'utente può scrivere e vede l'errore richiesto da UI-P03 e CONS-06c, invece di un'interfaccia bloccata [Claude].
2. **Salvataggio iniziale** (una transazione): messaggio utente `completato`; messaggio assistente vuoto con `stato = in_corso`, `modello_id` e `livello_ragionamento` correnti; aggiornamento `aggiornata_il` e, se primo messaggio e `titolo_manuale = 0`, del titolo derivato.
3. **Cronologia per l'agente**: tutti i messaggi della **sola** conversazione (UI-P02), in ordine, **esclusi** il messaggio assistente appena creato e i messaggi assistente in `errore` (un errore non è una risposta del modello). Escludere un errore lascia due messaggi utente consecutivi, e alcuni template di chat in LM Studio rifiutano ruoli non alternati: per questo i **messaggi utente consecutivi vengono uniti** in uno solo, separati da una riga vuota. Si conserva l'informazione (es. un allergene dichiarato nel messaggio fallito) e l'alternanza utente/assistente è garantita [Claude]. Solo `ruolo` + `contenuto`: niente ragionamento ([[adr-004-scelta-modello-dal-client]]), niente passaggi. Troncamento: in attesa di DA-11 ([[domande-aperte]]); nel frattempo si invia tutto.
4. **Avvio task in background** (`tokio::spawn`), che possiede la connessione all'agente. Tra task e risposta HTTP c'è un canale (`mpsc`). Se il browser si disconnette, l'invio sul canale fallisce: il task **ignora l'errore e continua** a consumare e salvare.
5. **Per ogni evento** dall'agente: traduzione secondo §7.2, inoltro al browser (se ancora collegato) e aggiornamento del DB:
   - apertura/chiusura di passaggi secondo §7.2;
   - `passaggio_delta` → accumula in memoria il testo del passaggio di ragionamento;
   - `testo_delta` → accumula il testo della risposta in memoria;
   - `fonti` → inserisce le fonti;
   - `metriche` → aggiorna le metriche del messaggio;
   - `errore` → chiude con `stato = errore` tutti i passaggi aperti, messaggio in `errore`;
   - `fine` → chiude tutto.
   **Politica di scrittura** [Claude]: un passaggio si scrive nel DB **quando si chiude** (con il testo completo del ragionamento); il testo della risposta si scrive **alla fine** e, per non perdere il parziale, anche a ogni chiusura di passaggio e in caso di errore. Niente scrittura per ogni singolo token (centinaia di scritture al secondo inutili).
6. **Fine**: messaggio assistente → `completato` (o `errore`), testo finale, metriche; rimozione della conversazione dal registro delle generazioni attive (**anche in caso di panic o errore**: usare una guardia che rimuove alla distruzione, oppure un blocco che lo garantisce).
7. **Avvio del server**: ogni messaggio rimasto `in_corso` (crash/riavvio durante una generazione) → `errore` con messaggio "Risposta interrotta dal riavvio del sistema"; ogni passaggio `in_corso` → `errore`.

### 8.1 Timeout verso l'agente [Claude, valori configurabili via env]
| Timeout | Valore iniziale | Motivo |
|---|---|---|
| connessione | 5 s | agente spento → errore rapido (CONS-06c) |
| primo evento | 180 s | il caricamento JIT del modello può richiedere decine di secondi |
| inattività tra eventi | 120 s | un ragionamento lungo può non emettere testo per un po', ma emette `thinking_delta` |
| durata totale | 10 min | limite di sicurezza |
Scaduto un timeout: evento `error` (codice `timeout_agente`), salvataggio come al punto 5, `done`.

### 8.2 Cosa vede l'utente in caso di riapertura durante una generazione
Se l'utente riapre una conversazione mentre il task è ancora attivo, `GET /api/conversazioni/{id}` restituisce il messaggio assistente con `stato = in_corso` e i passaggi già chiusi. La UI mostra "Risposta in corso…" e **ricarica la conversazione ogni 2 s** finché lo stato non cambia [Claude: evita di dover riagganciare lo stream, che richiederebbe un meccanismo di broadcast]. L'invio resta disabilitato.

### 8.3 Una sola generazione alla volta in tutta l'app [Claude]
LM Studio è unico e locale: due generazioni contemporanee (magari con modelli diversi) costringerebbero a caricare un secondo modello o a scaricarne uno, con tempi imprevedibili. Quindi il registro delle generazioni attive contiene **al massimo una generazione per tutta l'app** (409 su qualsiasi conversazione mentre ce n'è una in corso).
- Frontend: lo stato "generazione in corso" è **globale**. Nelle altre conversazioni l'invio è disabilitato con la scritta "Risposta in corso in un'altra conversazione".
- Se l'utente cambia conversazione durante lo streaming, il frontend **interrompe la lettura dello stream** (il backend prosegue e salva, §8 punto 4). Tornando alla conversazione si applica §8.2.
- `GET /api/salute` include `generazione_attiva: id_conversazione | null`, così il frontend ricostruisce lo stato dopo un ricaricamento della pagina.
- Nella conversazione che genera, il pulsante «Ferma» interrompe la risposta e libera lo slot ([[adr-031-pulsante-ferma]]).

## 9. Elenco modelli e selettori

- Il frontend chiama `GET /api/modelli` all'avvio e a ogni cambio di conversazione. Struttura per modello (dal contratto): id, nome, `caricato`, `supporta_strumenti`, `ragionamento` (null o `{livelli, predefinito}`).
- **Selettore modello** nell'intestazione della conversazione:
  - modelli con `supporta_strumenti = false`: visibili, attenuati, `aria-disabled="true"`; al click/Invio/Spazio mostrano "Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida." e **non** cambiano selezione [utente];
  - modello `caricato = false`: indicazione "non in memoria: la prima risposta sarà più lenta" [Claude].
- **Selettore livello di ragionamento**: visibile solo se il modello scelto ha `ragionamento`; opzioni = `livelli`; valore iniziale = `predefinito`.
- Cambio di modello o livello → `PATCH` immediato; vale dal messaggio successivo [utente].
- Modello della conversazione assente dall'elenco → avviso "modello non più disponibile", invio bloccato finché non se ne sceglie un altro [utente]. Questo vale **solo se l'elenco è stato ottenuto correttamente**: se l'agente è irraggiungibile non si sa quali modelli esistano, quindi l'invio **resta abilitato** e l'eventuale errore compare nella conversazione (UI-P03, CONS-06c) [Claude].
- Agente irraggiungibile → selettori disabilitati con messaggio "Agente non raggiungibile"; conversazioni consultabili; invio abilitato (vedi sopra e §8 punto 1).

## 10. Frontend

- **Layout** (UI a due colonne): a sinistra pulsante "Nuova conversazione" + elenco (titolo e data, voce aperta evidenziata, menu Rinomina/Elimina con conferma); a destra intestazione (titolo, selettori), messaggi, area di inserimento.
- **Messaggi utente** allineati a destra con colore diverso; **assistente** a sinistra (UI-03).
- **Messaggio assistente**, dall'alto: lista dei passaggi ([[adr-006-lista-passaggi]]) → testo in Markdown (`react-markdown` + `remark-gfm` per le tabelle) [Claude] → fonti (UI-05: documento, direttiva/sezione, pagina, link) → riga metriche (modello, livello, primo token, tok/s, durata) → eventuale riquadro di errore.
- **Markdown sicuro**: niente HTML grezzo (default di `react-markdown`); link esterni con `target="_blank" rel="noopener noreferrer"`.
- **Inserimento** (UI-07): `textarea`; **Invio** invia, **Maiusc+Invio** va a capo [Claude]; durante la generazione campo e pulsante disabilitati e indicatore visibile (UI-04).
- **Stato**: React `useState`/`useReducer`, niente librerie di stato globale [Claude]. Il parser SSE è una funzione isolata e testata.
- **Stile**: CSS semplice (moduli CSS o un unico file), nessuna libreria di componenti [Claude]; colori e layout ispirati allo schema della traccia. Dettagli grafici: [builder].
- **Errore di rete del frontend** durante lo stream (connessione interrotta): la UI mostra "Connessione interrotta" e passa alla modalità di §8.2 (ricarica periodica), perché il backend sta comunque completando e salvando.

## 11. Agente finto (`mock_agente`)

Secondo binario del crate backend [Claude: riusa le stesse dipendenze, nessun linguaggio in più]. Implementa la versione corrente di [[contratto-app-agente]]:
- `GET /models`: 4 modelli fissi (con/senza strumenti, con/senza ragionamento, uno non caricato);
- endpoint di chat che emette **scenari scriptati** selezionati da parole chiave nel messaggio, ad esempio: risposta normale con ragionamento + 2 strumenti + fonti + metriche; caricamento modello lento; errore a metà stream; nessun evento per oltre il timeout; stream che si interrompe senza `done`.
Serve per sviluppo, test automatici e dimostrazione di UI-P03 senza LM Studio. Nel compose si attiva con un profilo dedicato (es. `docker compose --profile mock up`) [builder].

## 12. Docker e configurazione

- `app/Dockerfile` multi-stage: (1) `node` → `npm ci && npm run build`; (2) `rust` → build release del backend, con cache delle dipendenze (es. `cargo-chef`); (3) runtime `debian:bookworm-slim` con binario + `dist/` del frontend. [builder per i dettagli]
- Servizio `app` nel compose: porta `8080:8080`, volume nominato `app-data:/data`, `depends_on` agente **senza** bloccare l'avvio se l'agente non è sano (l'app deve partire comunque, CONS-06c).
- Variabili d'ambiente (in `.env.example`): `APP_PORTA` (8080), `DATABASE_URL` (`sqlite:///data/conversazioni.db`), `AGENTE_URL` (`http://agente:8000`), `TIMEOUT_CONNESSIONE_S`, `TIMEOUT_PRIMO_EVENTO_S`, `TIMEOUT_INATTIVITA_S`, `TIMEOUT_TOTALE_S`, `RUST_LOG`.
- File statici: `tower-http::services::ServeDir` con fallback su `index.html`.
- Il `docker-compose.yml` completo (agente, MCP, DB vettoriale) è di responsabilità di questo ruolo ma i servizi degli altri vengono definiti con loro ([[adr-007-monorepo]]).

## 13. Test e verifica

- **Rust, unità**: derivazione del titolo; normalizzazione degli eventi in `agente.rs`; costruzione della cronologia (esclusioni del §8 punto 3).
- **Rust, integrazione** (SQLite in memoria + `mock_agente` avviato nel test): ogni scenario del §11 produce lo stato DB atteso; 409 su invio concorrente; cascata su eliminazione; recupero dei messaggi `in_corso` all'avvio; timeout.
- **Frontend**: test del parser SSE e del reducer dei messaggi (Vitest) [Claude]; il resto si verifica a mano.
- **Verifica manuale finale**: CONS-06a (macchina pulita), CONS-06b (riavvio container), CONS-06c (LM Studio spento), UI-01..UI-07.
- Approccio TDD dove pratico (superpowers:test-driven-development).

## 14. Dipendenze dai compagni (bloccanti solo per l'integrazione, non per lo sviluppo)

| Cosa | Da chi | Riferimento |
|---|---|---|
| Schema definitivo di richiesta, eventi ed elenco modelli | Agente e strumenti | [[contratto-app-agente]], DA-10 |
| Campi definitivi delle fonti | Documenti e retrieval | [[contratto-risultati-ricerca]] |
| Politica di troncamento della cronologia | Agente e strumenti | DA-11 |
| Misura di TTFT e tok/s | Agente e strumenti | DA-16 — proposta [Claude]: le misura l'agente verso LM Studio e le invia nell'evento `metrics`; l'app non misura nulla per conto suo |
| Servizi da aggiungere al compose | tutti | DA-12, DA-13 |

## 15. Modalità di lavoro [utente]

- Il codice del componente Applicazione lo scrive **Claude**.
- **Prima di scrivere qualsiasi riga di codice**, Claude DEVE dichiarare esplicitamente all'utente che sta per iniziare la parte di codice (es. "Ora inizio a scrivere il codice: …") e cosa scriverà. Vale all'inizio dell'implementazione e a ogni ripresa dopo una pausa o una fase non di codice.
- Il piano DEVE prevedere **soste di spiegazione** dopo ogni blocco significativo: Claude spiega all'utente il codice appena scritto (cosa fa, perché è fatto così, come lo si difende alla lavagna) e aggiorna `docs/umani/` con il materiale di studio relativo. L'utente sta imparando Rust (ORG-01).
- Ordine di costruzione consigliato in vista del checkpoint del 2026-12-03 (C5): prima persistenza e API delle conversazioni, poi agente finto e streaming, poi interfaccia completa, infine Docker.

## 16. Lasciato al builder

Suddivisione interna dei moduli e dei componenti React, versioni delle librerie, stile grafico, scelta tra macro `sqlx` offline e query non verificate (purché C6 sia rispettato), meccanismo esatto della guardia sul registro delle generazioni attive, dettagli del Dockerfile, nomi delle classi CSS.
