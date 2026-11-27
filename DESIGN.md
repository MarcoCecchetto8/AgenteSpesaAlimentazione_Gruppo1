---
name: Assistente per la spesa e l'alimentazione
description: Chat a carta e inchiostro con barra oliva; ogni risposta porta la propria etichetta di fonti, strumenti e tempi.
colors:
  inchiostro: "#1d1b16"
  inchiostro-tenue: "#4a463d"
  farina: "#f2efe8"
  carta: "#ffffff"
  filetto-tenue: "#ddd8cc"
  oliva: "#3e4a2f"
  oliva-chiaro: "#56633f"
  su-oliva: "#f4f1e8"
  pomodoro: "#b83c26"
  nutri-a: "#038141"
  nutri-b: "#85bb2f"
  nutri-c: "#fecb02"
  nutri-d: "#ee8100"
  nutri-e: "#e63e11"
typography:
  titolo-marchio:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1.1rem"
    fontWeight: 900
    lineHeight: 1.25
  titolo-etichetta:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 900
    lineHeight: 1.1
    letterSpacing: "-0.01em"
  titolo-conversazione:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 700
  risposta:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "17.5px"
    fontWeight: 400
    lineHeight: 1.6
  corpo:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.6
  etichetta-riga:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    fontFeature: "tnum"
  controllo:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 500
  titolo-giorno:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.8rem"
    fontWeight: 700
    letterSpacing: "0.08em"
rounded:
  controllo: "6px"
  voce-menu: "8px"
  elenco: "12px"
  campo: "16px"
  pillola: "999px"
  tondo: "50%"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  barra: "288px"
  colonna-lettura: "760px"
  bersaglio-tattile: "44px"
components:
  pulsante-invio:
    backgroundColor: "{colors.pomodoro}"
    textColor: "{colors.carta}"
    rounded: "{rounded.tondo}"
    size: "44px"
  pulsante-invio-disabilitato:
    backgroundColor: "{colors.filetto-tenue}"
    textColor: "{colors.inchiostro-tenue}"
  pulsante-nuova:
    backgroundColor: "{colors.su-oliva}"
    textColor: "{colors.oliva}"
    rounded: "{rounded.controllo}"
    padding: "10px"
    height: "44px"
  pulsante-nuova-hover:
    backgroundColor: "{colors.carta}"
  barra-laterale:
    backgroundColor: "{colors.oliva}"
    textColor: "{colors.su-oliva}"
    padding: "12px"
    width: "288px"
  voce-aperta:
    backgroundColor: "{colors.oliva-chiaro}"
    textColor: "{colors.su-oliva}"
    rounded: "{rounded.controllo}"
  pillola:
    backgroundColor: "{colors.carta}"
    textColor: "{colors.inchiostro}"
    rounded: "{rounded.pillola}"
    typography: "{typography.controllo}"
    padding: "0 12px 0 16px"
    height: "44px"
  campo-messaggio:
    backgroundColor: "{colors.carta}"
    textColor: "{colors.inchiostro}"
    rounded: "{rounded.campo}"
    padding: "8px 8px 8px 16px"
  messaggio-utente:
    backgroundColor: "{colors.carta}"
    textColor: "{colors.inchiostro}"
    rounded: "{rounded.campo}"
    padding: "14px 18px"
  etichetta-risposta:
    backgroundColor: "{colors.carta}"
    textColor: "{colors.inchiostro}"
    typography: "{typography.etichetta-riga}"
    padding: "12px 16px 10px"
    width: "460px"
  riquadro-errore:
    backgroundColor: "{colors.carta}"
    textColor: "{colors.pomodoro}"
    rounded: "{rounded.controllo}"
    padding: "10px 14px"
---

# Design System: Assistente per la spesa e l'alimentazione

## Overview

**Creative North Star: "L'etichetta"**

