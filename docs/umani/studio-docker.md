---
tags: [studio, docker, compose, umani]
stato: bozza
aggiornato: 2026-12-10
---

# Studio: Docker e Compose (tappa 11)

Questa pagina spiega i file della tappa 11: `app/Dockerfile`, `docker-compose.yml`, `docker-compose.mock.yml`, `.env.example` e il servizio dei file statici in `app/backend/src/app.rs`; il § 9 aggiunge i servizi del RAG (2026-11-30). Le regole precise sono in [[requisiti-traccia-c]] (COM-08, CONS-06); le domande ancora aperte sugli altri servizi in [[domande-aperte]]. Per i termini vedi [[glossario]].

## 1. Cosa vogliamo ottenere

COM-08: `docker compose up` avvia tutto, su una macchina pulita. Per la nostra parte questo significa **un solo container** (`app`) che contiene il backend Rust *e* l'interfaccia React già compilata: il backend serve le API sotto `/api/...` e, per tutto il resto, i file del frontend.

## 2. Il Dockerfile a tre stadi (multi-stage)

Un Dockerfile *multi-stage* ha più righe `FROM`; ognuna apre uno **stadio** con il proprio sistema di base. Alla fine l'immagine è solo l'ultimo stadio; dai precedenti si copiano file con `COPY --from=...`.

| Stadio | Base | Cosa fa |
|---|---|---|
| 1 `frontend` | `node:24-bookworm-slim` | `npm ci && npm run build`: da React a `dist/` (HTML, JS, CSS) |
| 2 `backend` | `rust:1-bookworm` | `cargo build --release --bins`: compila `app` (server) e `mock_agente` |
| 3 finale | `debian:bookworm-slim` | solo i due binari, `dist/` come `/app/static` e `ca-certificates` |

**Perché tre stadi?** Node e il compilatore Rust pesano centinaia di MB e servono solo per costruire. Nell'immagine finale ci sono solo i file da eseguire: la nostra misura è **circa 146 MB** (l'immagine `rust` da sola supera 1 GB). Meno spazio, meno superficie di attacco, download più veloce.

Dettagli da saper spiegare:
- **Cache dei livelli**: copiamo prima `package.json` e `package-lock.json`, poi il codice. Finché le dipendenze non cambiano, Docker riusa il livello di `npm ci`.
- **`npm ci`** (non `npm install`): installa esattamente le versioni del lock file, quindi la build è ripetibile.
- **`--mount=type=cache`** nello stadio Rust: BuildKit tiene da parte il registro delle dipendenze di cargo e la cartella `target` tra una build e l'altra, quindi dopo la prima volta si ricompila solo il nostro codice. Poiché quella cartella non entra nell'immagine, i binari si copiano fuori (`cp ... /out/`) **nello stesso `RUN`**. Abbiamo scelto questa strada e non `cargo-chef` perché è più corta da spiegare.
- **Niente DB in fase di build**: usiamo `sqlx::query` e non le macro `query!`, che avrebbero richiesto un database durante la compilazione. Le migrazioni invece sono incorporate nel binario da `sqlx::migrate!`.
- **Contesto di build = cartella `app/`** (`build: ./app` nel compose), con `app/.dockerignore` che esclude `target`, `node_modules`, `dist`, `*.db`: senza, Docker copierebbe gigabyte inutili.
- `ENV DATABASE_URL=sqlite:///data/conversazioni.db`: tre slash = percorso assoluto `/data/...`, cioè dentro il volume.

## 3. I file statici nel backend

In `app.rs` il router registra prima le rotte `/api/...`, poi `fallback_service(ServeDir ...)`. `ServeDir` serve i file che esistono in `APP_CARTELLA_STATICA` (`/app/static` nel container); se il file non esiste risponde con `index.html`, così un URL come `/conversazione/abc` ricaricato nel browser non dà 404 ma lascia lavorare il frontend.

Attenzione al caso opposto: un `/api/qualcosa` sbagliato **non** deve restituire `index.html` (il frontend riceverebbe HTML al posto di JSON). Per questo c'è la rotta jolly `/api/{*resto}` che risponde 404 nel formato `{"errore": {"codice": "non_trovato", ...}}`. Le rotte esatte hanno la precedenza sul jolly. Il test è `app/backend/tests/statici.rs`.

## 4. Il compose

