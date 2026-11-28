---
name: Assistente culinario
description: Una chat calma su una tavola di casa, di giorno e di notte, con i colori del cibo e un solo ghirigoro antico, la B capolettera del benvenuto.
colors:
  fondo-chiaro: "#fbf7f2"
  superficie-piena-chiaro: "#ffffff"
  inchiostro-prugna: "#2a1b26"
  testo-tenue-chiaro: "#6a5662"
  prugna: "#4a1d3f"
  su-prugna: "#fbeff4"
  petalo: "#f4e6ed"
  mango: "#f29f3d"
  fondo-notte: "#1c1726"
  superficie-piena-notte: "#2b2238"
  testo-notte: "#f6eff3"
  testo-tenue-notte: "#c2b2be"
  prugna-profonda: "#2e1229"
  prugna-chiara: "#6b2c5a"
  giallo: "#f6c744"
  errore-chiaro: "#c62d3b"
  errore-notte: "#f2737f"
  nutri-a: "#038141"
  nutri-b: "#85bb2f"
  nutri-c: "#fecb02"
  nutri-d: "#ee8100"
  nutri-e: "#e63e11"
typography:
  benvenuto:
    fontFamily: "IM Fell English, serif"
    fontSize: "clamp(28px, 7vw, 44px)"
    fontWeight: 400
    lineHeight: 1.1
    letterSpacing: "0.01em"
  capolettera:
    fontFamily: "IM Fell French Canon, serif"
    fontSize: "2.6em"
    fontWeight: 400
    lineHeight: 0
  titolo:
    fontFamily: "EB Garamond, serif"
    fontSize: "26px"
    fontWeight: 500
    lineHeight: 1.6
  marchio:
    fontFamily: "EB Garamond, serif"
    fontSize: "1.4rem"
    fontWeight: 600
  corpo:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.6
  risposta:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "17.5px"
    fontWeight: 400
    lineHeight: 1.6
  voce:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.3
  dettagli:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.6
  etichetta:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 500
    letterSpacing: "0.08em"
rounded:
  controllo: "6px"
  opzione: "10px"
  riquadro: "12px"
  menu: "16px"
  scheda: "20px"
  fumetto: "18px 18px 6px 18px"
  pillola: "999px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  barra: "288px"
  barra-ridotta: "72px"
  colonna: "760px"
  bersaglio: "44px"
components:
  messaggio-utente:
    backgroundColor: "{colors.prugna}"
    textColor: "{colors.su-prugna}"
    rounded: "{rounded.fumetto}"
    padding: "14px 18px"
  pulsante-invia:
    backgroundColor: "{colors.prugna}"
    textColor: "{colors.su-prugna}"
    rounded: "{rounded.pillola}"
    size: "44px"
  pulsante-invia-notte:
    backgroundColor: "{colors.mango}"
    textColor: "{colors.fondo-notte}"
    rounded: "{rounded.pillola}"
    size: "44px"
  pillola-modello:
    backgroundColor: "{colors.superficie-piena-chiaro}"
    textColor: "{colors.inchiostro-prugna}"
    rounded: "{rounded.pillola}"
    height: "44px"
    padding: "0 12px 0 16px"
  livello-scelto:
    backgroundColor: "{colors.mango}"
    textColor: "{colors.inchiostro-prugna}"
    rounded: "{rounded.opzione}"
    height: "44px"
  livello-scelto-notte:
    backgroundColor: "{colors.giallo}"
    textColor: "{colors.fondo-notte}"
    rounded: "{rounded.opzione}"
    height: "44px"
  voce-aperta:
    backgroundColor: "{colors.mango}"
    textColor: "{colors.inchiostro-prugna}"
    rounded: "{rounded.riquadro}"
    height: "44px"
  barra-laterale:
    backgroundColor: "{colors.petalo}"
    textColor: "{colors.prugna}"
    width: "288px"
    padding: "12px"
  menu-modello:
    backgroundColor: "{colors.superficie-piena-chiaro}"
    textColor: "{colors.inchiostro-prugna}"
    rounded: "{rounded.menu}"
    padding: "8px"
  riquadro-errore:
    backgroundColor: "{colors.superficie-piena-chiaro}"
    textColor: "{colors.errore-chiaro}"
    rounded: "{rounded.controllo}"
    padding: "10px 14px"
  domanda-esempio:
    backgroundColor: "{colors.superficie-piena-chiaro}"
    textColor: "{colors.inchiostro-prugna}"
    rounded: "{rounded.pillola}"
    height: "44px"
    padding: "10px 16px"
  campo-cerca:
    textColor: "{colors.prugna}"
    rounded: "{rounded.pillola}"
    height: "40px"
    padding: "0 5px 0 12px"
  pulsante-copia:
    textColor: "{colors.testo-tenue-chiaro}"
    rounded: "{rounded.pillola}"
    height: "40px"
    padding: "0 12px"