Ogni risposta esce con la propria etichetta, come una confezione: cosa contiene, da dove viene, quanto è costata. Il sistema è carta e inchiostro: una barra laterale oliva con testo farina, un fondo farina caldo, superfici bianche "da stampa" e un inchiostro quasi nero (#1d1b16) per testo, filetti e bordi. La gerarchia si fa con il peso (400, 500, 700, 900) e lo spessore dei filetti, non con la dimensione dei caratteri.

Densità calma, adatta a telefono, portatile e proiettore in aula. La risposta dell'assistente sta direttamente sulla farina, senza fumetto; solo il messaggio dell'utente è una scheda bianca. Il colore è scarso e ha un solo lavoro per volta: l'oliva è il marchio e la navigazione, il pomodoro è "sta succedendo qualcosa o è andato storto", i colori Nutri-Score appartengono ai dati nutrizionali.

Rifiuta la chat AI grigia con il pulsante blu e l'app fitness al neon.

**Key Characteristics:**
- Un solo carattere, Archivo (autoospitato), con il peso nero 900 per i titoli di rango.
- Numeri tabulari su etichetta e tabelle.
- Superfici piatte: niente ombre sul contenuto, bordi inchiostro dove serve struttura.
- Bersagli tattili di almeno 44px, contrasto AA verificato su ogni coppia.
- Il pomodoro compare al massimo in tre ruoli, mai come decorazione.

## Colors

Una palette da dispensa: farina, carta, inchiostro, oliva, un solo rosso pomodoro.

### Primary
- **Oliva** (#3e4a2f): colore del marchio. Riempie la barra laterale, i pallini di "passaggio concluso" e la selezione del testo. Con testo Su-oliva.
- **Oliva chiaro** (#56633f): hover del pulsante menu e voce di conversazione aperta sulla barra.

### Secondary
- **Pomodoro** (#b83c26): attenzione, e basta. Tre ruoli esatti: il pulsante di invio attivo, il passaggio in corso (bordo della rotellina) e gli errori (testo e bordo di riquadri e banner, croce dei passaggi falliti). Contrasto circa 4,9:1 su farina e circa 5,7:1 con testo bianco: è stato scurito da #c8442d (4,2:1, sotto AA).

### Tertiary
- **Nutri-Score A-E** (#038141, #85bb2f, #fecb02, #ee8100, #e63e11): solo per dati nutrizionali (il marchio Nutri-Score dei prodotti). Definiti come token ma ancora non usati dalla UI attuale.

### Neutral
- **Farina** (#f2efe8): fondo della pagina e hover/selezione delle opzioni nei menu.
- **Carta** (#ffffff): superfici in rilievo, cioè messaggio utente, tabelle, etichetta, campo di scrittura, pillole, menu.
- **Inchiostro** (#1d1b16): testo, bordi strutturali, filetti spessi, anello di focus.
- **Inchiostro tenue** (#4a463d): testo secondario, segnaposto, stati disattivati (AA su farina e carta).
- **Filetto tenue** (#ddd8cc): separatori sottili e bordo del messaggio utente.
- **Su-oliva** (#f4f1e8): testo e anello di focus sopra l'oliva.

### Named Rules
**The One Job Rule.** Il pomodoro ha tre lavori: invio, passaggio in corso, errore. Nessun altro uso, nemmeno per enfasi o hover. Lo stato disattivato dell'invio non usa il pomodoro.
**The Nutrition Only Rule.** I colori Nutri-Score non compaiono mai fuori dai dati nutrizionali; lo stato "fatto" è oliva, non verde.
**The Shape Beside Colour Rule.** In corso, fatto ed errore si distinguono per forma (rotellina, spunta in cerchio, croce), mai solo per colore.

## Typography

**Display Font:** Archivo (con system-ui, sans-serif), pacchetto locale con pesi 400, 500, 700, 900
**Body Font:** Archivo
**Label/Mono Font:** nessuno; il monospazio compare solo nel JSON degli argomenti e dell'esito degli strumenti.

**Character:** un grotesco robusto con un peso nero vero. Il rango si legge dal peso, non dalla taglia: titolo etichetta 22px a 900, righe a 15px.

### Hierarchy
- **Titolo marchio** (900, 1.1rem, 1.25): nome o sottotitolo del prodotto nella barra.
- **Titolo etichetta** (900, 22px, 1.1, -0.01em): "Etichetta della risposta", sotto un filetto da 9px.
- **Titolo conversazione** (700, 18px): intestazione, su una riga con "…".
- **Risposta** (400, 17.5px, 1.6): testo dell'assistente, colonna di 760px al massimo.
- **Corpo** (400, 17px, 1.6): base della pagina e messaggio utente (1.5).
- **Riga di etichetta** (400 e 900 per le righe principali, 15px, numeri tabulari): valori e fonti.
- **Controlli** (500, 0.9rem): pillole dei selettori; pulsante "Nuova conversazione" a 700, 1rem.
- **Titolo giorno** (700, 0.8rem, +0.08em, maiuscolo): gruppi per giorno nella barra.

### Named Rules
**The Weight Not Size Rule.** Il rango si esprime con peso e spessore del filetto. Non si aggiungono taglie per distinguere i livelli.
**The Tabular Rule.** Etichetta, tabelle e durate usano numeri tabulari; "5,7 s" non si spezza mai tra numero e unità.

## Layout

Due aree: barra laterale fissa di 288px a sinistra, colonna destra con intestazione di 64px, messaggi e campo. I messaggi stanno in una colonna di lettura centrata di 760px; il riempimento laterale cresce con lo schermo così la barra di scorrimento resta sul bordo della finestra. Ritmo a multipli di 4px (4, 8, 12, 16, 20); 20px tra messaggi.

Sotto i 900px la barra diventa un pannello a scomparsa (max 320px o 85vw) che scivola da sinistra in 200ms dietro un velo scuro; il pulsante menu 44px resta fisso in alto. L'intestazione passa su due righe: titolo, poi le due pillole affiancate. Il campo rispetta l'area sicura in basso (safe-area-inset-bottom). L'etichetta è larga al massimo 460px, allineata a sinistra della colonna.

## Elevation & Depth

Piatto per scelta: la profondità viene dalla carta bianca sul fondo farina e da bordi inchiostro, non da ombre. Le uniche ombre servono a elementi che galleggiano sopra la chat.

### Shadow Vocabulary
- **Menu galleggiante** (`box-shadow: 0 6px 16px rgba(29, 27, 22, 0.16)`): elenco dei modelli.
- **Menu della voce** (`box-shadow: 0 4px 12px rgba(29, 27, 22, 0.18)`): azioni di rinomina ed elimina.
- **Voce aperta** (`box-shadow: inset 3px 0 0 var(--su-oliva)`): barra sinistra di 3px sulla conversazione aperta, scelta deliberata dell'utente.

### Named Rules
**The Flat Content Rule.** Messaggi, etichetta, tabelle e campo non hanno ombre. L'ombra è riservata ai menu che galleggiano.

## Shapes

Forme sobrie e a due famiglie: spigoli quasi vivi (6px) per controlli, banner e riquadri; schede e campo ampi (16px); pillole totali (999px) per i selettori; cerchio pieno per invio e spunta. L'etichetta è l'eccezione voluta: angoli retti, bordo inchiostro da 2,5px, come il riquadro di una confezione. Icone SVG a tratto di 2px con estremi arrotondati su griglia 20px, colore del testo (currentColor).

## Components

### Buttons
- **Invio:** cerchio 44px pomodoro con freccia carta (#ffffff su #b83c26, circa 5,7:1). Disattivato: fondo filetto tenue e freccia inchiostro tenue, mai opacità.
- **Nuova conversazione:** su oliva, fondo Su-oliva con testo oliva, 6px, 44px, 700; hover diventa carta.
- **Menu (telefono):** 44px, oliva con hover oliva chiaro.
- **Focus:** contorno 2px inchiostro con 2px di distanza; sull'oliva il contorno è Su-oliva; nei menu bianchi dentro la barra torna inchiostro.

### Chips (pillole dei selettori)
- **Style:** carta, bordo 1,5px inchiostro, estremi tondi, 44px; modello e ragionamento sono gemelli, con freccia SVG. "Ragionamento" in tenue, il valore in inchiostro.
- **State:** spenta = testo e bordo inchiostro tenue, cursore non consentito, senza opacità.

### Cards / Containers
- **Messaggio utente:** carta, bordo 1,5px filetto tenue, raggio 16px con angolo in basso a destra a 4px, allineato a destra, al massimo 75%.
- **Risposta dell'assistente:** nessun contenitore, testo sulla farina.
- **Tabelle:** carta, intestazione 900 con filetto inchiostro da 3px, righe con filetto tenue.

### Inputs / Fields
- **Campo messaggio:** scheda carta con bordo 2px inchiostro e raggio 16px, ancorata in basso nella colonna di lettura; textarea senza bordo.
- **Focus:** l'anello sta sull'intera scheda (focus-within), non sul textarea.
- **Errore:** riquadro carta con bordo 1px e testo pomodoro; banner globale con "×" da 44px su telefono.

### Navigation
- Barra oliva con titoli dei giorni in maiuscoletto. Voce di conversazione: 44px minimo, hover farina al 12%, aperta oliva chiaro in grassetto con barra interna di 3px. Menu a tre puntini con carta e bordo tenue. Sul telefono diventa pannello a scomparsa.

### Etichetta della risposta (elemento firma)
Il pannello sotto la risposta: carta bianca, bordo inchiostro 2,5px, titolo a 900 sotto un filetto da 9px, righe principali a 900 con filetto da 4px (Strumenti usati, Fonti, Modello), righe figlie con filetto da 1px e rientro 14px (singole fonti, Ragionamento, velocità, durata), valori a destra con numeri tabulari. Compare solo se esistono dati. Rango dato da peso e spessore del filetto; nessun colore (né oliva né Nutri-Score). Non si ammorbidisce: niente raggi, ombre o fondi colorati.

### Lista dei passaggi
Riga riassuntiva in tenue a 700; elenco vivo sotto. In corso = rotellina con bordo pomodoro, fatto = spunta in cerchio oliva 20px, errore = croce e testo pomodoro, atteso = cerchio tenue. Il passaggio appena concluso resta evidenziato 1,2s con oliva al 18% che sfuma, solo mentre si genera. Il dettaglio JSON usa monospazio su carta; il ragionamento è prosa tenue.

## Do's and Don'ts

### Do:
- **Do** usare il pomodoro (#b83c26) solo per invio attivo, passaggio in corso ed errori.
- **Do** riservare i colori Nutri-Score ai dati nutrizionali.
- **Do** esprimere il rango con peso (400, 500, 700, 900) e spessore del filetto (9, 4, 1px).
- **Do** mantenere l'Etichetta della risposta su carta bianca con filetti inchiostro e numeri tabulari.
- **Do** dare ai controlli 44px minimi e al focus un contorno 2px inchiostro (Su-oliva sull'oliva).
- **Do** segnalare gli stati disattivati con colore tenue esplicito, mai con opacity.
- **Do** autoospitare i caratteri e rispettare `prefers-reduced-motion`.

### Don't:
- **Don't** usare il verde o il rosso come decorazione; "fatto" è oliva.
- **Don't** aggiungere un secondo carattere; il monospazio vale solo per il JSON.
- **Don't** mettere un fumetto o una scheda attorno alla risposta dell'assistente.
- **Don't** ammorbidire l'Etichetta (raggi, ombre, fondi colorati, filetti più sottili).
- **Don't** usare ombre sul contenuto; sono solo per i menu che galleggiano.
- **Don't** affidare un significato al solo colore: serve una forma (rotellina, spunta, croce).
- **Don't** fare la chat AI grigia con il pulsante blu, né l'app fitness al neon.
