# Immagine dell'applicazione (COM-08). Contesto di build: la cartella `app/`
# (vedi `build: ./app` in docker-compose.yml), quindi i percorsi qui sotto
# sono relativi ad `app/`.
#
# Tre stadi ("multi-stage"): gli strumenti pesanti (Node, compilatore Rust)
# servono solo per costruire e NON finiscono nell'immagine finale, che
# contiene solo i file che servono per eseguire. Risultato: immagine piccola.

# ---------------------------------------------------------------------------
# Stadio 1: frontend. Node serve solo per compilare React in file statici.
# ---------------------------------------------------------------------------
FROM node:24-bookworm-slim AS frontend
WORKDIR /frontend
# Copiamo prima SOLO i file delle dipendenze: finché non cambiano, Docker
# riusa la cache e `npm ci` non viene rieseguito a ogni modifica del codice.
COPY frontend/package.json frontend/package-lock.json ./
# `npm ci` installa esattamente le versioni del lock file (build ripetibile).
RUN npm ci
COPY frontend/ ./
# Produce la cartella `dist/` (HTML + JS + CSS).
RUN npm run build

# ---------------------------------------------------------------------------
# Stadio 2: backend. Compila in modalità release i due programmi del crate:
# `app` (il server) e `mock_agente` (l'agente finto per le dimostrazioni).
# ---------------------------------------------------------------------------
FROM rust:1-bookworm AS backend
WORKDIR /build
COPY backend/ ./
# Le due `--mount=type=cache` sono cartelle di cache gestite da BuildKit che
# restano tra una build e l'altra: il registro delle dipendenze scaricate e la
# cartella `target` dei file compilati. Così, dopo la prima volta, si ricompila
# solo il nostro codice. Il contenuto della cache NON entra nell'immagine, per
# questo copiamo i binari fuori da `target` con `cp` nello stesso comando.
# `--locked`: usa esattamente le versioni di Cargo.lock (build ripetibile, come `npm ci`).
# Le query sqlx non usano le macro `query!`: la build non ha bisogno di un DB.
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/build/target \
    cargo build --release --locked --bins \
    && mkdir /out \
    && cp target/release/app /out/backend \
    && cp target/release/mock_agente /out/mock_agente \
    && cp target/release/agente_ponte /out/agente_ponte

# ---------------------------------------------------------------------------
# Stadio 3: immagine finale, solo il necessario per eseguire.
# ---------------------------------------------------------------------------
FROM debian:bookworm-slim
# ca-certificates: certificati radice, utili se un giorno serviranno chiamate https.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir /data
WORKDIR /app
COPY --from=backend /out/backend /out/mock_agente /out/agente_ponte /app/
COPY --from=frontend /frontend/dist /app/static
# Cartella dei file statici e database SQLite nel volume montato su /data
# (tre slash dopo "sqlite:" = percorso assoluto /data/conversazioni.db).
ENV APP_CARTELLA_STATICA=/app/static \
    DATABASE_URL=sqlite:///data/conversazioni.db
EXPOSE 8080
# Di default parte il server; il compose dell'agente finto cambia il comando.
CMD ["/app/backend"]
