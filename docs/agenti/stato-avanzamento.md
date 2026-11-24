---
tags: [stato, avanzamento, ripresa, agenti]
stato: accettata
aggiornato: 2026-11-24
---

# Stato di avanzamento e istruzioni di ripresa

Documento da leggere **per primo** in una nuova sessione o chat che riprende il lavoro. Aggiornarlo a ogni cambio di fase.

## Dove siamo (2026-11-24)

| Area | Stato |
|---|---|
| Requisiti della traccia | trascritti con ID in [[requisiti-traccia-c]] |
| Decisioni | ADR 001–008 in `decisioni/` (tutti `accettata`, tranne parti marcate `proposta` in ADR-002, ADR-003, ADR-007) |
| Design componente Applicazione | **approvato** dall'utente: [[2026-11-24-applicazione-design]] |
| Piano componente Applicazione | **approvato**: [[2026-11-24-applicazione-piano]] (Task 0–11) |
| Task 0 (Git, `.gitignore`, `app/AGENTS.md`) | **completato** (commit `5d2b098`, `0daafbb`) |
| Documentazione per la squadra | **completata**: `README.md`, [[guida-squadra]], [[brief-ruolo-agente]], [[brief-ruolo-rag]], proposta v0.1 in [[contratto-app-agente]] (commit `8fc8a62`) |
| Ambiente | Rust installato (cargo 1.100.0, toolchain MSVC, VS Build Tools 14.44) e verificato con un programma di prova; Node 24, Docker 29, Git 2.56 presenti; **`gh` (GitHub CLI) non installato** |
| Task 1–11 (codice) | **non iniziati** |
| Push su GitHub | **non fatto**: nessun remote; l'utente deve creare un repository vuoto e fornire l'URL |
| Parte RAG | sospesa per decisione dell'utente (non la sviluppa il ruolo Applicazione); il brief resta valido |

Branch: `main` (documentazione) e `feat/applicazione` (allineato a `main`; qui va il codice dell'app).

## Prossimo passo: Task 1 del piano

Regole vincolanti per chi riprende (da design §15, `app/AGENTS.md`, scelte dell'utente):
1. **Prima di scrivere qualsiasi codice**, dire esplicitamente all'utente: "Ora inizio a scrivere il codice: …" e cosa verrà scritto.
2. **Modalità di esecuzione scelta dall'utente: un agente per tappa** — skill `superpowers:subagent-driven-development` sul piano [[2026-11-24-applicazione-piano]]: un implementer per task, un revisore per task, revisione finale dell'intero branch.
3. Dopo ogni task: l'implementer aggiorna il materiale di studio `docs/umani/studio-*.md`; chi coordina scrive all'utente una breve spiegazione in chat e prosegue senza attendere.
4. Lavorare sul branch `feat/applicazione`, non su `main`.
5. **`cargo` può non essere nel PATH** delle shell aperte prima dell'installazione: usare `$USERPROFILE/.cargo/bin/cargo.exe` (bash) oppure `$env:USERPROFILE\.cargo\bin\cargo.exe` (PowerShell).
6. Registro di avanzamento del piano (non versionato): `.superpowers/sdd/2026-11-24-applicazione-piano/progress.md`. Contiene la tabella del controllo preliminare e le decisioni prese prima del Task 1. In particolare:
   - titolo: si considerano i primi 51 caratteri e si taglia all'ultimo spazio con indice ≤ 50 (il test d'esempio resta "…quale biscotto…");
   - `tests/comune` espone anche `avvia_mock_con_ritardo(ritardo_ms: u64) -> String`.

## In sospeso, fuori dal codice
- **Push su GitHub**: serve l'URL di un repository vuoto (consigliato privato, con i compagni ed eventualmente il docente come collaboratori). Pushare `main` e `feat/applicazione`; il login a GitHub lo fa l'utente.
- **Cartella `agent/` e `agent.zip`** nella root: creati dall'utente, non versionati, contengono copie di `AGENTS.md`, `CLAUDE.md`, `README.md`. Non includerli nei commit; l'utente decide se eliminarli.
- **Conferme dai compagni** (proposta: entro il 2026-11-27): formato v0.1 di [[contratto-app-agente]], [[contratto-risultati-ricerca]], struttura delle cartelle e due server MCP ([[adr-007-monorepo]]), domande DA-10..DA-16 in [[domande-aperte]].
- **Checkpoint 2026-12-03**: Task 3 completato (creazione, elenco e lettura delle conversazioni su SQLite), altrimenti fallback FastAPI ([[adr-001-stack-applicazione]]).
