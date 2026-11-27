---
tags: [piano, applicazione, interfaccia, grafica]
stato: proposta
aggiornato: 2026-11-27
---

# Grafica v2 «Assistente culinario» — piano di implementazione

> **Per agenti:** sotto-skill richiesta: superpowers:subagent-driven-development. Passi con caselle (`- [ ]`).

**Obiettivo:** realizzare il design [[2026-11-27-grafica-v2-design]] sul branch `feat/grafica`: due temi, barra laterale riducibile, modello e pensiero accanto all'invio, benvenuto con capolettera, dettagli più puliti.

**Architettura:** stesso frontend (React 19 + TS + Vite, un solo `src/stili.css`). Nuovi file piccoli: `src/stato/preferenze.ts` (lettura/scrittura sicura di `localStorage` + tema iniziale), `componenti/SelettoreTema.tsx`, `componenti/Benvenuto.tsx`. `SelettoreModello` diventa pillola + menu con modelli e livelli e si sposta nel campo messaggio; `SelettoreRagionamento.tsx` sparisce; `EtichettaRisposta` diventa una riga di dettagli.

**Spec:** [[2026-11-27-grafica-v2-design]] (vincolante), [[adr-010-quattro-livelli-pensiero]]; riferimento visivo `.impeccable/reference/bozza-v2.html` (aprirlo nel browser: è la bozza approvata).

