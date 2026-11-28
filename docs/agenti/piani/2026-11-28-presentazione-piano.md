---
tags: [piano, applicazione, interfaccia, animazione]
stato: accettata
aggiornato: 2026-11-28
---

# Animazione di presentazione «Il capolettera» — piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** all'apertura l'app mostra la «A» capolettera che si disegna (4,5 s la prima volta, 1,3 s le volte dopo), poi svanisce; il click sul nome nella barra la fa ripartire lunga.

**Architecture:** un componente React `Presentazione` (strato fisso sopra l'app, SVG + animazioni CSS in `stili.css`) montato da `App`; `App` decide la versione da `localStorage` (`presentazione-vista`) e la fa ripartire su richiesta della `BarraLaterale` rimontando il componente con una `key` nuova. Lo smontaggio è a timer, non ad `animationend`.

**Tech Stack:** React 19 + TypeScript + Vite, Vitest + Testing Library (timer finti), CSS puro.

**Spec:** [[2026-11-28-presentazione-design]] (`docs/agenti/specs/2026-11-28-presentazione-design.md`). Riferimento visivo: bozza approvata `capolettera-v2.html`, da versionare in `.impeccable/reference/bozza-presentazione.html` (Task 3).

## Global Constraints
- Versione lunga **4500 ms**, breve **1300 ms**; chiusura anticipata (click / Esc) con dissolvenza **200 ms**; attesa massima dei caratteri **800 ms**. Le costanti TS e le durate CSS hanno gli stessi valori, con un commento che le collega.
- Tempi CSS lunga: «A» tracciata e riempita 0–2,2 s; lettere da 2,0 s, +55 ms ciascuna (durata 0,35 s); svolazzo 2,6–3,7 s; dissolvenza dello strato 3,8–4,5 s.
- Tempi CSS breve: «A» cresce già piena 0–0,45 s; lettere da 0,2 s, +15 ms ciascuna (durata 0,2 s); svolazzo 0,5–0,85 s; dissolvenza 0,9–1,3 s.
- Movimento ridotto: niente tracciamento, cascata né svolazzo animato; nome completo subito; dissolvenza 0,9–1,3 s; durata 1300 ms anche alla prima apertura.
- Chiave `localStorage` `presentazione-vista`, valore `"1"`, sempre via `leggiPreferenza` / `salvaPreferenza`; si salva all'avvio della versione lunga.
- SVG `viewBox="0 0 640 260"`: «A» `x=20 y=200`, `font-size` 190, IM Fell French Canon, `--accento`; «ssistente culinario» `x=154 y=200`, `font-size` 46, EB Garamond 500, `--testo`; svolazzo `d="M175 222 C 260 238, 380 214, 470 226 S 590 236, 615 212 c 8 -8 -4 -16 -10 -8"`, `stroke: var(--selezione)`.
- Strato: `position: fixed; inset: 0; z-index: 50`, fondo `--fondo`, `aria-hidden="true"`, SVG largo `min(92vw, 640px)`.
- Nome nella barra: `<button>` con testo visibile «Assistente culinario», `aria-describedby` verso un testo nascosto «Rivedi la presentazione»; bersaglio ≥ 44 px; focus visibile.
- Vincoli di [[2026-11-27-grafica-v2-design]] §11: un solo `stili.css` con token, nessuna libreria, ogni `@media` dopo la regola base che modifica, commenti in italiano spiegabili alla lavagna. Commit con ID requisiti e riga `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
1. **Caratteri che non arrivano** (rete bloccata, `document.fonts` assente come in jsdom): l'animazione parte comunque entro 800 ms — test in Task 1.
2. **`localStorage` che lancia eccezioni**: si vede la lunga, nessun errore, l'app funziona — test in Task 2.
3. **Click sul nome durante una presentazione già in corso**: riparte da zero, un solo timer attivo, si chiude una volta sola — test in Task 2.
4. **Componente smontato prima della fine** (cambio di `key`, chiusura): nessun timer resta acceso, `suFine` non viene chiamato dopo lo smontaggio — test in Task 1.
5. **Movimento ridotto alla prima apertura**: dura 1300 ms ma la chiave viene salvata comunque (la prossima volta resta breve) — test in Task 2.

---

### Task 1: Componente `Presentazione` e stili

**Files:**
- Create: `app/frontend/src/componenti/Presentazione.tsx`, `app/frontend/src/componenti/Presentazione.test.tsx`
- Modify: `app/frontend/src/stili.css` (nuova sezione «Presentazione» in fondo, dopo le sezioni esistenti)

**Interfaces:**
- Produces:
  - `export type VersionePresentazione = "lunga" | "corta";`
  - `export const DURATA_MS: Record<VersionePresentazione, number>` = `{ lunga: 4500, corta: 1300 }`; `export const CHIUSURA_MS = 200;` `export const ATTESA_CARATTERI_MS = 800;`
  - `export function versioneIniziale(vista: string | null): VersionePresentazione` → `"corta"` solo se `vista === "1"`.
  - `export function Presentazione(props: { versione: VersionePresentazione; movimentoRidotto: boolean; suFine: () => void }): JSX.Element`
  - Markup: radice `<div className="presentazione" aria-hidden="true" data-versione={versione} data-stato={"attesa" | "in-corso" | "chiusa"}>` con classe aggiuntiva `ridotto` se `movimentoRidotto`; dentro l'SVG con `<text className="lettera">A</text>`, `<text className="resto">` con una `<tspan>` per lettera (spazio → ` `) e `style={{ "--i": indice }}`, `<path className="svolazzo">`.

- [ ] **Step 1: Write the failing tests** in `Presentazione.test.tsx` (con `vi.useFakeTimers()` e `document.fonts` assente):
  - `versioneIniziale(null)` → `"lunga"`; `versioneIniziale("1")` → `"corta"`; `versioneIniziale("x")` → `"lunga"`.
  - «senza document.fonts parte subito»: dopo il render (e `act`) `data-stato="in-corso"`.
  - «la lunga chiama suFine dopo 4500 ms, non prima»: a 4499 ms non chiamato, a 4500 ms una volta.
  - «la breve chiama suFine dopo 1300 ms».
  - «movimento ridotto: dura 1300 ms anche se lunga, e ha la classe ridotto».
  - «Esc chiude: data-stato chiusa, poi suFine dopo 200 ms» (e non di nuovo a 4500 ms).
  - «click sullo strato chiude» (stessa verifica di Esc).
  - «caratteri lenti: con document.fonts.load che non si risolve mai, parte dopo 800 ms» (stub di `document.fonts` con `load: () => new Promise(() => {})`; prima di 800 ms `data-stato="attesa"`).
  - «smontato prima della fine: suFine non viene chiamato» (`unmount()` a 1000 ms, avanza a 10 s).
  - «le lettere sono 19 tspan con --i da 0 a 18».
- [ ] **Step 2: Run** `cd app/frontend && npx vitest run src/componenti/Presentazione.test.tsx` — Expected: FAIL (modulo inesistente).
- [ ] **Step 3: Implement `Presentazione.tsx`.** Stato `fase: "attesa" | "in-corso" | "chiusa"`. Effetto 1: attende `Promise.all([document.fonts.load('1em "IM Fell French Canon"'), document.fonts.load('500 1em "EB Garamond"')])` in gara con un timer di `ATTESA_CARATTERI_MS`; se `document.fonts` non esiste passa subito a `"in-corso"`; un flag `attivo` nel cleanup evita aggiornamenti dopo lo smontaggio. Effetto 2 (quando `fase === "in-corso"`): timer di `movimentoRidotto ? DURATA_MS.corta : DURATA_MS[versione]` → `suFine()`; ascolto `keydown` su `window` per `Escape`; cleanup che toglie timer e ascolto. Chiusura (Esc o `onClick` sulla radice): `fase = "chiusa"` e timer di `CHIUSURA_MS` → `suFine()`, annullando il timer principale. `suFine` va chiamato al massimo una volta (ref).
- [ ] **Step 4: Add the CSS section** in `stili.css` (commenti in italiano; durate come in Global Constraints): `.presentazione` (strato fisso, `display: grid; place-items: center`, fondo `--fondo`, `cursor: pointer`); `.presentazione svg { width: min(92vw, 640px); overflow: visible; }`; prima di `in-corso` lettera, lettere e svolazzo invisibili; keyframes `traccia` (stroke-dashoffset 1400→0 con `fill-opacity` 0 fino al 75%), `cresci`, `appari`, `traccia-svolazzo` (600→0), `esci` (opacity 0, `scale(1.03)`, `blur(4px)`); regole `[data-stato="in-corso"][data-versione="lunga"]`, `…="corta"]`, `.ridotto` (vince su entrambe: elementi visibili senza animazione, solo `esci` 0,9–1,3 s); `[data-stato="chiusa"]` dissolvenza 0,2 s. Tema scuro: nessuna regola extra (solo token).
- [ ] **Step 5: Run** `npx vitest run src/componenti/Presentazione.test.tsx` — Expected: PASS. Poi `npx vitest run` e `npm run build` — Expected: tutto verde.
- [ ] **Step 6: Commit** `feat(app): componente di presentazione «Il capolettera» (UI-01)`.

### Task 2: Integrazione in `App` e nome cliccabile nella barra

**Files:**
- Modify: `app/frontend/src/App.tsx`, `app/frontend/src/componenti/BarraLaterale.tsx`, `app/frontend/src/stili.css` (regole di `.marchio` diventato pulsante)
- Test: `app/frontend/src/App.test.tsx`, `app/frontend/src/componenti/BarraLaterale.test.tsx`

**Interfaces:**
- Consumes: Task 1 (`Presentazione`, `versioneIniziale`, `VersionePresentazione`, `DURATA_MS`).
- Produces: nuova prop di `BarraLaterale`: `suPresentazione: () => void`. In `App`: stato `presentazione: { versione: VersionePresentazione; chiave: number } | null`, iniziale `{ versione: versioneIniziale(leggiPreferenza("presentazione-vista")), chiave: 0 }`; `movimentoRidotto` letto una volta con `window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false`; effetto che, quando la versione corrente è `"lunga"`, chiama `salvaPreferenza("presentazione-vista", "1")`; `rivediPresentazione()` → `{ versione: "lunga", chiave: precedente + 1 }`; render `<Presentazione key={chiave} … suFine={() => setPresentazione(null)} />` come ultimo figlio del contenitore principale.

- [ ] **Step 1: Write the failing tests.**
  - `BarraLaterale.test.tsx`: «il nome è un pulsante con descrizione Rivedi la presentazione e chiama suPresentazione» (`getByRole("button", { name: "Assistente culinario" })` con `toHaveAccessibleDescription("Rivedi la presentazione")`); «a barra ridotta il nome non c'è». Aggiornare l'helper `mostra` con la nuova prop.
  - `App.test.tsx` (nuovo `describe("App: presentazione")`): «prima apertura: strato con data-versione lunga e chiave salvata»; «apertura successiva (chiave "1"): versione corta»; «il clic sul nome fa ripartire la lunga» (con chiave già `"1"`: dopo il clic `data-versione="lunga"`, un solo `.presentazione` nel documento); «localStorage che lancia: lunga e nessun errore» (`vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error(); })` e lo stesso per `setItem`); «movimento ridotto alla prima apertura: classe ridotto e chiave salvata» (stub di `window.matchMedia` che risponde `matches: true` solo per `prefers-reduced-motion`); «dopo DURATA_MS.corta lo strato sparisce» (timer finti, chiave `"1"`). I test esistenti DEVONO restare verdi.
- [ ] **Step 2: Run** `npx vitest run src/App.test.tsx src/componenti/BarraLaterale.test.tsx` — Expected: FAIL.
- [ ] **Step 3: Implement** le modifiche di `App.tsx` (commenti: perché si salva all'avvio della lunga, perché la `key` rimonta) e di `BarraLaterale.tsx`: il `<div className="marchio">` diventa `<button type="button" className="marchio" aria-describedby="descr-presentazione" onClick={suPresentazione}>` con dentro lo `<strong>` e accanto `<span id="descr-presentazione" className="solo-lettore-schermo">Rivedi la presentazione</span>`. CSS: reset del pulsante (`background: none; border: 0; color: inherit; font: inherit; text-align: left; cursor: pointer; min-height: 44px; border-radius: 10px`), `:hover` con fondo `color-mix(in srgb, var(--su-barra) 8%, transparent)`, `:focus-visible` con contorno come gli altri pulsanti della barra; l'aspetto a riposo DEVE restare identico a oggi.
- [ ] **Step 4: Run** `npx vitest run` e `npm run build` — Expected: tutto verde.
- [ ] **Step 5: Commit** `feat(app): presentazione all'avvio e nome che la fa ripartire (UI-01, UI-02)`.

