---
tags: [piano, applicazione, interfaccia, grafica]
stato: proposta
aggiornato: 2026-11-25
---

# Nuova grafica "L'etichetta" — piano di implementazione

> **Per agenti:** sotto-skill richiesta: superpowers:subagent-driven-development (consigliata) o superpowers:executing-plans. I passi usano le caselle (`- [ ]`).

**Obiettivo:** rifare grafica e disposizione del frontend secondo la direzione "L'etichetta", adattiva tra telefono, desktop e proiettore, senza toccare logica, backend e contratti.

**Architettura:** un solo file CSS (`app/frontend/src/stili.css`) con token in `:root`; pochi helper puri nuovi in `stato/formato.ts` (testati); un componente nuovo `EtichettaRisposta` che sostituisce `Fonti` e `Metriche`; il pannello a scomparsa è uno stato booleano in `App` passato a `BarraLaterale`.

**Stack:** React 19 + TypeScript + Vite, Vitest + Testing Library, `@fontsource/archivo` (unica dipendenza nuova).

**Spec:** [[2026-11-24-applicazione-design]] (funzioni) e [[2026-11-25-grafica-design]] (grafica, approvata). Direzione: `.impeccable/surfaces/app-frontend.md`; bozza scelta: `.impeccable/mocks/decision/assigned.html`.