---

# Design System: Assistente culinario

## Overview

**Creative North Star: "La tavola di casa"**

Una tavola di cucina calda, a pranzo e a cena: i colori del cibo (prugna, mango, giallo) su una chat tranquilla, con un solo ghirigoro d'altri tempi, la B in IM Fell French Canon che accoglie ogni nuova conversazione. Il sistema rifiuta il clone grigio delle chat AI e l'app fitness al neon. Il mondo è stato fissato dal proprietario il 2026-11-27 con una bozza cliccabile approvata e sostituisce la direzione precedente "L'etichetta".

La densità è quella di una chat: colonna di lettura da 760px, risposta senza fumetto direttamente sul fondo, fumetto solo per l'utente. Telefono, portatile e proiettore dell'aula contano allo stesso modo, in tema chiaro e scuro. L'attesa è uno stato primario (le risposte durano da secondi a oltre un minuto) e ha un linguaggio proprio: passaggi con spunta gialla/mango, cronometro, spinner.

**Key Characteristics:**
- Due temi equivalenti, stessi nomi di token ridefiniti in `[data-tema="scuro"]`; nessuna regola sa quale tema è attivo.
- Un compito per colore: selezione mango (giallo di notte), accento prugna (mango di notte), rosso solo errori, Nutri-Score solo dati nutrizionali.
- Tre macchie di colore sfocate dietro a tutto; testata e campo traslucidi con sfocatura.
- Tre voci tipografiche: Archivo per interfaccia e chat, EB Garamond per marchio e titolo, IM Fell per il benvenuto.
- Bersagli di tocco da 44px ovunque; contrasto AA verificato in entrambi i temi.

## Colors

Una tavolozza di frutta e vino su neutri caldi: prugna come inchiostro e accento, mango come segno di scelta, giallo come mango della notte.

