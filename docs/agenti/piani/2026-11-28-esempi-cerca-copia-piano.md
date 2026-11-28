---
tags: [piano, applicazione, interfaccia]
stato: accettata
aggiornato: 2026-11-28
---

# Domande di esempio, ricerca, «Copia» — piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** tre aggiunte all'interfaccia: domande di esempio a pillole che riempiono il campo nella chat vuota, campo «Cerca…» che filtra le conversazioni per titolo, pulsante «Copia» sotto le risposte completate.

**Architecture:** solo frontend. Il testo del campo messaggio passa da stato interno di `CampoMessaggio` a stato di `VistaChat` (componente controllato), così le pillole possono impostarlo. La ricerca è stato locale di `BarraLaterale` con una funzione pura di confronto in `stato/formato.ts`. La copia è una funzione `copiaTesto` in un modulo piccolo, usata da `DettagliRisposta`.

**Tech Stack:** React 19 + TypeScript, Vitest + Testing Library, CSS puro.

**Spec:** [[2026-11-28-esempi-cerca-copia-design]] (`docs/agenti/specs/2026-11-28-esempi-cerca-copia-design.md`). Riferimento visivo: `.impeccable/reference/bozza-esempi-cerca-copia.html` (variante **pillole**).

## Global Constraints
- Testi esatti delle domande, in quest'ordine: «Sono allergico alla frutta a guscio: quali biscotti posso comprare?», «Confronta due yogurt: quale ha meno zuccheri?», «Quante volte a settimana si possono mangiare i dolci?», «Che cereali mi consigli per la colazione di un bambino?».
- Nomi e testi: elenco `aria-label` «Domande di esempio»; campo «Cerca…» (placeholder) con nome accessibile «Cerca tra le conversazioni»; pulsante «Svuota la ricerca»; «Nessuna conversazione trovata.»; pulsante «Copia» → «Copiata» / «Copia non riuscita» per 2000 ms; annuncio `aria-live="polite"` «Risposta copiata».
- Comportamenti: il click su una domanda sostituisce il testo del campo, mette il cursore alla fine, non invia; pillole disattivate quando il campo è disattivato. Ricerca: titolo senza maiuscole né accenti (NFD), trim, gruppi vuoti nascosti, `<mark>` sulla parte trovata, Esc svuota con `stopPropagation`, non salvata, solo a barra espansa/pannello. Copia: solo su risposte completate con testo; copia il Markdown salvato; `navigator.clipboard.writeText` o ripiego `textarea` + `execCommand("copy")`.
- Stili (token): pillole fondo `--superficie-piena`, bordo `--filetto-forte`, raggio 999px, ≥ 44 px, hover bordo `--accento` + ombra + `translateY(-1px)` (niente movimento con `prefers-reduced-motion`); ricerca pillola 40 px, fondo `--su-barra` 8%, focus fondo `--superficie-piena` + testo `--testo` + anello 2 px `--accento`; Copia 36–40 px a destra nella riga dei dettagli, fatto = fondo `--selezione` 30%.
- Vincoli di [[2026-11-27-grafica-v2-design]] §11: un solo `stili.css`, nessuna libreria, ogni `@media` dopo la regola base che modifica, commenti in italiano spiegabili alla lavagna, temi chiaro e scuro. Nessuna modifica al backend. Commit con ID requisiti e riga `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
1. **Campo controllato:** dopo il passaggio dello stato a `VistaChat`, Invio invia ancora, Maiusc+Invio va a capo, il campo si svuota dopo l'invio, e i test esistenti di `CampoMessaggio` restano verdi — Task 1.
2. **Ricerca con accenti e maiuscole** («perche» trova «Perché»), e nessun risultato — Task 2.
3. **Ricerca che nasconde la conversazione aperta:** resta aperta a destra; svuotando ricompare evidenziata — Task 2.
4. **Copia senza `navigator.clipboard`** (contesto non sicuro) usa il ripiego; errore → «Copia non riuscita» — Task 3.
5. **Copia durante lo streaming:** il pulsante non c'è finché la risposta non è completata — Task 3.

---

### Task 1: Domande di esempio a pillole
**Files:** Create `app/frontend/src/esempi.ts` (`export const DOMANDE_ESEMPIO: readonly string[]`), `app/frontend/src/componenti/DomandeEsempio.tsx` (+ `.test.tsx`). Modify `CampoMessaggio.tsx` (+ test) → props `testo: string`, `suCambiaTesto: (t: string) => void` al posto dello stato interno, più un ref inoltrabile o prop per il focus; `VistaChat.tsx` (stato `testo`, monta `DomandeEsempio` sotto `Benvenuto` nella chat vuota con `disabilitato` uguale a quello del campo); `stili.css`.
- [ ] Test che falliscono: 4 pulsanti con i testi esatti dentro «Domande di esempio»; click → il campo contiene la domanda, ha il focus, cursore alla fine, `onInvia` non chiamato; pillole disattivate con campo disattivato; non compaiono in una chat con messaggi; i test esistenti del campo (Invio, Maiusc+Invio, svuotamento) adattati al campo controllato e verdi.
- [ ] Implementazione e CSS; `npx vitest run` e `npm run build` verdi.
- [ ] Commit `feat(app): domande di esempio nella chat nuova (UI-01, UI-07)`.

### Task 2: Ricerca tra le conversazioni
**Files:** Modify `app/frontend/src/stato/formato.ts` (+ test) con `normalizzaRicerca(s: string): string` e `trovaInTitolo(titolo: string, ricerca: string): { inizio: number; fine: number } | null`; `BarraLaterale.tsx` (+ test), `VoceConversazione.tsx` (prop facoltativa `evidenzia` per il `<mark>`), `stili.css`; icona `"lente"` in `Icona.tsx`.
- [ ] Test che falliscono: funzioni pure (accenti, maiuscole, spazi, nessuna corrispondenza, posizione corretta anche con accenti); filtro dell'elenco con gruppi vuoti nascosti; «Nessuna conversazione trovata.»; Esc e «Svuota la ricerca» svuotano; Esc non chiude il pannello (spy su `suChiudi`); campo assente a barra ridotta; `<mark>` sulla parte trovata.
- [ ] Implementazione e CSS; suite e build verdi.
- [ ] Commit `feat(app): ricerca tra le conversazioni (UI-02)`.

### Task 3: Pulsante «Copia»
**Files:** Create `app/frontend/src/stato/appunti.ts` (`export async function copiaTesto(testo: string): Promise<boolean>`, + test); Modify `DettagliRisposta.tsx` (o `MessaggioAssistente.tsx` se è lì che si sa che la risposta è completata), test di `MessaggioAssistente`, `stili.css`; icona `"copia"` in `Icona.tsx`.
- [ ] Test che falliscono: `copiaTesto` usa `navigator.clipboard.writeText` se c'è; senza, usa il ripiego (spy su `document.execCommand`); errore → `false`. Pulsante presente solo su risposta completata con testo; click → «Copiata» e annuncio «Risposta copiata», dopo 2000 ms torna «Copia» (timer finti); fallimento → «Copia non riuscita».
- [ ] Implementazione e CSS; suite e build verdi.
- [ ] Commit `feat(app): pulsante «Copia» sotto le risposte (UI-04)`.

### Task 4: Verifica nel browser e documenti
**Files:** `docs/umani/studio-frontend.md` (sezione breve: stato «sollevato» e componente controllato; normalizzazione NFD; API degli appunti e contesto sicuro; 2–3 domande da lavagna), `DESIGN.md`, `docs/agenti/stato-avanzamento.md`.
- [ ] Ricostruire i container e, con Playwright, a 1440×900 e 390×844, temi chiaro e scuro: chat nuova con pillole (click → campo pieno, nessun invio), ricerca (filtra, accenti, nessun risultato, Esc), Copia su una risposta (simulando l'elenco e la conversazione con `page.route` per non toccare i dati reali; nessuna DELETE/PATCH vera). Correggere in una sola tornata ciò che emerge; suite e build verdi.
- [ ] Documenti; commit `docs: domande di esempio, ricerca e copia (UI-01, UI-02, ORG-01)` (includere spec, piano e bozza se non ancora versionati).