## Global Constraints
- Comandi (da Windows, npm funziona): test `npm --prefix app/frontend run test -- --run`; build `npm --prefix app/frontend run build`. Dopo ogni task: test **tutti verdi** e build senza errori.
- Token colore esatti (spec §4.1): `--inchiostro #1D1B16`, `--inchiostro-tenue #4A463D`, `--farina #F2EFE8`, `--carta #FFFFFF`, `--filetto-tenue #DDD8CC`, `--oliva #3E4A2F`, `--oliva-chiaro #56633F`, `--su-oliva #F4F1E8`, `--pomodoro #C8442D`; Nutri-Score `#038141 #85BB2F #FECB02 #EE8100 #E63E11` solo per dati nutrizionali. Ritocchi ammessi solo per raggiungere contrasto AA.
- Pomodoro **solo** per: pulsante invio, passaggio in corso, errori.
- Carattere: Archivo 400/500/700/900 da `@fontsource/archivo`, ripiego `system-ui, sans-serif`. Nessuna richiesta a Google Fonts.
- Misure: punto di rottura **900 px**; barra laterale **288 px**; colonna di lettura max **760 px**; corpo testo **17–18 px**, interlinea 1.6; margini laterali su telefono **16 px**; bersagli tattili ≥ **44 px**.
- Un solo file CSS, nessuna libreria di componenti o framework CSS; commenti sul *perché* nelle regole non ovvie. Tutte le animazioni spente con `@media (prefers-reduced-motion: reduce)`.
- Testi: quelli del piano [[2026-11-24-applicazione-piano]] più, approvati (spec §7): "Oggi", "Ieri", data in forma "23 novembre"; "Etichetta della risposta"; livelli `off`/`on` mostrati "spento"/"acceso"; pulsante invio a icona con nome accessibile "Invia". Nomi accessibili nuovi necessari al pannello: "Apri elenco conversazioni", "Chiudi elenco conversazioni".
- Nome del prodotto: costante unica `NOME_PRODOTTO` in `src/marchio.ts` (`null` finché l'utente non sceglie).
- Logica di stato, SSE e API (`src/stato/app.ts`, `src/stato/messaggi.ts`, `src/api/*`) **non cambiano**.
- Regole del componente (`app/AGENTS.md`): annunciare "Ora inizio a scrivere il codice: …" prima di ogni task; dopo ogni task spiegare il codice in chat; aggiornare `docs/umani/studio-frontend.md` nel Task 7. Commit con gli ID dei requisiti.

## Review Focus
1. Titoli di conversazione e id di modello lunghi (es. `unsloth/qwen3.8-27b`): troncati con "…", mai fuori dalla barra o dalla pillola, anche su telefono → test in Task 3 (classe di troncamento) e controllo visivo in Task 7.
2. Tabelle Markdown larghe su telefono: scorrono dentro un contenitore, la pagina non scorre in orizzontale → test in Task 5 (`tabella-scorrevole`).
3. Pannello aperto su telefono mentre arriva una risposta: Esc e tocco fuori lo chiudono, scegliere una conversazione lo chiude → test in Task 3.
4. Data di aggiornamento nel futuro (orologi sfasati tra container e browser): finisce in "Oggi", non in un gruppo strano → test in Task 2.
5. Livello di ragionamento sconosciuto (es. `medium`) o fonte con solo `documento`: mostrati così come sono, senza pezzi vuoti → test in Task 2 e Task 5.

---

### Task 1: Fondamenta — carattere, token, scheletro del layout

**Files:**
- Modify: `app/frontend/package.json`, `app/frontend/package-lock.json` (via `npm install @fontsource/archivo`)
- Modify: `app/frontend/src/main.tsx` (import dei pesi 400, 500, 700, 900)
- Create: `app/frontend/src/marchio.ts`
- Modify: `app/frontend/index.html` (titolo)
- Modify: `app/frontend/src/stili.css` (riscrittura: token, base, layout a due aree, stato vuoto, banner di errore globale)

**Interfaces:**
- Produces: `export const NOME_PRODOTTO: string | null` e `export const SOTTOTITOLO = "Assistente per la spesa e l'alimentazione"` in `src/marchio.ts`; classi CSS di layout `.layout`, `.area-destra` (esistenti) e token `--*` usati dai task successivi.

- [ ] **Step 1:** `npm --prefix app/frontend install @fontsource/archivo` e import in `main.tsx` di `@fontsource/archivo/400.css`, `500.css`, `700.css`, `900.css` prima di `./stili.css`.
- [ ] **Step 2:** creare `marchio.ts` con `NOME_PRODOTTO = null` e `SOTTOTITOLO`; `<title>` in `index.html` resta "Assistente per la spesa e l'alimentazione" (si aggiorna quando c'è il nome).
- [ ] **Step 3:** riscrivere `stili.css`: `:root` con i token, `body` (Archivo, 17px, interlinea 1.6, fondo `--farina`, colore `--inchiostro`), `.layout` (grid: 288px + 1fr; altezza `100dvh`), `.area-destra`, `.vuoto` (centrato nella colonna), `.errore-globale` (bordo e testo pomodoro su carta), focus visibile (`:focus-visible` con contorno inchiostro 2px). Lasciare per ora le sezioni dei componenti con i soli token al posto dei colori vecchi (i task successivi le ridisegnano).
- [ ] **Step 4:** test e build verdi (comandi in Global Constraints). Expected: 56 test passati, build OK.
- [ ] **Step 5:** commit `feat(app): fondamenta grafica "L'etichetta": token, Archivo locale, layout (UI-01, UI-02)`.

### Task 2: Helper puri — gruppi per giorno, ora breve, livello, fonte

**Files:**
- Modify: `app/frontend/src/stato/formato.ts`
- Test: `app/frontend/src/stato/formato.test.ts`

**Interfaces:**
- Produces:
  - `gruppoGiorno(iso: string, adesso: Date): string` → `"Oggi"` | `"Ieri"` | data `toLocaleDateString("it-IT", { day: "numeric", month: "long" })` (es. `"23 novembre"`); confronto su giorno **locale**; date future → `"Oggi"`.
  - `raggruppaPerGiorno<T extends { aggiornata_il: string }>(voci: T[], adesso: Date): { etichetta: string; voci: T[] }[]` — mantiene l'ordine di ingresso (già dalla più recente); gruppi consecutivi.
  - `oraBreve(iso: string): string` → `"16:04"` (`toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" })`).
  - `etichettaLivello(livello: string): string` → `"off"`→`"spento"`, `"on"`→`"acceso"`, altro invariato.
  - `descriviFonte(f: { documento: string; direttiva: string | null; sezione: string | null; pagina: number | null }): string` → parti presenti unite da `" · "`: `documento`, `direttiva X`, `sezione Y`, `pagina N` (stesso testo che oggi costruisce `Fonti.tsx`).

- [ ] **Step 1: test che falliscono** (date costruite in ora locale per non dipendere dal fuso):
```ts
const adesso = new Date(2026, 10, 25, 12, 0);
const iso = (g: number, h = 9) => new Date(2026, 10, g, h, 0).toISOString();
it("gruppoGiorno: oggi, ieri, data, futuro", () => {
  expect(gruppoGiorno(iso(25), adesso)).toBe("Oggi");
  expect(gruppoGiorno(iso(24, 23), adesso)).toBe("Ieri");
  expect(gruppoGiorno(iso(23), adesso)).toBe("23 novembre");
  expect(gruppoGiorno(iso(26), adesso)).toBe("Oggi");
});
it("raggruppaPerGiorno mantiene l'ordine e unisce i consecutivi", () => {
  const g = raggruppaPerGiorno([{ aggiornata_il: iso(25, 11) }, { aggiornata_il: iso(25, 8) }, { aggiornata_il: iso(23) }], adesso);
  expect(g.map((x) => [x.etichetta, x.voci.length])).toEqual([["Oggi", 2], ["23 novembre", 1]]);
});
it("etichettaLivello", () => {
  expect(etichettaLivello("off")).toBe("spento");
  expect(etichettaLivello("on")).toBe("acceso");
  expect(etichettaLivello("medium")).toBe("medium");
});
it("descriviFonte salta le parti assenti", () => {
  expect(descriviFonte({ documento: "Linee guida CREA 2018", direttiva: null, sezione: null, pagina: null })).toBe("Linee guida CREA 2018");
  expect(descriviFonte({ documento: "Linee guida CREA 2018", direttiva: "6", sezione: "Dolci", pagina: 87 }))
    .toBe("Linee guida CREA 2018 · direttiva 6 · sezione Dolci · pagina 87");
});
it("oraBreve", () => expect(oraBreve(iso(25, 16))).toBe("16:00"));
```
- [ ] **Step 2:** eseguire i test → FAIL (funzioni non esportate).
- [ ] **Step 3:** implementare le cinque funzioni in `formato.ts`.
- [ ] **Step 4:** test verdi.
- [ ] **Step 5:** commit `feat(app): helper per gruppi per giorno, livelli e fonti (UI-02, UI-05)`.

### Task 3: Barra laterale oliva e pannello a scomparsa

**Files:**
- Modify: `app/frontend/src/componenti/BarraLaterale.tsx`, `VoceConversazione.tsx`, `app/frontend/src/App.tsx`, `stili.css` (sezione barra + pannello)
- Test: `app/frontend/src/componenti/BarraLaterale.test.tsx`

**Interfaces:**
- Consumes: `raggruppaPerGiorno`, `oraBreve` (Task 2); `NOME_PRODOTTO`, `SOTTOTITOLO` (Task 1).
- Produces: `BarraLaterale` con due prop nuove `aperta: boolean` (pannello aperto su telefono) e `suChiudi: () => void`. In `App`: `const [barraAperta, setBarraAperta] = useState(false)`; un `<button className="pulsante-menu" aria-label="Apri elenco conversazioni" aria-expanded={barraAperta}>` come primo figlio di `.area-destra`, visibile solo sotto 900 px.

- [ ] **Step 1: test che falliscono** in `BarraLaterale.test.tsx` (`mostra()` riceve `aperta` e `suChiudi`; date di prova a scelta):
  - `"raggruppa le conversazioni sotto Oggi"`: con una conversazione aggiornata adesso → `screen.getByRole("heading", { name: "Oggi" })`.
  - `"Esc chiude il pannello aperto"`: `aperta=true`, `await userEvent.keyboard("{Escape}")` → `suChiudi` chiamata 1 volta.
  - `"un tocco sul velo chiude il pannello"`: `aperta=true` → click su `screen.getByLabelText("Chiudi elenco conversazioni")` → `suChiudi` chiamata.
  - `"il titolo lungo ha la classe di troncamento"`: la `<span>` del titolo ha classe `troncato`.
  - I due test esistenti restano invariati e verdi.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3:** `BarraLaterale`: `<aside className={aperta ? "barra-laterale aperta" : "barra-laterale"}>` con in testa marchio (`NOME_PRODOTTO` se non null, poi `SOTTOTITOLO`), pulsante "Nuova conversazione" (testo invariato) con icona "+" decorativa (`aria-hidden`), poi per ogni gruppo `<h3>{etichetta}</h3>` + `<ul>`. Quando `aperta`: un `<button className="velo" aria-label="Chiudi elenco conversazioni" onClick={suChiudi}>` fuori dall'`aside` e un `useEffect` che ascolta `keydown` Escape su `window` e chiama `suChiudi`. `VoceConversazione`: titolo in `<span className="troncato">`, sotto `<small>{oraBreve(...)}{modello_id ? ` · ${modello_id}` : ""}</small>`.
- [ ] **Step 4:** `App`: pulsante menu, `suApri` e `suNuova` chiudono anche il pannello; `suChiudi={() => setBarraAperta(false)}`.
- [ ] **Step 5:** CSS: barra `--oliva`/`--su-oliva`, voce aperta `--oliva-chiaro` + barretta sinistra 3px (`box-shadow: inset 3px 0 0 var(--su-oliva)`), `h3` piccole maiuscole spaziate, menu "…" su carta; `.troncato` (ellipsis); sotto 900 px: `.barra-laterale` `position: fixed`, larghezza `min(320px, 85vw)`, `transform: translateX(-100%)` → `.aperta` `translateX(0)`, transizione 200 ms; `.velo` fisso a tutto schermo, inchiostro al 40%; `.pulsante-menu` 44×44 px, nascosto sopra 900 px.
- [ ] **Step 6:** test e build verdi.
- [ ] **Step 7:** commit `feat(app): barra laterale per giorno e pannello a scomparsa su telefono (UI-01, UI-02, UI-E02)`.

### Task 4: Barra superiore e selettori a pillola

**Files:**
- Modify: `app/frontend/src/componenti/SelettoreRagionamento.tsx`, `Intestazione.tsx` (solo classi), `stili.css` (sezione intestazione e selettori)
- Test: `app/frontend/src/componenti/SelettoreModello.test.tsx` (aggiungere un `describe("SelettoreRagionamento")`)

**Interfaces:**
- Consumes: `etichettaLivello` (Task 2).

- [ ] **Step 1: test che fallisce** `"mostra spento/acceso ma invia off/on"`: render con `ragionamento={{ livelli: ["off", "on"], predefinito: "on" }}`, `valore="on"` → `screen.getByRole("option", { name: "spento" })` ha `value` `"off"`; selezionando "spento" `onCambia` riceve `"off"`.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3:** `<option value={l}>{etichettaLivello(l)}</option>`.
- [ ] **Step 4:** CSS: barra superiore alta 64px con filetto tenue sotto; titolo 18px/700 troncato; pulsante del modello e `<select>` del ragionamento come pillole (carta, bordo inchiostro 1.5px, raggio 999px, altezza ≥ 44px su telefono); pallino oliva prima del modello caricato non è richiesto (niente stato in più); elenco modelli su carta con bordo inchiostro; opzione disattivata attenuata; avvisi in `--inchiostro-tenue` (non pomodoro: non sono errori del turno). Sotto 900 px i selettori vanno a capo sotto il titolo.
- [ ] **Step 5:** test e build verdi.
- [ ] **Step 6:** commit `feat(app): intestazione e selettori a pillola, livelli in italiano (ADR-004)`.

### Task 5: Risposta ed "Etichetta della risposta"

**Files:**
- Create: `app/frontend/src/componenti/EtichettaRisposta.tsx`
- Delete: `app/frontend/src/componenti/Fonti.tsx`, `app/frontend/src/componenti/Metriche.tsx`
- Modify: `app/frontend/src/componenti/MessaggioAssistente.tsx`, `MessaggioUtente.tsx` (classi), `stili.css` (messaggi, Markdown, tabelle, etichetta, errore)
- Test: `app/frontend/src/componenti/MessaggioAssistente.test.tsx`

**Interfaces:**
- Consumes: `descriviFonte`, `etichettaLivello`, `formattaDurata` (formato.ts).
- Produces: `EtichettaRisposta({ messaggio }: { messaggio: MessaggioVista }): JSX.Element | null` — `null` se non ci sono né fonti, né `modello_id`, né passaggi strumento. Righe nell'ordine: titolo "Etichetta della risposta"; "Strumenti usati" + numero (solo se > 0); "Fonti" + numero, poi una riga per fonte con `descriviFonte(f)` e, se `url`, link "link" (`target="_blank" rel="noopener noreferrer"`); "Modello" + `modello_id`; "Ragionamento" + `etichettaLivello(...)` (se non null); "Primo token · velocità" con le parti disponibili (`formattaDurata(ttft_ms)`, `"11,0 token/s"`); "Durata" + `formattaDurata(durata_ms)`. In `MessaggioAssistente` sostituisce `<Fonti>` e `<Metriche>` nella stessa posizione. Le tabelle Markdown sono avvolte in `<div className="tabella-scorrevole">` tramite l'override `table` di `componenti`.

- [ ] **Step 1: test che falliscono** in `MessaggioAssistente.test.tsx`:
  - `"l'etichetta riunisce fonti e metriche"`: messaggio con `fonti: [{ id: "f1", posizione: 0, documento: "Linee guida CREA 2018", direttiva: "6", sezione: null, pagina: 87, url: "https://example.org", chunk_id: null }]`, `modello_id: "gemma"`, `ttft_ms: 3300`, `token_al_secondo: 11` → visibili "Etichetta della risposta", "Linee guida CREA 2018 · direttiva 6 · pagina 87", "gemma", testo che contiene "3,3 s" e "11,0 token/s"; il link "link" ha `target="_blank"`.
  - `"senza dati l'etichetta non compare"`: `messaggio()` vuoto → `queryByText("Etichetta della risposta")` è `null`.
  - `"conta gli strumenti usati"`: `passaggi: [strumento]` → riga "Strumenti usati" con "1".
  - `"le tabelle scorrono dentro un contenitore"`: la tabella del test esistente ha `parentElement` con classe `tabella-scorrevole`.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3:** implementare `EtichettaRisposta`, aggiornare `MessaggioAssistente`, cancellare `Fonti.tsx` e `Metriche.tsx`.
- [ ] **Step 4:** CSS (riferimento visivo: `.impeccable/mocks/decision/assigned.html`): colonna centrata `max-width: 760px`; messaggio utente su carta a destra (bordo `--filetto-tenue`, raggio 16/16/4/16, max 75%); risposta **senza fumetto**, testo 17.5px; tabelle su carta, intestazione 900 con filetto inchiostro 3px, righe con filetto tenue, cifre tabellari; etichetta: carta, bordo inchiostro 2.5px, larghezza max 460px (100% su telefono), titolo 22px/900, filetto 9px sotto il titolo, righe con filetto 1px inchiostro, righe principali 900 con filetto 4px, rientro delle righe figlie; `.riquadro-errore` carta con bordo e testo pomodoro; `.nota-stato` inchiostro tenue.
- [ ] **Step 5:** test e build verdi.
- [ ] **Step 6:** commit `feat(app): risposta senza fumetto ed Etichetta della risposta con fonti e metriche (UI-03, UI-04, UI-05)`.

### Task 6: Passaggi vivi e campo messaggio

**Files:**
- Modify: `app/frontend/src/componenti/ListaPassaggi.tsx`, `CampoMessaggio.tsx`, `stili.css` (passaggi, campo, movimento)
- Test: `app/frontend/src/componenti/MessaggioAssistente.test.tsx`, `CampoMessaggio.test.tsx`

**Interfaces:**
- Produces: `.lista-passaggi.in-corso` quando `inCorso` (serve al CSS dell'evidenza "appena concluso").

- [ ] **Step 1: test che falliscono**:
  - `"durante la generazione la lista ha la classe in-corso"`: `stato: "in_corso"`, `passaggi: [strumento]`, `inStreaming` → `container.querySelector(".lista-passaggi.in-corso")` non è null; a risposta completata è null.
  - `CampoMessaggio`: `"il pulsante di invio è un'icona con nome Invia"`: `getByRole("button", { name: "Invia" })` non contiene il testo visibile "Invia" (`textContent` diverso da "Invia"). I test esistenti restano verdi.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3:** `ListaPassaggi`: classe `in-corso`; riga riassuntiva con spunta in cerchio oliva al posto di "▸/▾" testuale (freccia resta come indicatore, `aria-expanded` sul pulsante). `CampoMessaggio`: pulsante con `aria-label="Invia"` e freccia "↑" `aria-hidden`; indicatore di attesa con testo invariato "⏳ Elaborazione in corso…" sopra la scheda.
- [ ] **Step 4:** CSS: spinner pomodoro; `.lista-passaggi.in-corso .passaggio-ok` con animazione `appena-concluso` (sfondo oliva tenue che sfuma in 1.2 s; si applica solo durante la generazione, quindi riaprendo una conversazione non lampeggia nulla); riquadro del ragionamento su carta, inchiostro tenue, max 10rem; campo messaggio: scheda carta, bordo inchiostro 2px, raggio 16px, ancorata in basso nella colonna (760px; su telefono 16px di margine e `padding-bottom: env(safe-area-inset-bottom)`), textarea senza bordo, pulsante 44×44 pomodoro, disabilitato inchiostro tenue al 40%; `@media (prefers-reduced-motion: reduce)` spegne spinner rotante (diventa pallino fisso), evidenza e transizione del pannello.
- [ ] **Step 5:** test e build verdi.
- [ ] **Step 6:** commit `feat(app): passaggi vivi e campo messaggio a scheda (UI-04, UI-07, ADR-006)`.

### Task 7: Verifica nel browser, revisione finale, documentazione

**Files:**
- Modify: `docs/umani/studio-frontend.md` (sezione nuova: variabili CSS, layout adattivo con media query, pannello a scomparsa, font locali, `prefers-reduced-motion`)
- Modify: `docs/agenti/stato-avanzamento.md`
- Create (dal documentatore impeccable): `DESIGN.md`, `.impeccable/design.json`

- [ ] **Step 1:** ricostruire e avviare con l'agente ponte: `docker compose -f docker-compose.yml -f docker-compose.lmstudio.yml up --build -d`; provare una conversazione vera.
- [ ] **Step 2:** catture con `impeccable first-viewport http://localhost:8080 --capture .impeccable/review` (desktop + telefono), più: pannello aperto su telefono, risposta in corso, errore (agente finto `[errore]`), stato vuoto, titolo lungo. Correggere in un solo giro ciò che si vede.
- [ ] **Step 3:** `impeccable detect --json` sui file cambiati; correggere ciò che è meccanico.
- [ ] **Step 4:** revisione finale (`impeccable-finish-reviewer`) con contratto di direzione, catture e bozza scelta; applicare la disposizione.
- [ ] **Step 5:** `DESIGN.md` dal documentatore; aggiornare `studio-frontend.md` e `stato-avanzamento.md`.
- [ ] **Step 6:** test e build verdi; commit `docs(app): materiale di studio e DESIGN.md della nuova grafica (ORG-01)`.
