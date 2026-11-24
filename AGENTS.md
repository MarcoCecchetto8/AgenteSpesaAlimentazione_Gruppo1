# AGENTS.md — Istruzioni comuni per tutti gli agenti AI del gruppo

Progetto finale ITS, **Traccia C — Assistente per la spesa e l'alimentazione**. Repository unico del gruppo (vedi `docs/agenti/decisioni/adr-007-monorepo.md`). Queste istruzioni valgono per **qualsiasi** agente AI usato da **qualsiasi** membro del gruppo.

## Regola principale

**Chiedi sempre all'utente in caso di dubbi, e fagli notare quando una sua scelta non è coerente o non è ottimale per il suo caso specifico.**
Non colmare le lacune in silenzio con supposizioni: se una decisione cambia ciò che viene costruito, chiedi. Se una scelta contrasta con i requisiti, con decisioni già prese (ADR) o con i vincoli del progetto (scadenza, presentazione alla lavagna, modello locale), dillo esplicitamente, spiega perché e proponi un'alternativa.

## Prima di lavorare

1. **Chiarisci per quale ruolo stai lavorando.** Se dal contesto non è evidente, chiedilo all'utente:
   | Ruolo | Cartella | Responsabilità |
   |---|---|---|
   | Applicazione | `app/` + `docker-compose.yml` | interfaccia web (React), backend (Rust + Axum), DB conversazioni (SQLite), integrazione con l'agente, Docker Compose |
   | Agente e strumenti | `agente/` | grafo dell'agente (Python + LangGraph, servizio HTTP), prompt, server MCP, strumenti sul catalogo Open Food Facts |
   | Documenti e retrieval | `rag/` | acquisizione e pulizia del corpus CREA 2018, chunking, metadati, embedding, indicizzazione, strumento di ricerca |
2. Leggi `docs/agenti/stato-avanzamento.md` (dove siamo, come riprendere), poi `docs/agenti/_agenti-indice.md` e i documenti che indica: requisiti con ID, architettura, decisioni (ADR), contratti, domande aperte.
3. Se esiste, leggi l'`AGENTS.md` della cartella del componente su cui lavori.

## Confini tra componenti

- **Non modificare cartelle di altri ruoli** se il tuo utente non te lo chiede esplicitamente.
- Tutto ciò che attraversa due componenti passa dai **contratti** in `docs/agenti/contratti/`. Ordine obbligatorio: proporre la modifica al contratto → farla approvare dal gruppo → implementare. Un contratto in stato `bozza` non va implementato come definitivo.
- Se una scelta è elencata in `docs/agenti/domande-aperte.md`, **non decidere da solo**: chiedi.
- Codice semplice e leggibile: ogni membro deve saper spiegare **ogni** parte del sistema alla lavagna (requisito ORG-01).

## Documentazione (vault Obsidian in `docs/`, solo file .md)

Punto di ingresso: `docs/00-indice.md`.

| Cartella | Lettore | Stile |
|---|---|---|
| `docs/agenti/` | agenti AI | tecnico, preciso, normativo (DEVE / DOVREBBE / PUÒ). Meglio 20 parole in più che un'ambiguità. Requisiti con ID (`COM-xx`, `C-xx`, `UI-xx`, `CONS-xx`, `TC-xx`) |
| `docs/umani/` | membri del gruppo | didattico: spiega il *perché*, con esempi; serve a studiare e a prepararsi alla presentazione |

Convenzioni obbligatorie:
1. **Fonte unica di verità**: requisiti, contratti e decisioni stanno solo in `docs/agenti/`. `docs/umani/` li spiega e li collega con wikilink, senza ricopiarli. Se un fatto cambia, si aggiorna solo in `docs/agenti/` e si sistemano i collegamenti.
2. **Wikilink Obsidian** `[[nome-file]]` per ogni riferimento interno. Nomi file **unici in tutto il vault**, in kebab-case, senza spazi (niente due `README.md` dentro `docs/`).
3. Frontmatter YAML in ogni file con almeno `tags`, `stato` (`bozza` | `proposta` | `accettata` | `superata`) e `aggiornato` (data ISO).
4. Ogni decisione architetturale va in un ADR in `docs/agenti/decisioni/` (`adr-NNN-titolo.md`). Decisa da un umano → `accettata`; proposta da un agente e non ancora confermata → `proposta`. Un ADR che ne modifica un altro lo dichiara, e quello vecchio rimanda al nuovo.
5. Le domande irrisolte vanno in `docs/agenti/domande-aperte.md`; una volta risolte si spostano nell'ADR o nel documento pertinente e si cancellano da lì.
6. Spec di design in `docs/agenti/specs/YYYY-MM-DD-<tema>-design.md`; piani di implementazione in `docs/agenti/piani/`.
7. Nei commit e nei piani cita gli ID dei requisiti soddisfatti (es. "UI-P03").
8. Lingua: italiano. Identificatori di codice e nomi degli strumenti come da traccia (`cerca_prodotto`, `verifica_allergeni`, `cerca_linee_guida`).

## Vincoli di progetto da non dimenticare

- Consegna **2026-12-16**; il sistema si avvia con `docker compose up` su una macchina pulita (CONS-06a).
- Il modello gira in **LM Studio sull'host** (≥ 0.4.8), fuori da Docker; i container lo raggiungono via `host.docker.internal`.
- **Nessuna chiamata a Open Food Facts a runtime**: si usa il catalogo locale versionato (ADR-003).
- Fuori perimetro: autenticazione, utenti, profili, autorizzazioni, pubblicazione online (COM-09).