- **`ports: "127.0.0.1:8080:8080"`**: indirizzo e porta dell'host : porta del container. Legando l'host a `127.0.0.1` la pagina si apre solo dal tuo computer: l'app non ha autenticazione (COM-09) e salva dati sensibili come le allergie, quindi non va esposta alla rete locale. Per una dimostrazione da un altro dispositivo cambia in `"8080:8080"` (tutte le interfacce) e poi ripristina.
- **Volume nominato `app-data:/data`**: vedi sezione 5.
- **`env_file` con `required: false`**: se esiste un `.env` viene letto, altrimenti si va avanti con i default. Attenzione: le variabili di `env_file` **sovrascrivono** i `ENV` del Dockerfile. Per questo in `.env.example` `APP_CARTELLA_STATICA` è commentata: se la attivassimo con `./static` l'interfaccia non si troverebbe più nel container.
- **`restart: unless-stopped`**: riparte dopo un crash o un riavvio di Docker.
- **Nessun `depends_on` sull'agente**: se l'app aspettasse un agente sano, con l'agente spento non partirebbe e non potrebbe mostrare "Agente non raggiungibile" (CONS-06c).
- I servizi `agente`, `mcp-*`, `vectordb` sono **commentati**: appartengono agli altri ruoli e dipendono da DA-12 e DA-13.

## 5. Volumi: perché i dati sopravvivono a `down` ma non a `down -v`

Il filesystem di un container è **effimero**: `docker compose down` rimuove i container e con loro i file scritti dentro. Un **volume nominato** invece è gestito da Docker *fuori* dal container; il container lo monta in `/data`. Quindi:

- `docker compose down`: container e rete rimossi, **volume intatto**, quindi al successivo `up` il database SQLite c'è ancora (CONS-06b);
- `docker compose down -v`: rimuove anche i volumi, conversazioni perse.

Il volume si chiama `<cartella>_app-data`, qui `progetto_finale_traccia4_app-data` (`docker volume ls`).

## 6. `host.docker.internal` e LM Studio

LM Studio gira **sull'host**, non in Docker (vedi [[architettura]]). Dentro un container `localhost` è il container stesso, quindi per raggiungere l'host si usa il nome speciale `host.docker.internal`. Su Docker Desktop esiste già; su Linux va dichiarato con `extra_hosts: ["host.docker.internal:host-gateway"]`, che sta nel servizio `agente`, nei servizi RAG (che chiedono gli embedding a LM Studio) e, dal 2026-12-10, anche in `app`. La chat con LM Studio la fa solo l'agente; l'app gli chiede soltanto l'elenco dei modelli, per avvisare se manca il modello di embedding ([[adr-032-avviso-modello-embedding]]).

## 7. Il file di override per l'agente finto

Compose può unire più file: `-f docker-compose.yml -f docker-compose.mock.yml`. Il secondo **aggiunge** il servizio `mock-agente` (stessa immagine, ma `command: ["/app/mock_agente"]` al posto del server) e **aggiunge** `AGENTE_URL=http://mock-agente:8000` al servizio `app`. Dentro la rete di compose i servizi si trovano per nome. Così si prova tutta l'interfaccia senza LM Studio e senza l'agente vero; per usare quello vero basta non passare il secondo file.

## 8. Come rifare le verifiche CONS-06 alla lavagna

Dalla root del repository. Sono i comandi eseguiti per la verifica.

**(a) Avvio da zero con l'agente finto**
```
docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build -d
curl localhost:8080/                      # restituisce index.html
curl localhost:8080/api/salute            # {"agente":"ok","backend":"ok",...}
curl -s -XPOST localhost:8080/api/conversazioni -H 'content-type: application/json' -d '{"modello_id":"m-completo"}'
curl -N -XPOST localhost:8080/api/conversazioni/<ID>/messaggi -H 'content-type: application/json' -d '{"testo":"Ciao","modello_id":"m-completo"}'   # eventi SSE fino a "fine"
curl -i localhost:8080/api/inesistente    # 404 con JSON non_trovato
```
La prima build compila Rust: servono alcuni minuti.

**(b) Le conversazioni sopravvivono al riavvio**
```
# crea due conversazioni, poi:
docker compose -f docker-compose.yml -f docker-compose.mock.yml down      # SENZA -v
docker compose -f docker-compose.yml -f docker-compose.mock.yml up -d
curl localhost:8080/api/conversazioni     # entrambe presenti
```

