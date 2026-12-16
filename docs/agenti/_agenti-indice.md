---
tags: [indice, agenti]
stato: accettata
aggiornato: 2026-12-10
---

# Documentazione per agenti AI

Questa cartella è la **fonte unica di verità** del progetto. Ogni agente o subagent che lavora sul codice DEVE leggere, nell'ordine:

0. [[stato-avanzamento]] — dove siamo e come riprendere il lavoro.
1. `AGENTS.md` (root del repository; `CLAUDE.md` lo importa) — regole di comportamento e convenzioni, comuni a tutti i ruoli.
2. [[requisiti-traccia-c]] — requisiti estratti dalla traccia ufficiale, con ID tracciabili.
3. [[architettura]] — componenti, responsabilità, flusso dei dati, servizi Docker.
4. Le decisioni in `decisioni/` — vincolanti se `stato: accettata`, da confermare con l'utente se `stato: proposta`.
5. I contratti in `contratti/` — formati di scambio tra componenti. Un contratto in stato `bozza` NON va implementato come definitivo: chiedere all'utente.
6. [[domande-aperte]] — prima di prendere una decisione, verificare che non sia elencata qui come aperta. Se lo è, chiedere all'utente.

## Regole di scrittura in questa cartella
- Linguaggio tecnico e specifico. Preferire una frase in più a un'ambiguità.
- Usare MUST / SHOULD / MAY (in italiano: DEVE / DOVREBBE / PUÒ) per distinguere obblighi, raccomandazioni e opzioni.
- Ogni requisito o vincolo nuovo riceve un ID stabile; gli ID non si riusano.
- Riferirsi ai requisiti per ID (es. "soddisfa C-T04") nei commit, nei piani e nei casi di prova.

## Contenuto
- [[stato-avanzamento]]
- [[requisiti-traccia-c]]
- [[architettura]]
- Guide passo per passo per ruolo (brief): [[brief-ruolo-agente]] · [[brief-ruolo-rag]] (Applicazione: vedi il design). Un agente che lavora per il ruolo Agente o RAG DEVE seguire la propria guida.
- Decisioni: [[adr-001-stack-applicazione]] · [[adr-002-agente-http-stateless]] · [[adr-003-catalogo-off-versionato]] · [[adr-004-scelta-modello-dal-client]] · [[adr-005-funzionalita-interfaccia]] · [[adr-006-lista-passaggi]] · [[adr-007-monorepo]] · [[adr-008-relay-streaming]] · [[adr-009-scelte-implementazione-applicazione]] · [[adr-010-quattro-livelli-pensiero]] · [[adr-011-trasporto-mcp-prodotti]] · [[adr-012-normalizzazione-allergeni]] · [[adr-013-metriche-agente]] · [[adr-014-strumenti-nella-cronologia]] · [[adr-015-troncamento-cronologia]] · [[adr-016-catalogo-off-json-grezzo]] · [[adr-017-grafo-esplicito-client-openai]] · [[adr-018-fonti-dalle-citazioni]] · [[adr-020-database-vettoriale-chroma]] · [[adr-021-embedding-lm-studio-bge-m3]] · [[adr-022-trasporto-mcp-linee-guida]] · [[adr-023-chunking-e-valutazione-rag]] · [[adr-030-ingestion-automatica-compose]] · [[adr-031-pulsante-ferma]] · [[adr-032-avviso-modello-embedding]] · [[adr-033-modello-consigliato]]
- Design: [[2026-11-24-applicazione-design]] · Piano: [[2026-11-24-applicazione-piano]]
- Agente e strumenti: design [[2026-11-30-agente-design]] (approvato 2026-11-30)
- Grafica: [[2026-11-25-grafica-design]] · [[2026-11-25-grafica-piano]] · v2: [[2026-11-27-grafica-v2-design]] · [[2026-11-27-grafica-v2-piano]]
- Interfaccia (2026-11-28): presentazione [[2026-11-28-presentazione-design]] · [[2026-11-28-presentazione-piano]] · azioni nella voce [[2026-11-28-voce-azioni-design]] · [[2026-11-28-voce-azioni-piano]] · esempi, ricerca, copia [[2026-11-28-esempi-cerca-copia-design]] · [[2026-11-28-esempi-cerca-copia-piano]]
- Contratti: [[contratto-app-agente]] · [[contratto-risultati-ricerca]]
- Valutazione: [[benchmark-agente]] — 20 domande, criteri di punteggio, linea di base e regole BM-01..05 (rifare il benchmark quando il ruolo Agente chiude il lavoro)
- [[domande-aperte]]
- `specs/` — design approvati · `piani/` — piani di implementazione