### Primary
- **Prugna** (#4a1d3f): accento del tema chiaro: pulsante di invio, fondo del messaggio utente, capolettera, testo e icone sulla barra.
- **Mango** (#f29f3d): selezione del tema chiaro (conversazione aperta, tema attivo, livello scelto, spunta dei passaggi) e accento del tema scuro (pulsante di invio, con freccia scura).
- **Giallo** (#f6c744): selezione del tema scuro; contrasto oltre 9:1 sul viola notte.

### Secondary
- **Prugna chiara** (#6b2c5a): fondo del messaggio utente di notte; il mango pieno come fondo sarebbe troppo squillante.
- **Prugna profonda** (#2e1229): barra laterale di notte.

### Neutral
- **Fondo caldo** (#fbf7f2): area conversazione, tema chiaro. **Fondo notte** (#1c1726): tema scuro.
- **Bianco pieno** (#ffffff) e **Superficie notte** (#2b2238): tabelle, pillole, menu, riquadri (superficie piena).
- **Inchiostro prugna** (#2a1b26) e **Testo notte** (#f6eff3): testo; **Testo tenue** (#6a5662 / #c2b2be, circa 6:1 e 8:1): dettagli, segnaposto, avvisi.
- **Petalo** (#f4e6ed): barra laterale chiara.
- **Filetti**: prugna al 12% per i separatori, prugna al 55% (bianco al 50% di notte) per i bordi dei controlli (almeno 3:1, WCAG 1.4.11).
- **Vetro** (bianco al 72% chiaro, viola al 62% scuro): testata e campo messaggio, sfocati.

### Semantic
- **Errore** (#c62d3b chiaro, #f2737f notte): solo errori, con bordo e testo, mai decorazione.
- **Nutri-Score** (#038141, #85bb2f, #fecb02, #ee8100, #e63e11, da A a E): riservati ai dati nutrizionali.

### Named Rules
**The One Job Rule.** Ogni colore ha un solo compito: selezione = mango/giallo, accento = prugna/mango, errore = rosso, nutrizione = Nutri-Score. Un colore non cambia mestiere per far comodo a un componente.

**The Two Themes Rule.** Ogni colore nuovo nasce come token in `:root` e viene ridefinito in `[data-tema="scuro"]`; nessun colore letterale nelle regole. La preferenza si salva solo quando l'utente sceglie, altrimenti si segue il sistema.

**The Blobs Are Quiet Rule.** Le macchie (mango 35%, corallo 22%, giallo 30%; di notte mango 22%, corallo 20%, prugna 45%) restano tenui perché il testo sta direttamente sopra e deve restare AA.

## Typography

**Display Font:** IM Fell English (con serif) per il benvenuto; IM Fell French Canon solo per la B
**Title Font:** EB Garamond (con serif) per marchio e titolo della conversazione
**Body Font:** Archivo (con system-ui, sans-serif) per interfaccia e chat

**Character:** Un sans solido e neutro per leggere a lungo, con due serif da stampa antica che compaiono solo dove si dà il benvenuto o si nomina qualcosa: il contrasto tra le due epoche è il ghirigoro del sistema.

### Hierarchy
- **Benvenuto** (IM Fell English 400, clamp 28-44px, 1.1): una frase centrata, un po' sopra il centro, a conversazione vuota; la B iniziale è a 2.6em in French Canon.
- **Titolo** (EB Garamond 500, 26px): titolo della conversazione nella testata, su una riga con puntini.
- **Marchio** (EB Garamond 600, 1.4rem): "Assistente culinario" nella barra.
- **Corpo** (Archivo 400, 17px, 1.6): interfaccia; **risposta** 17.5px, colonna al massimo 760px.
- **Voce** (Archivo 15px, 1.3; sottotitolo 12.5px): conversazioni nella barra.
- **Dettagli** (Archivo 13.5px, cifre tabulari): riga sommessa sotto la risposta (fonti, modello, tempo).
- **Etichetta** (Archivo 500, 12px, spaziatura 0.08em, maiuscolo): intestazioni dei gruppi di giorni e del menu.

### Named Rules
**The Three Voices Rule.** Archivo parla, Garamond nomina, Fell accoglie. Le serif non entrano nel corpo della chat, né Archivo nel benvenuto.

**The Tabular Rule.** Tabelle e dettagli usano `font-variant-numeric: tabular-nums`: i numeri nutrizionali si leggono in colonna.

## Layout

Due aree in griglia a tutta altezza (100dvh): barra a sinistra (288px, oppure 72px ridotta sopra i 900px) e area chat a destra. Nell'area chat: testata da 64px, colonna di lettura centrata da 760px dove il riempimento laterale cresce con lo schermo (lo scorrimento resta sul bordo finestra), campo messaggio in fondo con la stessa larghezza. Sotto i 900px la barra diventa un pannello a scomparsa dietro un pulsante menu (larghezza min(320px, 85vw), 200ms). Il ritmo è su 6, 8, 12, 16, 20px; tra i messaggi 20px. Ogni controllo ha un bersaglio di almeno 44px, anche quando il disegno è più piccolo (invio: cerchio 38px dentro 44px). Eccezioni, a 40px perché non sono azioni primarie: il campo «Cerca…» e il pulsante «Copia»; la ✕ «Svuota la ricerca», dentro il campo, è da 32px come nella bozza approvata.

## Elevation & Depth

Ibrido di strati traslucidi e ombre morbide. Testata e campo messaggio sono vetro: fondo semitrasparente con sfocatura (14px e 16px) sopra le tre macchie sfocate. Sotto `prefers-reduced-transparency` diventano superficie piena senza sfocatura. Il menu del modello ha fondo pieno, non sfocato: sta dentro la scheda che ha già un backdrop-filter, e uno annidato non sfocherebbe ciò che sta fuori dalla scheda.

### Shadow Vocabulary
- **Scheda appoggiata** (`box-shadow: 0 8px 30px` ombra al 50%): campo messaggio, posato sopra la chat.
- **Menu sollevato** (`box-shadow: 0 16px 40px var(--ombra)`): menu del modello.
- **Pillola sollevata** (`box-shadow: 0 6px 16px var(--ombra)` con `translateY(-1px)`): domanda di esempio al passaggio del mouse.

### Named Rules
**The Solid Where It Floats Rule.** Ciò che galleggia sopra altro vetro (menu) ha fondo pieno; la sfocatura sta solo su testata e campo, e si spegne con la trasparenza ridotta.

## Shapes

Forme morbide e di scala crescente: 6px (controlli e riquadri errore), 10px (opzioni e livelli), 12px (voci, tabelle), 16px (menu), 20px (scheda del campo), cerchio pieno per invio, spunta e pulsante pannello, pillola (999px) per modello, "+", selettore tema, domande di esempio, campo «Cerca…» e «Copia». Il fumetto dell'utente ha l'angolo in basso a destra chiuso (18px 18px 6px 18px). Bordi sottili da 1px in filetto; nessun clip decorativo.

## Components

### Buttons
- **Invio:** cerchio prugna con freccia chiara (di notte mango con freccia scura), 38px visibili dentro 44px (padding 3px e `background-clip: content-box`). Disabilitato: fondo filetto, freccia tenue, senza opacity.
- **Nuova conversazione ("+"):** pillola prugna al 10%, la scritta compare dopo 1.5s di mouse sopra (subito col focus da tastiera).
- **Pulsante pannello / menu:** 44px, tondo, nessun fondo.
- **Copia:** in fondo alla riga dei dettagli della risposta, allineato a destra; icona due fogli + «Copia», 40px, senza fondo, testo tenue (al passaggio velo di testo al 7%). Dopo il click spunta e «Copiata» su selezione al 30% per 2 s («Copia non riuscita» con la croce se fallisce). Solo su risposte completate.
- **Focus:** contorno di 2px nel colore del testo, offset 2px, su ogni controllo; sulla barra nel colore del testo della barra.

### Chips (pillola del modello e livelli)
- **Pillola:** superficie piena, bordo filetto forte, 44px, "Gemma 4" con livello ("· media") in tenue.
- **Livelli** (4: off, bassa, media, alta): quattro bottoni da 44px; il livello scelto prende la selezione (mango/giallo) con testo scuro.
- **Domande di esempio:** pillole sotto il benvenuto, solo a conversazione vuota, centrate in un blocco largo al massimo 640px (una per riga quando non ci stanno affiancate, su telefono il testo va a capo dentro la pillola, allineato a sinistra). Superficie piena, bordo filetto forte, 44px, testo 15px. Al passaggio bordo accento, ombra morbida e sollevamento di 1px (niente sollevamento con movimento ridotto). Spente come la pillola del modello: testo tenue e bordo filetto, senza opacity. Il click riempie il campo, non invia (vedi [[2026-11-28-esempi-cerca-copia-design]]).

### Cards / Containers
- **Campo messaggio:** scheda traslucida da 20px con testo sopra e riga con modello e invio sotto; l'anello di focus sta sulla scheda intera (`:has(textarea:focus)`).
- **Tabelle:** superficie piena, angoli 12px, filetti sottili, scorrimento orizzontale.
- **Messaggio assistente:** nessun fumetto, testo sul fondo. **Messaggio utente:** fumetto prugna, al massimo 75%.

### Inputs / Fields
- **Style:** textarea trasparente dentro la scheda; segnaposto in testo tenue (opacity 1, per Firefox).
- **Error:** riquadro con bordo e testo `--errore` su superficie piena; avvisi non-errore restano in tenue.
- **Cerca (barra):** pillola da 40px sotto il «+», fondo del testo della barra all'8%, lente decorativa, ✕ «Svuota la ricerca» da 32px solo con testo. Con il focus (anche sulla ✕) superficie piena, testo `--testo` e anello di 2px nell'accento, come il campo di rinomina.

### Navigation
- **Barra:** petalo (notte prugna profonda), testo prugna. Voci da 15px in gruppi per giorno; la voce aperta prende la selezione a pieno colore; il «•••» della voce compare al passaggio (sempre visibile sui dispositivi senza hover) e, cliccato, trasforma la riga stessa: azioni (matita, cestino, ✕), conferma «Eliminare?» o campo di rinomina, senza menu fluttuanti (vedi [[2026-11-28-voce-azioni-design]]). Cestino `--errore`, sulla voce aperta nel colore del testo; il campo ha l'anello dell'accento. Sotto il «+» il campo «Cerca…» filtra le voci per titolo (senza accenti né maiuscole): i gruppi vuoti spariscono, la parte trovata ha un `<mark>` a selezione velata (55% di giorno, 30% di notte, 18% del testo sulla voce aperta), e senza risultati compare «Nessuna conversazione trovata.» in tenue. Il campo non c'è nella barra ridotta. Il «+» e il campo hanno `flex: none`, così un elenco lungo non li schiaccia. In basso sole e luna affiancati (impilati nella barra ridotta) per il tema.
- **Testata:** 64px traslucida con il titolo in Garamond.

### Benvenuto con capolettera (signature)
La frase "Benvenuto, accomodati a tavola." in IM Fell English, centrata a circa 18vh dall'alto, con la B in IM Fell French Canon a 2.6em, attaccata alla parola, in prugna (giallo di notte). Compare solo a conversazione vuota.

### Presentazione (signature)
Strato a tutto schermo (fondo `--fondo`, sopra a tutto) che all'avvio scrive «Assistente culinario»: la «A» in IM Fell French Canon, prima tracciata a contorno poi riempita di `--accento`, attaccata a «ssistente culinario» in EB Garamond che compare lettera per lettera, con uno svolazzo in `--selezione` sotto. 4,5 s alla prima visita, 1,3 s dopo; click o Esc la chiudono con una dissolvenza di 0,2 s (due livelli: strato esterno che svanisce, scena interna con l'uscita finale). Con movimento ridotto il nome è subito completo. Il nome nella barra la rilancia.

### Dettagli e passaggi
Sotto la risposta, una riga tenue con filetto sopra (fonti, modello, tempi). Durante l'attesa, un elenco di passaggi con spunta tonda a colore di selezione; il passaggio appena concluso lampeggia con un velo di selezione che svanisce in 1.2s. Il dettaglio tecnico si apre sotto il nome del passaggio, rientrato di 26px.

## Do's and Don'ts

### Do:
- **Do** definire ogni colore come token in `:root` e ridefinirlo in `[data-tema="scuro"]`.
- **Do** usare mango (giallo di notte) solo per la selezione e prugna (mango di notte) solo per l'accento.
- **Do** tenere ogni bersaglio di tocco a 44px e ogni bordo di controllo almeno a 3:1.
- **Do** dare fondo pieno a ciò che galleggia sopra il vetro e superficie piena a testata e campo con `prefers-reduced-transparency`.
- **Do** spegnere animazioni e transizioni con `prefers-reduced-motion`.
- **Do** scrivere in ogni sezione di `stili.css` prima la regola base e poi la `@media` del telefono.

### Don't:
- **Don't** usare il rosso per altro che errori, né i colori Nutri-Score per decorare.
- **Don't** mettere un fondo mango pieno al messaggio utente di notte: si usa la prugna chiara.
- **Don't** usare Garamond o Fell nel corpo della chat, né Archivo nel benvenuto.
- **Don't** annidare un `backdrop-filter` dentro un altro: non sfoca ciò che sta fuori dal genitore.
- **Don't** salvare la preferenza del tema finché l'utente non sceglie: l'impostazione predefinita segue il sistema.
- **Don't** tornare a oliva, farina, pomodoro o al pannello a etichetta della direzione "L'etichetta": è superata.
- **Don't** produrre una chat grigia da clone AI né un'app fitness al neon.
