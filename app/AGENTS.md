# AGENTS.md — Componente Applicazione (`app/`)

Valgono anche le regole comuni di `AGENTS.md` nella root del repository.

## Proprietà
- Ruolo proprietario: **Applicazione** (interfaccia web, backend, DB conversazioni, integrazione con l'agente, Docker Compose).
- Design approvato: `docs/agenti/specs/2026-11-24-applicazione-design.md`. Piano: `docs/agenti/piani/2026-11-24-applicazione-piano.md`.

## Stack
- `backend/`: Rust stabile — axum, tokio, tower-http, sqlx (SQLite), reqwest, eventsource-stream, serde, chrono, uuid, tracing, thiserror.
- `frontend/`: Node 24, Vite + React + TypeScript, react-markdown + remark-gfm; test con Vitest + Testing Library.

## Comandi (dalla root del repository)
- Test backend: `cargo test --manifest-path app/backend/Cargo.toml`
- Test frontend: `npm --prefix app/frontend run test -- --run`
- Agente finto: `cargo run --manifest-path app/backend/Cargo.toml --bin mock_agente`

## Regole del componente
1. **Annuncio prima del codice**: prima di scrivere qualsiasi codice, dichiarare esplicitamente all'utente "Ora inizio a scrivere il codice: …" e cosa verrà scritto. Vale anche a ogni ripresa dopo una fase non di codice.
2. **Soste di spiegazione**: dopo ogni blocco significativo, spiegare all'utente il codice (cosa fa, perché, come difenderlo alla lavagna) e aggiornare il materiale di studio in `docs/umani/studio-*.md`. L'utente sta imparando Rust.
3. **Codice Rust didattico**: niente trait generici elaborati, macro proprie, lifetime espliciti non necessari; commenti sul *perché* dove non è ovvio.
4. **SQL solo in `backend/src/db.rs`**, con `sqlx::query`/`query_as` + `FromRow`; **mai** le macro `query!`/`query_as!` (la build Docker non ha un DB).
5. **Il formato dell'agente è noto solo a `backend/src/agente.rs`**: il resto del codice usa gli eventi propri dell'app (`backend/src/eventi.rs`).
6. Testi mostrati all'utente: esattamente quelli elencati nel piano (Global Constraints).
7. Commit con gli ID dei requisiti soddisfatti (es. `UI-P01`).
