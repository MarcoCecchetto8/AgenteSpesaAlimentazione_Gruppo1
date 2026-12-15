---
tags: [design, applicazione, interfaccia, grafica]
stato: superata
aggiornato: 2026-12-15
---

# Design — grafica v2 «Assistente culinario»

> **Superata il 2026-12-15** da [[2026-12-15-grafica-v3-design]] («Il sacchetto della bottega»): colori, caratteri, forme dei componenti e benvenuto di questo documento non valgono più. Restano valide le funzioni descritte qui (barra riducibile, pillola del modello nel campo, dettagli della risposta), che la v3 mantiene.

**Approvato dall'utente il 2026-11-27** sulla bozza cliccabile `.impeccable/reference/bozza-v2.html` (versionata nel repository: è il riferimento visivo vincolante di questo documento). Branch: `feat/grafica`. Riguarda `app/frontend/` (ruolo Applicazione).

Questo design **sostituisce** in [[2026-11-25-grafica-design]] le sezioni §4 (colori e caratteri), §6 (componenti: barra laterale, intestazione, selettori, etichetta, campo messaggio) e §7 punto 2–3; restano valide §5 (disposizione, salvo dove modificato qui) e §8 (vincoli tecnici). La decisione sui livelli di pensiero è in [[adr-010-quattro-livelli-pensiero]].

## 1. Perché
L'utente ha fornito una palette di riferimento (immagine «esempi colore»: prugna/melanzana, arancio mango, giallo, corallo, quasi nero, bianco) e vuole: dettagli più puliti e semplici, scelta di modello e intensità di pensiero accanto al pulsante di invio, tema chiaro e scuro a scelta, un benvenuto elegante nelle chat nuove e un nome proprio.

## 2. Nome
- Nome del prodotto: **«Assistente culinario»** (`NOME_PRODOTTO` in `src/marchio.ts`; `<title>` della pagina: «Assistente culinario»).
- In testa alla barra laterale compare solo il nome (il sottotitolo descrittivo non è più mostrato nella barra).

## 3. Temi chiaro e scuro
- Due temi, scelti dall'utente con due pulsanti a icona **sole** (chiaro) e **luna** (scuro) in fondo alla barra laterale; il tema attivo ha il fondo pieno del colore di selezione e `aria-pressed="true"`. Nomi accessibili: «Tema chiaro», «Tema scuro».
- Il tema si applica come attributo `data-tema="chiaro" | "scuro"` su `<html>`; tutti i colori DEVONO venire da variabili CSS ridefinite sotto `[data-tema="scuro"]`. **Cambiano tutti**: fondo, superfici, testo, **barra laterale**, selezione, macchie.
- Tema iniziale: quello salvato in `localStorage` (chiave `tema`); se assente o illeggibile, quello del sistema (`prefers-color-scheme: dark` → scuro), altrimenti chiaro. Ogni accesso a `localStorage` sta in `try/catch` (navigazione privata): se fallisce, l'app funziona con il tema del sistema.

### 3.1 Colori (token in `:root` / `[data-tema="scuro"]`)
| Token | Chiaro | Scuro | Compito |
|---|---|---|---|
| `--fondo` | `#FBF7F2` | `#1C1726` | fondo dell'area conversazione |
| `--superficie` | `rgba(255,255,255,.72)` | `rgba(43,34,56,.62)` | superfici sfocate (testata, campo messaggio, menu) |
| `--superficie-piena` | `#FFFFFF` | `#2B2238` | tabelle, pillola del modello |
| `--testo` | `#2A1B26` | `#F6EFF3` | testo |
| `--testo-tenue` | `#6A5662` | `#C2B2BE` | testo secondario |
| `--filetto` | `rgba(74,29,63,.12)` | `rgba(255,255,255,.12)` | separatori |
| `--barra` | `#F4E6ED` | `#2E1229` | fondo della barra laterale |
| `--su-barra` | `#4A1D3F` | `#FBEFF4` | testo e icone sulla barra |
| `--selezione` | `#F29F3D` (mango) | `#F6C744` (giallo) | conversazione aperta, tema attivo, livello scelto |
| `--su-selezione` | `#2A1B26` | `#1C1726` | testo su selezione |
| `--accento` | `#4A1D3F` (prugna) | `#F29F3D` (mango) | pulsante invio, messaggio utente (scuro: `#6B2C5A`), capolettera |
| `--errore` | `#C62D3B` | `#F2737F` | errori (solo errori) |
| macchie | mango/corallo/giallo tenui | mango/corallo/prugna tenui | sfondo sfocato |