**(c) Senza agente: l'app non si blocca**
```
docker compose -f docker-compose.yml -f docker-compose.mock.yml down
docker compose -f docker-compose.yml up -d
curl localhost:8080/api/salute            # "agente":"irraggiungibile"
curl -i localhost:8080/api/modelli        # 502 agente_non_raggiungibile
curl -N -XPOST localhost:8080/api/conversazioni/<ID>/messaggi ...   # eventi: errore + fine, poi il backend risponde ancora
```
Nell'interfaccia: "Agente non raggiungibile" e, inviando un messaggio, errore dentro la conversazione; il resto resta usabile.

Pulizia: `docker compose -f docker-compose.yml -f docker-compose.mock.yml down` (con `-v` si cancella anche il volume).

## 9. I servizi del RAG nel compose (2026-11-30)

Dal 2026-11-30 il `docker-compose.yml` avvia anche la parte Documenti e retrieval. Decisioni: [[adr-020-database-vettoriale-chroma]], [[adr-021-embedding-lm-studio-bge-m3]], [[adr-022-trasporto-mcp-linee-guida]], [[adr-030-ingestion-automatica-compose]]. Formato dei risultati: [[contratto-risultati-ricerca]].

**Chi parla con chi.** L'app **non** parla con il RAG. La catena è: app → agente → `mcp-linee-guida` → `vectordb`, e LM Studio calcola gli embedding. Le fonti arrivano all'app già pronte, nell'evento `sources` dell'agente. Per questo il backend Rust non è cambiato: `FonteDati` e la tabella `fonti` avevano già i campi giusti.

| Servizio | Cosa fa | Resta acceso? |
|---|---|---|
| `vectordb` | database vettoriale Chroma; l'indice sta nel volume `chroma-data` | sì |
| `ingest-linee-guida` | legge il PDF, lo divide in chunk, calcola gli embedding e li scrive in Chroma | **no**: fa il lavoro e termina |
| `mcp-linee-guida` | server MCP con lo strumento `cerca_linee_guida` su `http://mcp-linee-guida:8002/mcp` | sì |

**Tre idee nuove rispetto al servizio `app`:**

1. **Healthcheck + `condition: service_healthy`.** `depends_on` da solo aspetta solo che il container *parta*, non che il programma dentro sia *pronto*. Con l'healthcheck Docker interroga Chroma ogni 5 s (`/api/v2/heartbeat`) e lo marca `healthy`; i servizi RAG partono solo dopo. L'immagine di Chroma non ha `curl`, quindi la richiesta HTTP si scrive a mano con `bash` e `/dev/tcp`.
2. **Un servizio che termina.** `ingest-linee-guida` ha `restart: "no"` e finisce con `Exited (0)`: non è un guasto. Può girare a ogni `up` perché è **idempotente**: se l'indice è già aggiornato se ne accorge in pochi secondi e non fa nulla. Se fallisce (per esempio con LM Studio spento) esce con `Exited (1)` e il resto continua (CONS-06c). Nessuno dipende da lui: `mcp-linee-guida` parte subito e, finché l'indice non c'è, risponde `indice_non_pronto`.
3. **Blocco comune `x-rag-comune` (ancora YAML).** Indicizzazione e ricerca DEVONO usare lo stesso modello di embedding e la stessa collezione, altrimenti i vettori non sono confrontabili. Le impostazioni si scrivono una volta sola:
   ```yaml
   x-rag-comune: &rag-comune     # le chiavi x-... Compose le ignora; &nome dà un nome al blocco
     build: { context: ., dockerfile: rag/Dockerfile }
     environment: { CHROMA_HOST: vectordb, ... }
   services:
     mcp-linee-guida:
       <<: *rag-comune           # <<: *nome copia qui il blocco
   ```
   Il risultato si vede con `docker compose config`, che stampa il compose "espanso".

**`environment` contro `env_file`.** Entrambi i servizi RAG leggono il `.env` della radice, ma `CHROMA_HOST: vectordb` è scritto in `environment`, che vince: anche se qualcuno copia nel `.env` il valore `chroma` di `rag/.env.example`, il nome giusto resta quello del servizio.

**Contesto di build `.`.** L'immagine RAG si costruisce dalla radice del repository (non da `./rag`) perché deve copiare anche il PDF da `data/linee-guida/`.

**Prove da rifare alla lavagna** (senza toccare LM Studio):
```
docker compose up -d --wait vectordb mcp-linee-guida
docker compose ps                         # vectordb (healthy), mcp-linee-guida running
docker compose logs ingest-linee-guida    # dopo un `docker compose up`: esito dell'indicizzazione
docker compose run --rm ingest-linee-guida python -m rag.ingest --reset   # ricostruzione forzata
```

