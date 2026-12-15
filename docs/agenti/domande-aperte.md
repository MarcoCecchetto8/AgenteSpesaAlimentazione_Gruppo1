---
tags: [domande-aperte, agenti]
stato: bozza
aggiornato: 2026-12-15
---

# Domande aperte

Decisioni NON ancora prese. Un agente che incontra una di queste DEVE chiedere all'utente invece di scegliere. Quando una domanda viene risolta: spostarla in un ADR o nel documento pertinente e cancellarla da qui.

## Applicazione (utente)
Le precedenti DA-01..DA-09 sono risolte in [[adr-004-scelta-modello-dal-client]], [[adr-005-funzionalita-interfaccia]], [[adr-006-lista-passaggi]] e nel design [[2026-11-24-applicazione-design]] (stack del frontend §10, metriche mostrate §10, schema dello stream verso il browser §7.1). Ciò che dipende dai compagni è sotto.
- **DA-17** Lista dei passaggi a righe alternate. Oggi (design §7.2) la fase `ragionamento` resta aperta mentre gli strumenti lavorano, quindi nella lista il ragionamento appare come un unico passaggio che "contiene" gli strumenti. ADR-006 immagina invece righe alternate "Ragionamento → strumento → Ragionamento". Opzione: chiudere la fase aperta a ogni `tool_start`. È una modifica di §7.2 e del traduttore in `app/backend/src/agente.rs`. Vedi [[adr-009-scelte-implementazione-applicazione]].
- **ADR-009** ([[adr-009-scelte-implementazione-applicazione]]) è in stato `proposta`: le scelte prese dall'agente durante l'implementazione vanno confermate.