Nutri-Score A–E (`#038141 #85BB2F #FECB02 #EE8100 #E63E11`) restano **solo** per dati nutrizionali. Il rosso/corallo non è un colore guida (stride con Nutri-Score E ed errori). I valori POSSONO essere ritoccati per il contrasto AA (testo ≥ 4.5:1) in entrambi i temi; il ritocco va annotato in un commento.

### 3.2 Sfocatura
- Dietro all'area conversazione: 3 macchie di colore (cerchi grandi con `filter: blur(70px)`), fisse, decorative (`aria-hidden`).
- Testata, campo messaggio e menu del modello: fondo `--superficie` semitrasparente + `backdrop-filter: blur(14–18px)`.
- La sfocatura NON va dietro al testo delle risposte. Con `prefers-reduced-transparency: reduce` (dove supportato) le superfici diventano piene.

## 4. Caratteri
- Testo dell'interfaccia e delle conversazioni: **Archivo** (sans serif, già presente).
- Titolo della conversazione (testata) e nome nella barra: **EB Garamond** (romano elegante), peso 500–600.
- Benvenuto: **IM Fell English** per la frase e **IM Fell French Canon** per l'iniziale (caratteri Fell, Oxford, circa 1670).
- Tutti ospitati localmente con `@fontsource` (nessuna chiamata a Google Fonts).

## 5. Barra laterale
- **Desktop (≥ 900 px)** — due stati, scelti con un pulsante a icona «pannello» in alto (nome accessibile «Riduci la barra» / «Espandi la barra», `aria-expanded`), stato salvato in `localStorage` (chiave `barra-ridotta`, stesse regole di §3):
  - **espansa (288 px)**: pulsante pannello + nome; pulsante nuova conversazione; gruppi per giorno con le conversazioni; in fondo sole e luna **affiancati in orizzontale**;
  - **ridotta (72 px)**: solo icone: pannello, **+** (nuova conversazione), e in fondo sole e luna **impilati in verticale**. Elenco conversazioni nascosto.
- **Telefono (< 900 px)**: resta il pannello a scomparsa attuale (stato «ridotta» non usato); dentro il pannello la disposizione è quella espansa.
- **Conversazione aperta**: fondo pieno `--selezione`, testo `--su-selezione`, angoli arrotondati; **nessuna barretta laterale**.
- **Azioni della voce** (rinomina, elimina): non sono più un menu a comparsa ma una trasformazione della riga stessa; vedi [[2026-11-28-voce-azioni-design]] (UI-01, UI-02).
- **Pulsante nuova conversazione** (barra espansa): tondo, solo icona **+**, senza bordo, fondo appena accennato (`--su-barra` al 10%). Restando con il mouse sopra per **1,5 s** si allarga e compare la scritta «Nuova conversazione» (`transition-delay: 1.5s`); con il focus da tastiera la scritta compare subito; nome accessibile sempre «Nuova conversazione». Con movimento ridotto la scritta compare senza animazione.

## 6. Testata
- Altezza 64 px, superficie sfocata, solo il titolo della conversazione in EB Garamond (~26 px), troncato con «…». I selettori **non** stanno più nella testata.