## Global Constraints
- Comandi (Windows, dalla root): test `npm --prefix app/frontend run test -- --run` (oggi **97** verdi); build `npm --prefix app/frontend run build`. Dopo ogni task: tutti verdi, build OK.
- Token e valori esatti: tabella §3.1 della spec (chiaro e scuro). Tema su `<html data-tema>`; ogni colore da variabile; cambiano anche barra e selezione.
- Caratteri locali via `@fontsource`: `archivo` (c'è già), `eb-garamond`, `im-fell-english`, `im-fell-french-canon`. Nessuna chiamata a Google Fonts.
- `localStorage`: chiavi `tema` (`"chiaro" | "scuro"`) e `barra-ridotta` (`"1" | "0"`); ogni accesso in `try/catch`, l'app funziona anche se fallisce.
- Livelli: valori `off | low | medium | high`, etichette «off», «bassa», «media», «alta»; predefinito `medium` ([[adr-010-quattro-livelli-pensiero]]).
- Testi nuovi ammessi: solo quelli di spec §10. Gli altri testi restano invariati.
- Punto di rottura 900 px; barra espansa 288 px, ridotta 72 px; colonna 760 px; bersagli ≥ 44 px; animazioni spente con `prefers-reduced-motion`; contrasto AA in entrambi i temi.
- Logica di stato/SSE/API invariata, salvo la regola dei livelli in `App.tsx` (Task 3).
- Regole del componente (`app/AGENTS.md`): commenti in italiano sul *perché*; codice spiegabile alla lavagna; commit con gli ID dei requisiti e riga Co-Authored-By.

## Review Focus
1. Navigazione privata / `localStorage` bloccato: l'app parte con il tema di sistema e non va in errore → test in Task 1.
2. Cambio tema durante una risposta in streaming: nessun ricaricamento, nessuna perdita di stato (il tema è solo un attributo su `<html>`) → verifica in Task 6.
3. Conversazioni vecchie salvate con livello `on`/`null`: la pillola mostra «media» per i modelli che ragionano, nessun livello per gli altri → test in Task 3.
4. Barra ridotta + pulsante «+» e scorciatoie da tastiera: tutto raggiungibile con Tab, nomi accessibili presenti → test in Task 2.
5. Nomi di modello strani (senza taglia, una sola parola, molto lunghi): pillola leggibile e troncata → test in Task 3.

---

### Task 1: Fondamenta v2 — temi, caratteri, preferenze, sfocatura

**Files:** Create `app/frontend/src/stato/preferenze.ts` (+ `preferenze.test.ts`), `app/frontend/src/componenti/SelettoreTema.tsx` (+ test). Modify `package.json`/lock (3 pacchetti `@fontsource`), `main.tsx`, `marchio.ts`, `index.html`, `componenti/Icona.tsx` (+ icone `"sole"`, `"luna"`), `App.tsx` (stato del tema), `componenti/BarraLaterale.tsx` (monta `SelettoreTema` in fondo), `stili.css` (token dei due temi, macchie, superfici sfocate, caratteri).

**Interfaces — Produces:**
- `type Tema = "chiaro" | "scuro"`; `temaIniziale(salvato: string | null, preferisceScuro: boolean): Tema`; `leggiPreferenza(chiave: string): string | null`; `salvaPreferenza(chiave: string, valore: string): void` (entrambe non lanciano mai).
- `SelettoreTema({ tema, onCambia, verticale }: { tema: Tema; onCambia: (t: Tema) => void; verticale?: boolean })`: due pulsanti con `Icona` sole/luna, nomi «Tema chiaro»/«Tema scuro», `aria-pressed`; classe `verticale` quando `verticale`.
- `NOME_PRODOTTO = "Assistente culinario"`; `<title>` «Assistente culinario».
- In `App`: `const [tema, setTema] = useState<Tema>(...)`, effetto che imposta `document.documentElement.dataset.tema` e salva la preferenza.

- [ ] **Step 1: test che falliscono:** `temaIniziale("scuro", false)` → `"scuro"`; `temaIniziale(null, true)` → `"scuro"`; `temaIniziale("boh", false)` → `"chiaro"`; `leggiPreferenza` con `localStorage.getItem` che lancia → `null` (usa `vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error() })`); `salvaPreferenza` con `setItem` che lancia → nessuna eccezione. `SelettoreTema`: il pulsante «Tema scuro» ha `aria-pressed="true"` con `tema="scuro"`; click su «Tema chiaro» chiama `onCambia("chiaro")`; con `verticale` il contenitore ha classe `verticale`.
- [ ] **Step 2:** eseguire → FAIL.
- [ ] **Step 3:** implementare; installare `@fontsource/eb-garamond @fontsource/im-fell-english @fontsource/im-fell-french-canon` e importare i pesi usati in `main.tsx`; riscrivere i token di `stili.css` per i due temi (§3.1), aggiungere le macchie (`<div className="macchie" aria-hidden="true">` in `App` con 3 figli) e le superfici sfocate (§3.2, con ripiego `prefers-reduced-transparency`). Riferimento visivo: `.impeccable/reference/bozza-v2.html`.
- [ ] **Step 4:** test e build verdi.
- [ ] **Step 5:** commit `feat(app): temi chiaro e scuro, caratteri e preferenze salvate (UI-01, UI-02)`.

### Task 2: Barra laterale riducibile

**Files:** Modify `componenti/BarraLaterale.tsx`, `VoceConversazione.tsx` (solo classi se serve), `App.tsx`, `componenti/Icona.tsx` (+ `"pannello"`), `stili.css` (barra), test `BarraLaterale.test.tsx`.

**Interfaces — Consumes:** Task 1 (`SelettoreTema`, preferenze, `NOME_PRODOTTO`). **Produces:** nuove prop di `BarraLaterale`: `ridotta: boolean`, `suRiduci: () => void` (alterna), `tema`, `suCambiaTema`. In `App`: `const [barraRidotta, setBarraRidotta]` inizializzato da `leggiPreferenza("barra-ridotta") === "1"` e salvato a ogni cambio; classe `layout ridotta` sul contenitore quando ridotta (solo ≥ 900 px ha effetto).

- [ ] **Step 1: test che falliscono:** pulsante «Riduci la barra» con `aria-expanded="true"` chiama `suRiduci`; con `ridotta` il pulsante si chiama «Espandi la barra» (`aria-expanded="false"`), l'elenco conversazioni non è nel documento e c'è un pulsante con nome «Nuova conversazione»; `SelettoreTema` riceve `verticale` solo quando `ridotta`; voce aperta: nessun elemento/classe della vecchia barretta (la voce aperta ha classe `voce-aperta`, il CSS non usa `inset` box-shadow — verificabile nel test come assenza di testo/elemento extra, il resto in revisione); pulsante «Nuova conversazione» della barra espansa contiene l'icona + e la scritta in uno `<span className="scritta" aria-hidden="true">`.
- [ ] **Step 2:** FAIL. **Step 3:** implementare (spec §5): stato espanso/ridotto, pulsante pannello, nome, nuovo pulsante «+» con scritta che compare dopo 1,5 s di hover (`transition-delay`) e subito con `:focus-visible`, selezione a colore pieno senza barretta, sole/luna orizzontali o verticali; su telefono il pannello a scomparsa resta com'è (disposizione espansa).
- [ ] **Step 4:** verdi. **Step 5:** commit `feat(app): barra laterale riducibile con tema sole/luna (UI-01, UI-02, UI-E02)`.

### Task 3: Modello e pensiero accanto all'invio

**Files:** Modify `stato/formato.ts` (+ test), `componenti/SelettoreModello.tsx` (+ test), `CampoMessaggio.tsx` (+ test), `VistaChat.tsx`, `Intestazione.tsx`, `App.tsx` (regola dei livelli), `stili.css`. Delete `componenti/SelettoreRagionamento.tsx` (i suoi test in `SelettoreModello.test.tsx` vanno sostituiti).

**Interfaces — Produces:**
- `formato.ts`: `nomeBreve(nome: string): string` (toglie dalla fine le parole che corrispondono a `/^[A-Za-z]?\d+(\.\d+)?B$/i`; se non resta nulla restituisce la prima parola); `LIVELLI_PENSIERO: { valore: string; etichetta: string }[]` = off/«off», low/«bassa», medium/«media», high/«alta»; `livelloValido(valore: string | null): string` → il valore se è in `LIVELLI_PENSIERO`, altrimenti `"medium"`; `etichettaLivello` aggiornata (low→bassa, medium→media, high→alta, off→off, altro→invariato).
- `SelettoreModello` riceve anche `livello: string | null` e `onCambiaLivello: (l: string) => void`; la pillola mostra `nomeBreve(nome)` e, se il modello ragiona, ` · ` + etichetta di `livelloValido(livello)`; il menu ha le sezioni «Modello» e «Intensità di pensiero» (4 pulsanti con `aria-pressed`).
- `CampoMessaggio` riceve `strumenti?: ReactNode` mostrato a sinistra del pulsante di invio rotondo (`aria-label="Invia"`, area cliccabile ≥ 44 px).
- `App.cambiaModello`: livello = `"medium"` se il nuovo modello ragiona, altrimenti `null`.

- [ ] **Step 1: test che falliscono:** `nomeBreve("Gemma 4 E2B")` = `"Gemma 4"`, `("Qwen3.5 9B")` = `"Qwen3.5"`, `("Lfm2 24B A2B")` = `"Lfm2"`, `("Qwen3.8 27B UD")` = `"Qwen3.8 27B UD"`, `("9B")` = `"9B"`; `livelloValido("on")` = `"medium"`, `livelloValido(null)` = `"medium"`, `livelloValido("off")` = `"off"`; pillola con modello che ragiona e livello `"on"` mostra «Gemma 4 · media»; senza ragionamento solo «Gemma 4» e nessuna sezione «Intensità di pensiero»; click su «alta» chiama `onCambiaLivello("high")`; i test ADR-004 esistenti (disattivato con motivo, Esc, non caricato, assente, agente giù) restano verdi adattati alla nuova pillola; `CampoMessaggio` mostra gli `strumenti` prima del pulsante «Invia».
- [ ] **Step 2:** FAIL. **Step 3:** implementare (spec §6–7); l'intestazione mostra solo il titolo.
- [ ] **Step 4:** verdi. **Step 5:** commit `feat(app): modello e intensità di pensiero accanto all'invio (ADR-004, ADR-010, UI-07)`.

### Task 4: Testata elegante e benvenuto

**Files:** Create `componenti/Benvenuto.tsx` (+ test). Modify `Intestazione.tsx`, `VistaChat.tsx`, `stili.css`.

**Interfaces — Produces:** `Benvenuto()` → `<h2 className="benvenuto"><span className="iniziale">B</span>envenuto, accomodati a tavola.</h2>`; `VistaChat` lo mostra quando `messaggi.length === 0`.

- [ ] **Step 1: test che falliscono:** `getByRole("heading", { name: "Benvenuto, accomodati a tavola." })` presente con 0 messaggi e assente con almeno un messaggio; la «B» è in `.iniziale`.
- [ ] **Step 2:** FAIL. **Step 3:** implementare (spec §6, §8): titolo testata in EB Garamond ~26 px troncato; benvenuto centrato, IM Fell English ~44 px (più piccolo su telefono), iniziale IM Fell French Canon ~2,6 em colore `--accento` (scuro `--selezione`).
- [ ] **Step 4:** verdi. **Step 5:** commit `feat(app): testata in romano e benvenuto con capolettera (UI-01, UI-04)`.

### Task 5: Dettagli puliti, passaggi e messaggi

**Files:** Modify `componenti/EtichettaRisposta.tsx` (diventa la riga di dettagli; si può rinominare in `DettagliRisposta.tsx` aggiornando gli import), `MessaggioAssistente.test.tsx`, `ListaPassaggi.tsx` (solo classi se serve), `MessaggioUtente.tsx` (classi), `stili.css`.

**Interfaces — Produces:** componente dettagli con titolo nascosto per screen reader «Dettagli della risposta» (classe `solo-lettore-schermo`), elementi: «Fonte: …» per fonte (con link se c'è), «<modello> · pensiero <etichetta>», «primo token … · … token/s · <durata>»; `null` senza dati.

- [ ] **Step 1: test che falliscono/aggiornati:** «Etichetta della risposta» non c'è più; c'è il titolo «Dettagli della risposta» (heading accessibile); testo fonte come `descriviFonte` preceduto da «Fonte:», link con `target="_blank"`; «gemma · pensiero media» con `livello_ragionamento: "medium"`; «11,0 token/s» resta nel formato attuale; senza dati nessun titolo.
- [ ] **Step 2:** FAIL. **Step 3:** implementare (spec §9) e alleggerire l'aspetto di passaggi, messaggio utente e tabelle.
- [ ] **Step 4:** verdi. **Step 5:** commit `feat(app): dettagli della risposta più puliti (UI-04, UI-05, UI-06)`.

### Task 6: Verifica, revisioni finali, documentazione (controller)
- [ ] Ricostruire con il ponte (`docker compose -f docker-compose.yml -f docker-compose.lmstudio.yml up --build -d`), catture: desktop chiaro/scuro × barra espansa/ridotta, telefono chiaro/scuro con pannello, nuova chat con benvenuto, menu del modello aperto, risposta in corso, cambio tema durante lo streaming.
- [ ] `impeccable detect`; revisione finale del codice (intero range) e del design; un solo giro di correzioni; revisione mirata.
- [ ] Aggiornare `DESIGN.md` + `.impeccable/design.json` (documentatore), `docs/umani/studio-frontend.md` (temi con variabili, `localStorage` sicuro, `transition-delay`, `backdrop-filter`, caratteri storici), `docs/agenti/stato-avanzamento.md`.