## Integrazione con i compagni
**Risolte il 2026-12-10** (approvazione del gruppo comunicata dall'utente del ruolo Applicazione):
DA-10 e DA-18 → [[contratto-app-agente]] `accettata` (v0.1 + proposta del ruolo Agente: campo `strumenti`, 12 codici d'errore, `ts_ms` intero) e [[contratto-risultati-ricerca]] `accettata`;
DA-11 → [[adr-015-troncamento-cronologia]]; DA-12 → [[adr-011-trasporto-mcp-prodotti]] e [[adr-022-trasporto-mcp-linee-guida]] (servizi `mcp-prodotti` e `mcp-linee-guida` nel `docker-compose.yml`);
DA-13 → [[adr-020-database-vettoriale-chroma]] e [[adr-021-embedding-lm-studio-bge-m3]]; DA-15 → [[adr-012-normalizzazione-allergeni]]; DA-16 → [[adr-013-metriche-agente]].

- **DA-14** Quale modello **consigliare** nel README e usare nella demo e nei casi di prova (deve supportare gli strumenti e girare sull'hardware disponibile). La scelta del modello in sé è dell'utente finale ([[adr-004-scelta-modello-dal-client]]). **Stato (2026-12-02): metodo deciso dal ruolo Agente**, fase 1 del Task 14 chiusa: candidati per la fase 2 Qwen3 30B A3B 2507, gpt-oss-20b (`low`), Qwen3 4B 2507 (`valutazione/agente/riepilogo.md`). La scelta si fa dopo la fase 3, con il gruppo; tutti i membri hanno lo stesso PC (solo processore, 48 GB di RAM). **Proposta dell'utente (ruolo Agente, 2026-12-15): `openai/gpt-oss-20b`, livello di ragionamento `low`, temperatura 0.7**, da confermare con il gruppo. Motivi: il più veloce (prima parola in circa 3 s, circa 35 s per caso, contro 18 s e 90 s di qwen3-30b), 12 GB di memoria, chiama quasi sempre gli strumenti; i suoi errori (codici inventati, numeri aggiunti, consigli per le patologie) sono stati ridotti dai controlli nel codice (spec breve § 5.11–5.13): ✅/🟡/❌ 9/2/2 e 8/3/2 contro 5/4/4 della fase 2. Nel README va scritto come modello **consigliato e provato**: l'utente può sceglierne un altro dall'interfaccia (ADR-004) e i controlli valgono per qualunque modello, ma un modello che non chiama gli strumenti (come qwen3-4b) risponde a memoria e il codice può solo segnalarlo. Conferma finale dopo la fase 3.

## Agente e strumenti (utente del ruolo Agente)
- **DA-19** Nodi in più nel grafo dell'agente: **router** (prima della risposta: il modello classifica la richiesta — prodotti / linee guida / fuori ambito — e riceve solo strumenti e prompt pertinenti) e/o **revisore** (dopo la risposta: controllo contro i risultati degli strumenti). Non valutati nel brainstorming: [[adr-017-grafo-esplicito-client-openai]] sceglie solo come costruire il ciclo modello ↔ strumenti, con instradamento deterministico (COM-02). Emersa il 2026-12-01 nella prova del Task 13: con il catalogo spento `liquid/lfm2-24b-a2b` inventa l'esito di `verifica_allergeni` senza chiamarlo (TC-05 fallito due volte). Compromessi:
  - router con il modello: prompt più corto e meno strumenti (primo token più veloce, meno confusione nei modelli piccoli, fuori ambito TC-07 gestibile prima) contro una chiamata in più a turno (10–30 s su questo PC), errori di classificazione, domande combinate (TC-03) da gestire;
  - revisore con il modello: in conflitto con lo **streaming** del [[contratto-app-agente]] (il testo già mostrato non si ritira: bisognerebbe trattenere la risposta o aggiungere un avviso in coda), tempi raddoppiati, poco affidabile se rivede lo stesso modello debole;
  - controllo **deterministico** dopo la risposta (come già per le fonti in [[adr-018-fonti-dalle-citazioni]]), es. avviso «nessun dato verificato in questo turno» se nessuno strumento ha avuto successo: nessun costo di modello.
  - **Orientamento dell'utente (2026-12-01)**: un router forse ha senso, un revisore no. **Quando decidere**: nel Task 14, sui dati (modello e prompt scelti; se TC-05/06/07 falliscono ancora). Se si aggiunge un nodo: ADR nuovo che modifica ADR-017 e revisione della specifica. Vincolo: consegna il 2026-12-16.
- **DA-24** Strumento per gli ingredienti (`dettagli_prodotto` o simile) che restituisca al modello il testo degli ingredienti, per domande come «che cosa contiene?» o «ci sono conservanti?». Oggi il testo è nel catalogo ma lo usa solo `verifica_allergeni` al suo interno; i risultati lo escludono per tenere breve il contesto ([[2026-11-30-agente-design]] § 7.1 e § 11.3). Vincolo: **non** servirebbe a decidere sugli allergeni, che restano a `verifica_allergeni` (C-T03a, [[adr-012-normalizzazione-allergeni]]); i testi di OFF sono spesso in altre lingue o letti con l'OCR. Se si fa, si aggiorna nello stesso cambio la riga del prompt su ciò che l'assistente può fare. **Stato (2026-12-15): idea dell'utente, non pianificata**; da valutare dopo la fase 3.

## Repository e organizzazione
DA-20 **risolta il 2026-12-10**: struttura delle cartelle di [[adr-007-monorepo]] in uso (`app/`, `agente/`, `rag/`, `data/`), `cerca_linee_guida` nel server MCP di `rag/` ([[adr-022-trasporto-mcp-linee-guida]]), catalogo al ruolo Agente ([[adr-016-catalogo-off-json-grezzo]]).
- **DA-22** Quali strumenti AI usano i compagni (Claude Code, Codex, Cursor, …)? `AGENTS.md` copre i più diffusi; verificare che il loro strumento lo legga.
- **DA-23** Repository GitHub: URL deciso e primo push fatto (2026-11-28, `https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1`). Restano da verificare visibilità (consigliato privato) e collaboratori (compagni, docente). **2026-11-30:** il repository è **pubblico** (comunicato dall'utente del ruolo Agente); lo User-Agent dello script del catalogo usa il suo URL come contatto.