## 7. Campo messaggio, modello e pensiero
- Campo messaggio: scheda arrotondata (raggio ~20 px), superficie sfocata, bordo `--filetto`. In basso a destra, sulla stessa riga: **pillola del modello** e **pulsante di invio rotondo** (diametro ~38 px, colore `--accento`, icona freccia, nome accessibile «Invia»).
- **Pillola del modello**: mostra il nome breve del modello e, se il modello ragiona, il livello: es. «Gemma 4 · media». Nome breve: il nome leggibile senza le parole finali che indicano la taglia (es. `9B`, `E2B`, `A2B`, `24B`); se non resta nulla, la prima parola. Click → **menu** sopra la pillola con:
  - «Modello»: elenco dei modelli (scelto con spunta e fondo tenue; «in memoria» / «da caricare»); modelli senza tool calling visibili ma disattivati con spiegazione al click/Invio/Spazio (ADR-004, invariato);
  - «Intensità di pensiero» (solo se il modello ragiona): quattro pulsanti **off · bassa · media · alta** ([[adr-010-quattro-livelli-pensiero]]).
  - Esc o click fuori chiude il menu; tutto raggiungibile da tastiera.
- Gli stati di ADR-004 restano: agente non raggiungibile / elenco non disponibile (pillola disattivata con avviso), modello non più disponibile (avviso, invio bloccato), selettori disattivati durante la generazione.

## 8. Benvenuto nelle chat nuove
- In una conversazione aperta **senza messaggi** compare, centrato, il titolo «**B**envenuto, accomodati a tavola.»: la «B» fa parte della parola (non è staccata né in un riquadro), in IM Fell French Canon molto più grande (~2,6 volte), colore `--accento` (scuro: `--selezione`); il resto in IM Fell English (~44 px desktop, più piccolo su telefono). Il testo letto dagli screen reader è la frase normale.
- Lo stato «nessuna conversazione aperta» mantiene il suo testo («Scegli una conversazione o creane una nuova.»).

## 9. Dettagli della risposta (più puliti)
- Il riquadro «Etichetta della risposta» a filetti spessi è **sostituito** da una riga discreta sotto la risposta, separata da un filetto sottile, in `--testo-tenue` ~13,5 px: «Fonte: …» per ogni fonte (con link se presente; UI-05), «modello · pensiero <livello>», «primo token … · … token/s · durata». Nessun titolo visibile; titolo nascosto per screen reader «Dettagli della risposta». Compare solo se c'è almeno un dato (come prima).
- Lista dei passaggi: stessa struttura (ADR-006), aspetto più leggero: cerchio pieno `--selezione` con spunta a risposta completata, testo `--testo-tenue`.
- Messaggio utente: fondo `--accento` (prugna; scuro `#6B2C5A`), testo chiaro, raggio 18/18/6/18. Tabelle Markdown su `--superficie-piena` con angoli arrotondati e filetti sottili.

## 10. Testi nuovi (approvati)
«Assistente culinario»; «Benvenuto, accomodati a tavola.»; «Tema chiaro», «Tema scuro»; «Riduci la barra», «Espandi la barra»; «Modello», «Intensità di pensiero»; livelli «off», «bassa», «media», «alta»; «Dettagli della risposta» (solo per screen reader); «acceso» (nei dettagli dei messaggi vecchi salvati con livello `on`); «Tema» (nome accessibile del gruppo sole/luna). Scompaiono: «Etichetta della risposta», il sottotitolo nella barra, l'etichetta «Ragionamento» della testata.

## 11. Vincoli
Validi quelli di [[2026-11-25-grafica-design]] §8: un solo file CSS con token, nessuna libreria di componenti, logica di stato/SSE/API invariata (salvo la regola dei livelli in `App.tsx`), test esistenti verdi o aggiornati solo dove il markup cambia di proposito, materiale di studio aggiornato, codice spiegabile alla lavagna. Bersagli tattili ≥ 44 px (il pulsante di invio da 38 px ha un'area cliccabile di almeno 44 px). Animazioni spente con `prefers-reduced-motion`.
