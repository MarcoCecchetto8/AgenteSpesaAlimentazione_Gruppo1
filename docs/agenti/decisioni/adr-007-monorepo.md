---
tags: [adr, decisione, repository, organizzazione]
stato: accettata
aggiornato: 2026-11-24
---

# ADR-007 — Repository unico (monorepo) per tutto il gruppo

## Decisione (dell'utente, 2026-11-24)
- Questa cartella è il **repository Git unico** del gruppo: contiene tutti i componenti, il `docker-compose.yml`, la documentazione e i dati versionati (CONS-01).
- La documentazione in `docs/agenti/` e le istruzioni per agenti (`AGENTS.md`) servono a **collegare i componenti** e a **dire agli agenti AI di tutti i membri come lavorare**. Valgono quindi per ogni ruolo, non solo per Applicazione.

## Struttura delle cartelle (proposta di Claude, da confermare con i compagni)
```
/
├── AGENTS.md              istruzioni comuni per qualsiasi agente AI (fonte)
├── CLAUDE.md              importa AGENTS.md (per Claude Code)
├── README.md              documento di consegna (CONS-03)
├── docker-compose.yml
├── .env.example
├── docs/                  vault Obsidian (solo .md, niente codice)
├── app/                   ruolo Applicazione: frontend/ (React) + backend/ (Rust) + AGENTS.md
├── agente/                ruolo Agente e strumenti: agente LangGraph, server MCP prodotti, script catalogo OFF + AGENTS.md
├── rag/                   ruolo Documenti e retrieval: ingestion, indicizzazione, strumento di ricerca + AGENTS.md
├── data/                  dati versionati: corpus (PDF linee guida), catalogo OFF (ADR-003)
└── valutazione/           casi di prova e rapporto di valutazione (CONS-04, CONS-05)
```

## Regole di proprietà
- Ogni cartella di componente ha un **ruolo proprietario**. Un agente che lavora per un ruolo NON DEVE modificare cartelle di altri ruoli senza che il suo utente umano l'abbia esplicitamente chiesto.
- Le modifiche che toccano più componenti passano **prima** dai contratti in `docs/agenti/contratti/`: si aggiorna il contratto, si avvisa il gruppo, poi si implementa.
- `docs/`, `docker-compose.yml`, `README.md`, `AGENTS.md` root sono **condivisi**. `docker-compose.yml` è di responsabilità del ruolo Applicazione, ma ogni ruolo propone le modifiche per il proprio servizio.

## Istruzioni per agenti: `AGENTS.md` + `CLAUDE.md`
- I compagni potrebbero non usare Claude Code. `AGENTS.md` è la convenzione letta da più strumenti (es. Codex, Cursor, Copilot); `CLAUDE.md` contiene solo `@AGENTS.md` (import supportato da Claude Code), così le istruzioni esistono **una volta sola**.
- `AGENTS.md` root: regole comuni, neutre rispetto al ruolo.
- `app/AGENTS.md`, `agente/AGENTS.md`, `rag/AGENTS.md`: regole specifiche del componente (stack, comandi, vincoli), lette dagli agenti quando lavorano in quella cartella. Saranno create quando si inizializzano i componenti.

## Questione aperta per i compagni (proposta)
- **Chi possiede `cerca_linee_guida`?** La traccia assegna "strumento di ricerca" al ruolo Documenti e retrieval e "server MCP" al ruolo Agente. Proposta: **due server MCP** (COM-03 richiede "almeno uno"): `mcp-prodotti` in `agente/` (`cerca_prodotto`, `verifica_allergeni`, `confronta_prodotti`) e `mcp-linee-guida` in `rag/` (`cerca_linee_guida`). Confini di proprietà netti, ciascuno testabile da solo. Vedi DA-12 in [[domande-aperte]].
