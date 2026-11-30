---
tags: [domande-aperte, agenti]
stato: bozza
aggiornato: 2026-11-30
---

# Domande aperte

Decisioni NON ancora prese. Un agente che incontra una di queste DEVE chiedere all'utente invece di scegliere. Quando una domanda viene risolta: spostarla in un ADR o nel documento pertinente e cancellarla da qui.

## Applicazione (utente)
Le precedenti DA-01..DA-09 sono risolte in [[adr-004-scelta-modello-dal-client]], [[adr-005-funzionalita-interfaccia]], [[adr-006-lista-passaggi]] e nel design [[2026-11-24-applicazione-design]] (stack del frontend §10, metriche mostrate §10, schema dello stream verso il browser §7.1). Ciò che dipende dai compagni è sotto.
- **DA-17** Lista dei passaggi a righe alternate. Oggi (design §7.2) la fase `ragionamento` resta aperta mentre gli strumenti lavorano, quindi nella lista il ragionamento appare come un unico passaggio che "contiene" gli strumenti. ADR-006 immagina invece righe alternate "Ragionamento → strumento → Ragionamento". Opzione: chiudere la fase aperta a ogni `tool_start`. È una modifica di §7.2 e del traduttore in `app/backend/src/agente.rs`. Vedi [[adr-009-scelte-implementazione-applicazione]].
- **ADR-009** ([[adr-009-scelte-implementazione-applicazione]]) è in stato `proposta`: le scelte prese dall'agente durante l'implementazione vanno confermate.

## Integrazione con i compagni (proposta: risolvere entro il 2026-12-01; la data precedente del 2026-11-27 è slittata)
Le guide [[brief-ruolo-agente]] e [[brief-ruolo-rag]] contengono, al § 2, una **proposta** per ciascuna di queste domande: restano aperte finché il ruolo interessato non le conferma con un ADR o nel contratto.
- **DA-10** Schema definitivo di [[contratto-app-agente]] (esiste una **proposta v0.1** concreta, già implementata dall'app, con le regole verificate nel codice) e di [[contratto-risultati-ricerca]] (proposte per punteggio, soglia, errori, `chunk_id`). **Stato (2026-11-30): contratto aggiornato, in attesa di approvazione** — il ruolo Documenti e retrieval ha aggiornato [[contratto-risultati-ricerca]] (stato `proposta`).
- **DA-11** Troncamento della cronologia quando supera il contesto del modello. Finché non è deciso, l'app invia tutta la cronologia.
- **DA-12** Trasporto MCP (stdio dentro il container agente o servizio HTTP separato) → numero di servizi nel compose. Collegata alla proposta di due server MCP in [[adr-007-monorepo]]. Proposta nelle guide: due server Streamable HTTP, `mcp-prodotti` (8001) e `mcp-linee-guida` (8002). **Stato (2026-11-30): proposta in [[adr-022-trasporto-mcp-linee-guida]] (parte `mcp-linee-guida`), in attesa di approvazione. Già integrata nel `docker-compose.yml` sulla proposta, per decisione dell'utente (ruolo Applicazione).**
- **DA-13** Quale database vettoriale (Chroma, Qdrant, pgvector, …) e dove si calcolano gli embedding (LM Studio o modello nel container). Proposta nella guida RAG: Qdrant come servizio; embedding da decidere con i compromessi scritti. **Stato (2026-11-30): proposta in [[adr-020-database-vettoriale-chroma]] (Chroma) e [[adr-021-embedding-lm-studio-bge-m3]] (embedding da LM Studio con bge-m3, modifica ADR-004), in attesa di approvazione. Già integrata nel `docker-compose.yml` sulla proposta, per decisione dell'utente; l'approvazione di ADR-021 resta necessaria perché modifica un ADR accettato.**
- **DA-14** Quale modello **consigliare** nel README e usare nella demo e nei casi di prova (deve supportare gli strumenti e girare sull'hardware disponibile). La scelta del modello in sé è dell'utente finale ([[adr-004-scelta-modello-dal-client]]).
- **DA-15** Tabella di normalizzazione allergeni utente → tag OFF (C-T03c).
- **DA-16** Misura delle metriche (TTFT, token/s). Proposta dell'app: le misura l'agente verso LM Studio e le invia nell'evento `metrics`; l'app non misura nulla per conto suo. Da confermare con il ruolo Agente.
- **DA-18** Conferma dal ruolo Agente: `ts_ms` intero in ogni evento e codici d'errore dell'evento `error` (l'agente finto usa `lm_studio_non_raggiungibile`, inventato). Parte di DA-10.

## Repository e organizzazione
- **DA-20** Repository unico deciso ([[adr-007-monorepo]]). Restano da confermare **con i compagni**: struttura delle cartelle e assegnazione di `cerca_linee_guida` (proposta: secondo server MCP in `rag/`).
- **DA-22** Quali strumenti AI usano i compagni (Claude Code, Codex, Cursor, …)? `AGENTS.md` copre i più diffusi; verificare che il loro strumento lo legga.
- **DA-23** Repository GitHub: URL deciso e primo push fatto (2026-11-28, `https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1`). Restano da verificare visibilità (consigliato privato) e collaboratori (compagni, docente).
