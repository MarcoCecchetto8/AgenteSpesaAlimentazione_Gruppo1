---
tags: [piano, applicazione, interfaccia, barra-laterale]
stato: accettata
aggiornato: 2026-11-28
---

# Rinomina ed elimina «nella voce» — piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** «•••» trasforma la voce della barra in una riga di azioni (matita, cestino, ✕), con conferma di eliminazione e rinomina dentro la riga; sparisce lo scroll causato dal menu e sparisce `window.confirm`.

**Architecture:** `VoceConversazione` passa da due booleani (`menuAperto`, `inRinomina`) a un solo stato `modo: "riposo" | "azioni" | "conferma" | "rinomina"`; ogni modo disegna la riga in modo diverso, sempre nel flusso (nessun `position: absolute` dentro `.gruppi`). Esc e click fuori riportano a `"riposo"`. Stili nel solito `stili.css`.

**Tech Stack:** React 19 + TypeScript, Vitest + Testing Library (`userEvent`), CSS puro.

**Spec:** [[2026-11-28-voce-azioni-design]] (`docs/agenti/specs/2026-11-28-voce-azioni-design.md`). Riferimento visivo: `.impeccable/reference/bozza-voce-azioni.html`, opzione **B**.

## Global Constraints
- Nomi accessibili: «Menu conversazione» (•••), «Rinomina» (matita), «Elimina» (cestino nella riga di azioni), «Chiudi» (✕ nella riga di azioni), «Annulla» ed «Elimina» (conferma), «Nuovo titolo» (campo), «Salva» (✓), «Annulla» (✕ del campo). Gruppo della conferma: `role="group"` con `aria-label` «Eliminare la conversazione «<titolo>»?».
- Testi visibili: «Eliminare?», «Annulla», «Elimina», «Invio per salvare · Esc per annullare».
- Focus: apertura azioni → matita; conferma → «Annulla»; rinomina → campo con testo selezionato; chiusura con Esc/✕/Annulla/click fuori → «•••» della stessa voce; dopo un salvataggio riuscito → titolo della voce.
- Esc: `stopPropagation()` (su telefono il pannello ascolta Esc sulla finestra). Click fuori: ascolto `pointerdown` su `document` attivo solo quando `modo !== "riposo"`, che ignora i click dentro la voce (usare un ref sulla `<li>` e `event.composedPath()` o `contains`).
- Validazione invariata: `validaTitolo` (non vuoto dopo trim, ≤ 100 caratteri) ed errore del backend mostrato sotto il campo; resta in rinomina finché non riesce.
- Icone nuove in `Icona.tsx`: `"matita"` e `"cestino"` (stesso tratto delle altre, viewBox 20×20); ✓ e ✕ usano le esistenti `"spunta"` e `"croce"`.
- Colori (token): pulsanti a icona 40 px tondi, hover `color-mix(in srgb, currentColor 12%, transparent)`; cestino `--errore`, ma sulla voce aperta (`.voce-aperta`, fondo `--selezione`) prende `currentColor`; riga di conferma fondo `color-mix(in srgb, var(--errore) 14%, var(--barra))`, testo `--su-barra`; «Elimina» pieno `--errore` con testo chiaro nel tema chiaro e scuro nel tema scuro (contrasto AA); campo: fondo `--superficie-piena`, testo `--testo`, anello `box-shadow: 0 0 0 2px var(--accento)`, raggio 12 px. Errori sotto il campo: `--errore` solo se il contrasto con `--barra` è ≥ 4.5:1 in entrambi i temi, altrimenti `--su-barra` (annotare il calcolo in un commento).
- Vincoli di [[2026-11-27-grafica-v2-design]] §11: un solo `stili.css`, nessuna libreria, ogni `@media` dopo la regola base che modifica, commenti in italiano spiegabili alla lavagna; rimuovere le regole CSS di `.voce-menu` non più usate. Commit con ID requisiti (UI-01, UI-02) e riga `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
1. **Ultima voce di un elenco lungo:** aprire azioni/conferma/rinomina non deve far crescere lo scroll di `.gruppi` né uscire dalla vista — verifica nel browser (Task 2).
2. **Due voci:** aprire «•••» su una seconda voce chiude la prima (una sola trasformata) — test in Task 1.
3. **Rinomina con titolo non valido o errore del backend:** resta nel campo con il messaggio, il ✕ annulla senza salvare — test in Task 1.
4. **Eliminazione annullata:** «Annulla», Esc o click fuori non chiamano `suElimina` — test in Task 1.
5. **Voce aperta (fondo mango/giallo):** icone e cestino leggibili in entrambi i temi — verifica nel browser (Task 2).

---

### Task 1: `VoceConversazione` con i quattro modi

**Files:**
- Modify: `app/frontend/src/componenti/VoceConversazione.tsx`, `app/frontend/src/componenti/Icona.tsx` (+ `Icona.test.tsx` se elenca i nomi), `app/frontend/src/stili.css` (regole `.voce*`, `.errore-voce`, focus della barra)
- Create: `app/frontend/src/componenti/VoceConversazione.test.tsx`
- Test: `app/frontend/src/componenti/BarraLaterale.test.tsx` (aggiornare i test di rinomina e focus al nuovo flusso)

**Interfaces:**
- Props di `VoceConversazione` invariate (`conversazione`, `aperta`, `nomeModello`, `suApri`, `suRinomina: (titolo) => Promise<void>`, `suElimina: () => void`); `validaTitolo` resta esportata.
- Classi CSS: `.voce-azioni` (riga di azioni), `.voce-conferma` (riga di conferma), `.voce-rinomina` (campo), `.pulsante-icona` (pulsanti tondi 40 px), `.pericolo` (cestino), `.suggerimento-voce` (riga «Invio per salvare…»).

- [ ] **Step 1: Write the failing tests** in `VoceConversazione.test.tsx`:
  - «••• mostra Rinomina, Elimina e Chiudi e mette il focus su Rinomina».
  - «Chiudi ed Esc tornano a riposo e rimettono il focus su •••».
  - «Elimina chiede conferma: compare il gruppo «Eliminare la conversazione «Prima»?» con il focus su Annulla; Elimina chiama suElimina una volta».
  - «conferma annullata con Annulla, con Esc e con un click fuori: suElimina non viene chiamato».
  - «Rinomina: campo «Nuovo titolo» con il testo selezionato; Invio salva il titolo ripulito; ✓ Salva fa lo stesso; dopo il salvataggio il focus è sul titolo».
  - «Rinomina con titolo vuoto: messaggio «Il titolo non può essere vuoto», resta nel campo; ✕ Annulla esce senza salvare».
  - «errore del backend (suRinomina rifiuta): il messaggio compare sotto il campo».
  - «window.confirm non viene mai chiamato» (spy).
  - In `BarraLaterale.test.tsx`: «aprire ••• su una seconda voce chiude la prima» e aggiornamento dei test esistenti che usavano il vecchio menu.
- [ ] **Step 2: Run** `cd app/frontend && npx vitest run src/componenti/VoceConversazione.test.tsx src/componenti/BarraLaterale.test.tsx` — Expected: FAIL.
- [ ] **Step 3: Implement** il componente (stato `modo`, ref sulla `<li>` e sul pulsante «•••», effetto per il click fuori, gestione del focus con un effetto sul cambio di `modo`) e le icone `matita`/`cestino`.
- [ ] **Step 4: Write the CSS** secondo Global Constraints, ispirandosi all'opzione B della bozza; rimuovere `.voce-menu*`; aggiornare la regola di focus della barra per i fondi pieni (campo di rinomina) e per la riga di conferma.
- [ ] **Step 5: Run** i test mirati, poi `npx vitest run` e `npm run build` — Expected: tutto verde.
- [ ] **Step 6: Commit** `feat(app): rinomina ed elimina dentro la voce, senza scroll né finestra del browser (UI-01, UI-02)`.

### Task 2: Verifica nel browser e documenti

**Files:**
- Modify: `docs/umani/studio-frontend.md` (sezione breve: perché un elemento assoluto dentro un contenitore con `overflow: auto` lo allunga; lo stato `modo` al posto di più booleani; 2 domande da lavagna), `DESIGN.md` (voce della barra: azioni nella riga), `docs/agenti/stato-avanzamento.md`, `docs/agenti/specs/2026-11-27-grafica-v2-design.md` (§5: rimando a [[2026-11-28-voce-azioni-design]])

- [ ] **Step 1:** ricostruire i container (`docker compose -f docker-compose.yml -f docker-compose.lmstudio.yml up --build -d`) e, con Playwright (script nello scratchpad), su un elenco di almeno 12 voci a 1440×900 e 390×844 (pannello aperto), temi chiaro e scuro: aprire azioni, conferma e rinomina sull'**ultima** voce e sulla voce aperta; misurare `scrollHeight` di `.gruppi` prima e dopo. Expected: la differenza è al massimo l'altezza della riga «Invio per salvare…» in rinomina, 0 negli altri modi; tutto visibile; cestino e icone leggibili sulla voce aperta.
- [ ] **Step 2:** una sola tornata di correzioni per quanto emerge, poi `npx vitest run` e `npm run build`.
- [ ] **Step 3:** aggiornare i documenti elencati.
- [ ] **Step 4: Commit** `docs: azioni nella voce, materiale di studio e stato (UI-01, ORG-01)` (includere `.impeccable/reference/bozza-voce-azioni.html` e lo spec della voce se non ancora versionati).
