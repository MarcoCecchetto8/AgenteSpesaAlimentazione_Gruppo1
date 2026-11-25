---
tags: [studio, docker, compose, umani]
stato: bozza
aggiornato: 2026-11-25
---

# Studio: Docker e Compose (tappa 11)

Questa pagina spiega i file della tappa 11: `app/Dockerfile`, `docker-compose.yml`, `docker-compose.mock.yml`, `.env.example` e il servizio dei file statici in `app/backend/src/app.rs`. Le regole precise sono in [[requisiti-traccia-c]] (COM-08, CONS-06); le domande ancora aperte sugli altri servizi in [[domande-aperte]]. Per i termini vedi [[glossario]].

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

LM Studio gira **sull'host**, non in Docker (vedi [[architettura]]). Dentro un container `localhost` è il container stesso, quindi per raggiungere l'host si usa il nome speciale `host.docker.internal`. Su Docker Desktop esiste già; su Linux va dichiarato con `extra_hosts: ["host.docker.internal:host-gateway"]`, che va messo nel servizio `agente` (nel compose è nel blocco commentato dell'agente: l'app non ne ha bisogno). L'app non parla direttamente con LM Studio: lo fa l'agente (ruolo Agente e strumenti), che userà questo nome; l'app parla solo con l'agente (`AGENTE_URL`).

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

## 9. Domande da lavagna
- Perché tre stadi invece di uno? (dimensione, sicurezza, tempi)
- Cosa succede ai dati con `down`? E con `down -v`? Perché?
- Perché l'app non ha `depends_on` sull'agente?
- Perché un `/api/xyz` sbagliato non restituisce `index.html`?
- Come raggiunge l'host un container? Cosa serve su Linux?
