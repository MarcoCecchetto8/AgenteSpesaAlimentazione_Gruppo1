---
tags: [domande-aperte, agenti]
stato: bozza
aggiornato: 2026-11-24
---

# Domande aperte

Decisioni NON ancora prese. Un agente che incontra una di queste DEVE chiedere all'utente invece di scegliere. Quando una domanda viene risolta: spostarla in un ADR o nel documento pertinente e cancellarla da qui.

## Applicazione (utente)
- **DA-01** Streaming: deciso che è sempre attivo, che il thinking compare se il modello lo supporta e che è salvato e comprimibile ([[adr-004-scelta-modello-dal-client]]). Resta aperto solo il formato esatto degli eventi → [[contratto-app-agente]]
- **DA-02** Metriche: quali esattamente (TTFT, token/s, token totali, durata totale, numero di iterazioni dell'agente?) e chi le misura. Il TTFT misurato dall'agente (verso LM Studio) è diverso da quello percepito nel browser.
- **DA-05** Frontend: Vite + TypeScript? Libreria di rendering Markdown (es. `react-markdown` + `remark-gfm` per le tabelle)? Libreria di stile?

## Integrazione con i compagni
- **DA-10** Schema definitivo di [[contratto-app-agente]] e [[contratto-risultati-ricerca]].
- **DA-11** Troncamento della cronologia quando supera il contesto del modello.
- **DA-12** Trasporto MCP (stdio dentro il container agente o servizio HTTP separato) → numero di servizi nel compose. Collegata alla proposta di due server MCP in [[adr-007-monorepo]].
- **DA-13** Quale database vettoriale (Chroma, Qdrant, pgvector, …) e dove si calcolano gli embedding (LM Studio o modello nel container).
- **DA-14** ~~Quale modello~~ → risolto: lo sceglie l'utente ([[adr-004-scelta-modello-dal-client]]). Resta da decidere **quale modello consigliare** nel README e da usare nella demo e nei casi di prova (deve supportare gli strumenti e girare sull'hardware disponibile).
- **DA-16** Come misurare il TTFT: dall'agente verso LM Studio (preciso sul modello) o dal backend app verso il browser (quello percepito)? Entrambi?
- **DA-15** Tabella di normalizzazione allergeni utente → tag OFF (C-T03c).

## Repository e organizzazione
- **DA-20** Risolto: repository unico condiviso, vault incluso ([[adr-007-monorepo]]). Restano da confermare **con i compagni**: struttura delle cartelle proposta e assegnazione di `cerca_linee_guida` (proposta: secondo server MCP in `rag/`).
- **DA-22** Quali strumenti AI usano i compagni (Claude Code, Codex, Cursor, …)? `AGENTS.md` copre i più diffusi; verificare che il loro strumento lo legga.