## 10. L'agente e `mcp-prodotti` nel compose (2026-12-10)

Dal 2026-12-10 il blocco commentato in fondo al compose è diventato due servizi veri, copiati dalla proposta del ruolo Agente (`agente/docker-compose.agente.yml`). Decisioni: [[adr-011-trasporto-mcp-prodotti]], [[adr-003-catalogo-off-versionato]].

| Servizio | Cosa fa | Chi lo chiama |
|---|---|---|
| `agente` | grafo LangGraph, servizio HTTP su 8000 (`/health`, `/models`, `/chat`) | l'app (`AGENTE_URL=http://agente:8000`, il default) |
| `mcp-prodotti` | server MCP con `cerca_prodotto`, `verifica_allergeni`, `confronta_prodotti` su 8001 | l'agente (`MCP_PRODOTTI_URL`) |

La catena completa diventa: **browser → app → agente → (LM Studio, `mcp-prodotti`, `mcp-linee-guida` → `vectordb`)**.

**Due idee da saper spiegare:**

1. **Una immagine, due servizi.** `agente` e `mcp-prodotti` hanno lo stesso `build: ./agente` e lo stesso `image: assistente-agente:locale`: Compose la costruisce una volta. Cambia solo il comando di avvio: `mcp-prodotti` ha `command: ["python", "-m", "mcp_prodotti.server"]`. È lo stesso trucco del nostro `mock-agente`, che usa l'immagine dell'app con un altro binario.
2. **Il catalogo come volume in sola lettura.** `./data/off:/data/off:ro`: il JSON versionato nel repository entra nel container senza essere copiato nell'immagine, e `:ro` impedisce al server di modificarlo. Nessuna chiamata a Open Food Facts mentre il sistema gira (ADR-003).

**Nessun `depends_on` tra agente e server MCP**, come tra app e agente: se uno strumento non risponde l'agente lo dice nella risposta (COM-06) invece di impedire l'avvio (CONS-06c).

**L'agente ponte non c'è più.** Era un piccolo programma Rust (`ponte.rs`) che inoltrava la chat a LM Studio senza strumenti, per provare l'interfaccia prima dell'agente vero. Era in un commit dedicato, quindi si è tolto con `git revert 46edb2e`: un nuovo commit che fa l'opposto di quello vecchio, senza riscrivere la storia.

**Avvio con un doppio clic.** `avvia.bat` (Windows) e `avvia.sh` (Linux/macOS) nella radice non aggiungono niente al sistema: chiamano `docker compose up -d --build` con qualche controllo intorno (Docker acceso? LM Studio risponde?), poi interrogano `/api/salute` ogni 2 secondi finché l'app risponde e aprono il browser. Il requisito resta `docker compose up` (CONS-06a): lo script è solo una comodità. Dettaglio da saper spiegare: i `.bat` devono avere fine riga CRLF, altrimenti `cmd.exe` può sbagliare i salti `goto`; per questo in `.gitattributes` c'è `*.bat text eol=crlf`, come `*.sh text eol=lf` per gli script Linux.

**Prova alla lavagna:**
```
docker compose config --services     # app, agente, mcp-prodotti, vectordb, ingest-linee-guida, mcp-linee-guida
docker compose up -d --build
docker compose ps                     # tutti running, ingest-linee-guida Exited (0) o (1)
```

## 11. Domande da lavagna
- Perché tre stadi invece di uno? (dimensione, sicurezza, tempi)
- Cosa succede ai dati con `down`? E con `down -v`? Perché?
- Perché l'app non ha `depends_on` sull'agente?
- Perché un `/api/xyz` sbagliato non restituisce `index.html`?
- Come raggiunge l'host un container? Cosa serve su Linux?
- Perché l'app non parla con Chroma? Da dove arrivano le fonti?
- Che differenza c'è tra `depends_on` semplice e `condition: service_healthy`?
- Perché `ingest-linee-guida` risulta `Exited (0)` e va bene così? Cosa succede se LM Studio è spento?
- A cosa serve il blocco `x-rag-comune`?
- Perché `agente` e `mcp-prodotti` usano la stessa immagine? Cosa cambia tra i due?
- Perché il catalogo è montato con `:ro`?
- Come si toglie un commit già pubblicato senza riscrivere la storia?