### Task 3: Verifica visiva, riferimento e documenti

**Files:**
- Create: `.impeccable/reference/bozza-presentazione.html` (copia di `.superpowers/brainstorm/27812-1795875530/content/capolettera-v2.html`)
- Modify: `docs/agenti/specs/2026-11-28-presentazione-design.md` (percorso del riferimento), `docs/umani/studio-frontend.md` (sezione «Presentazione»: timer contro `animationend`, `key` per rimontare, `stroke-dashoffset` per «disegnare» un carattere, prima volta in `localStorage`, 3 domande da lavagna), `docs/agenti/stato-avanzamento.md`, `DESIGN.md` (breve voce «Presentazione» tra i componenti)

- [ ] **Step 1:** ricostruire i container (`docker compose -f docker-compose.yml -f docker-compose.lmstudio.yml up --build -d`) e catturare con Playwright (script nello scratchpad) la versione lunga a 1,0 / 2,2 / 3,4 s e la breve a 0,6 s, a 1440×900 e 390×844, tema chiaro e scuro (fermando le animazioni con `document.getAnimations()` e `currentTime`). Expected: «A» attaccata a «ssistente culinario», centrata, svolazzo sotto; a fine animazione l'app è visibile e cliccabile; documento alto quanto la finestra.
- [ ] **Step 2:** correggere quanto le catture mostrano (una sola tornata), poi ripetere `npx vitest run` e `npm run build`.
- [ ] **Step 3:** aggiornare i documenti elencati sopra.
- [ ] **Step 4: Commit** `docs: presentazione «Il capolettera», riferimento visivo e materiale di studio (UI-01, ORG-01)`.
