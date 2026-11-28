---
tags: [indice, moc]
stato: accettata
aggiornato: 2026-11-28
---

# Indice del progetto — Traccia C

Vault Obsidian del progetto finale "Assistente agentico con recupero documentale", **Traccia C — Spesa e alimentazione**. Consegna: **2026-12-16**.

## Appena arrivato? → [[guida-squadra]]
Chi fa cosa, come far lavorare la tua AI, calendario.

## Per gli agenti AI → [[_agenti-indice]]
Specifiche tecniche, requisiti con ID, contratti tra componenti, decisioni (ADR), guide passo per passo dei ruoli. Fonte unica di verità.

## Per noi umani → [[_umani-indice]]
Spiegazioni, glossario, perché abbiamo scelto cosa. Materiale di studio per la presentazione.

## Stato attuale → dettagli e istruzioni di ripresa in [[stato-avanzamento]]
- **Applicazione**: completa, unita in `main` e pubblicata su GitHub (interfaccia React, backend Rust, SQLite, Docker; agente finto e agente ponte temporaneo verso LM Studio).
- **Agente e strumenti**: da sviluppare → [[brief-ruolo-agente]].
- **Documenti e retrieval**: da sviluppare → [[brief-ruolo-rag]].
- Contratti in attesa di conferma dai compagni: [[contratto-app-agente]] (proposta v0.1), [[contratto-risultati-ricerca]].
- Decisioni accettate: [[adr-001-stack-applicazione]], [[adr-004-scelta-modello-dal-client]], [[adr-005-funzionalita-interfaccia]], [[adr-006-lista-passaggi]], [[adr-007-monorepo]], [[adr-008-relay-streaming]], [[adr-010-quattro-livelli-pensiero]].
- Proposte in attesa di conferma: [[adr-002-agente-http-stateless]], [[adr-003-catalogo-off-versionato]], [[adr-009-scelte-implementazione-applicazione]].
- Questioni aperte: [[domande-aperte]].
