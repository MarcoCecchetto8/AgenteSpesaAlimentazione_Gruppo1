---
tags: [squadra, onboarding, umani]
stato: bozza
aggiornato: 2026-11-24
---

# Guida per la squadra

Benvenuti nel repository del progetto finale. Questa pagina vi porta, in dieci minuti, da "ho appena clonato" a "so cosa devo fare". Le regole precise stanno nella cartella degli agenti; qui le spieghiamo.

## 1. Il progetto in due minuti
Costruiamo un **assistente in chat** che aiuta a scegliere prodotti alimentari confezionati (Traccia C). Sa:
- confrontare valori nutrizionali e Nutri-Score di prodotti presi da un **catalogo locale** di Open Food Facts;
- verificare gli **allergeni** che l'utente ha dichiarato nella conversazione;
- rispondere a domande di educazione alimentare **citando le Linee guida CREA 2018**.

La regola d'oro della traccia: **il modello non deve inventare**. Dati e citazioni arrivano dagli strumenti; se l'informazione manca, l'assistente lo dice.

Il percorso completo di una domanda, passo per passo: [[panoramica-progetto]]. Tutti i requisiti con il loro codice (es. `C-T03`): [[requisiti-traccia-c]].

## 2. Chi fa cosa

| Ruolo | Cartella | Il vostro brief |
|---|---|---|
| Applicazione | `app/` | [[2026-11-24-applicazione-design]] |
| Agente e strumenti | `agente/` | [[brief-ruolo-agente]] |
| Documenti e retrieval | `rag/` | [[brief-ruolo-rag]] |

Alla lavagna **ognuno deve saper spiegare ogni parte**, non solo la propria (requisito ORG-01). Per questo la documentazione è condivisa.

## 3. Come è organizzata la documentazione
- Aprite **`docs/` come vault in Obsidian** (non la root del repository, che conterrà migliaia di file di codice e dipendenze).
- `docs/agenti/` è la **fonte di verità**: requisiti, decisioni (ADR), contratti tra componenti, design, piani. È scritta in modo tecnico e preciso, perché la leggono gli assistenti AI.
- `docs/umani/` **spiega** quelle cose a noi: perché, con esempi. Non ricopia le regole: le collega con i `[[wikilink]]`. Così un requisito si aggiorna in un posto solo.
- Ogni file ha in testa uno `stato`: `bozza`, `proposta` (qualcuno l'ha proposto, va confermato), `accettata` (deciso), `superata`.

## 4. Se usate un assistente AI
Il file `AGENTS.md` nella root contiene le regole comuni ed è letto automaticamente da Claude Code, Codex, Cursor, Copilot e altri. Le regole principali:
- l'assistente **chiede** in caso di dubbio e **segnala** le scelte incoerenti con il progetto;
- deve sapere **per quale ruolo** state lavorando (ditelo voi all'inizio);
- **non tocca le cartelle degli altri ruoli**;
- prima di cambiare qualcosa tra due componenti, propone la modifica al **contratto**.

Quando create la vostra cartella (`agente/` o `rag/`), aggiungete un vostro `AGENTS.md` con stack, comandi e regole del componente (esempio: `app/AGENTS.md`).

## 5. Le regole d'oro del lavoro insieme
1. **Un branch per ruolo** (`feat/agente`, `feat/rag`, `feat/applicazione`); in `main` si entra con una pull request, solo con cose funzionanti.
2. **Contratti prima del codice**: se la vostra modifica cambia cosa ricevono o mandano gli altri, aggiornate prima il file in `docs/agenti/contratti/` e avvisate il gruppo.
3. **Decisioni scritte**: ogni scelta tecnica importante diventa un ADR in `docs/agenti/decisioni/` (copiate la forma di quelli esistenti).
4. **Dubbi scritti**: quello che non è ancora deciso va in [[domande-aperte]]; quando lo decidete, toglietelo da lì e scrivetelo nel posto giusto.
5. **Nei commit citate i requisiti** soddisfatti (es. `feat(rag): filtro per direttiva (C-D04)`).

## 6. Cosa è già deciso
Spiegazione semplice di ogni decisione: [[decisioni-spiegate]]. In breve:
- l'app è React + Rust + SQLite, un solo container;
- l'**agente non ha memoria**: riceve a ogni domanda tutta la conversazione dall'app ([[adr-002-agente-http-stateless]]);
- l'**utente sceglie il modello** tra quelli installati in LM Studio; quelli che non sanno usare strumenti sono disattivati ([[adr-004-scelta-modello-dal-client]]);
- **streaming sempre attivo**, con fasi, ragionamento e strumenti mostrati in una lista di passaggi ([[adr-006-lista-passaggi]]);
- **un solo repository** per tutti ([[adr-007-monorepo]]).

## 7. Cosa serve da voi, adesso
Proposte da confermare o cambiare **entro il 27 novembre** (data proposta), perché l'app ne dipende per l'integrazione:

**Ruolo Agente e strumenti** ([[brief-ruolo-agente]]):
- leggere e approvare o modificare la **proposta v0.1** del formato in [[contratto-app-agente]];
- confermare che il **catalogo OFF** viene scaricato una volta e salvato nel repository ([[adr-003-catalogo-off-versionato]]);
- decidere come espone il server MCP (DA-12).

**Ruolo Documenti e retrieval** ([[brief-ruolo-rag]]):
- confermare i campi dei risultati di ricerca in [[contratto-risultati-ricerca]];
- scegliere database vettoriale e modello di embedding (DA-13).

**Insieme**:
- confermare la struttura delle cartelle e la proposta di **due server MCP** (uno per i prodotti in `agente/`, uno per le linee guida in `rag/`) in [[adr-007-monorepo]];
- scegliere il **modello da consigliare** per demo e casi di prova (DA-14).

## 8. Calendario

| Data | Cosa |
|---|---|
| 27 novembre *(proposta)* | contratti concordati |
| 3 dicembre | checkpoint backend Rust |
| entro 10 dicembre *(proposta)* | sistema integrato e casi di prova TC-01..TC-07 eseguiti |
| 16 dicembre | consegna e presentazione |
