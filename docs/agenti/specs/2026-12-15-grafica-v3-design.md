---
tags: [design, applicazione, interfaccia, grafica]
stato: accettata
aggiornato: 2026-12-15
---

# Design — grafica v3 «Il sacchetto della bottega»

**Scelta dall'utente il 2026-12-15** sulla pagina di decisione di Impeccable (carta «Il sacchetto della bottega», bozza `.impeccable/reference/bozza-v3.html`). Riguarda solo `app/frontend/` (ruolo Applicazione). **Sostituisce** l'aspetto di [[2026-11-27-grafica-v2-design]] (colori, caratteri, forme dei componenti, benvenuto) e la parte visiva di [[2026-11-28-presentazione-design]]. Funzioni, requisiti (UI-01..07, UI-P01..03, UI-E01..02) e decisioni ([[adr-004-scelta-modello-dal-client]], [[adr-005-funzionalita-interfaccia]], [[adr-006-lista-passaggi]], [[adr-010-quattro-livelli-pensiero]], [[adr-031-pulsante-ferma]], [[adr-032-avviso-modello-embedding]]) **non cambiano**.

Contratto di direzione (per gli agenti che riprendono il lavoro sulla grafica): `.impeccable/surfaces/app-frontend.md`, sezione «Direction contract». Sistema di token aggiornato: `DESIGN.md` nella radice.

## 1. Richiesta dell'utente

«Struttura pulita e chiara, una piccola mascotte, altre combinazioni di colori, togliere i classici marchi AI». Risposte confermate (2026-12-15):

| Domanda | Risposta |
|---|---|
| Portata | **Rifacimento completo** dell'aspetto; funzioni e requisiti invariati |
| «Marchi AI» da togliere | **L'aspetto da chat AI**: macchie sfocate, vetro sfocato, freccia tonda di invio, grigi neutri. I nomi dei modelli restano |
| Lavoro della mascotte | **Benvenuto + attesa** |

## 2. Idea

La spesa si mette nel sacchetto della bottega: ogni prodotto che l'agente controlla «finisce dentro», ogni esito porta il suo timbro. Il mondo presta all'interfaccia solo colori, caratteri, densità e un gesto (la mascotte e i timbri); la struttura resta quella standard di una chat (barra laterale, colonna di lettura, campo in basso).

## 3. Colori (token in `src/stili.css`)

Ogni colore ha **un solo compito**. Ogni colore nuovo DEVE nascere come variabile in `:root` e DEVE essere ridefinito in `[data-tema="scuro"]`; nessun colore letterale nelle regole (eccezione: i disegni della mascotte, che sono illustrazione).

| Compito | Chiaro | Scuro |
|---|---|---|
| Fondo della conversazione (carta da banco) | `#fbfaf7` | `#1d1813` |
| Inchiostro (tutto il testo) | `#2b2118` | `#f3ebe0` |
| Barra laterale (carta kraft) | `#d2ae82` | `#3a2b1f` |
| Verde da timbro (invio, spunte, «fatto») | `#1e5e4a` (sul kraft `#174a3a`) | `#86d0ab` |
| Selezione nei gruppi di pulsanti (tema, livello) | inchiostro pieno | inchiostro pieno |
| Messaggio utente (biglietto kraft chiaro) | `#e6cfae` | `#4a3828` |
| Errore (solo errori) | `#b3261e` | `#ff8f85` |
| Nutri-Score | colori ufficiali, **solo** dati nutrizionali | uguali |

Contrasti verificati (WCAG AA): testo normale ≥ 4,5:1, testo grande e bordi dei controlli ≥ 3:1; i valori sono annotati accanto a ogni token nel CSS.

## 4. Caratteri

- **Figtree** (pacchetto `@fontsource/figtree`, pesi 400–700): tutto il testo dell'interfaccia e della chat.
- **Bricolage Grotesque** variabile (`@fontsource-variable/bricolage-grotesque`, file `wdth.css`): la «voce del timbro», stretta al 75%, peso 700–800, in maiuscolo. Si usa **solo** per: nome del prodotto, «Nuova conversazione», titoli dei giorni, «Invia»/«Ferma», titoli del menu del modello, interruttore del tema, titolo del benvenuto, intestazioni delle tabelle.
- Tutti i caratteri sono serviti dai pacchetti npm: **nessuna richiesta a Google Fonts** (l'app funziona offline, CONS-06a).

## 5. Mascotte «sacchetto»

Componente `src/componenti/Mascotte.tsx`: SVG disegnato nel codice. Sempre `aria-hidden`: lo stato lo dice il testo accanto.

**Disegno «tre quarti»** (scelto dall'utente il 2026-12-15 fra tre varianti, `.impeccable/reference/bozza-mascotte.html`; sostituisce la prima versione frontale): sacchetto kraft visto un po' di lato, con facciata dal bordo seghettato, soffietto laterale più scuro con la piega a V, bocca aperta (token `--sacchetto-interno`), due manici di carta ritorta (`--sacchetto-manico` + tratteggio `--sacchetto-torsione`), ombra morbida sul banco, timbrino verde della bottega; faccia con guance rosate, occhi con il riflesso e sorriso. I prodotti stanno tra la bocca e la facciata; in attesa dondola tutto il sacchetto con i prodotti dentro.

| Stato | Dove | Comportamento |
|---|---|---|
| `saluta` | benvenuto della chat vuota, presentazione | saltello all'arrivo, poi sbatte gli occhi |
| `attesa` | sopra il campo durante la risposta (UI-04, `role="status"` con «Sto preparando la risposta…») | fruscia; **un prodotto entra nel sacchetto per ogni passaggio concluso** (massimo 5: baguette, mela, latte, porro, biscotti) |
| `ferma` | marchio nella barra, stato «nessuna conversazione» | solo il battito delle palpebre |

Con `prefers-reduced-motion` tutte le animazioni sono spente (regola globale in fondo al CSS).

**Data «dopo Kirk»** (aggiunta su richiesta dell'utente il 2026-12-15, da confermare con il gruppo): scrivendo «charlie kirk» nel campo di testo (maiuscole e spazi non contano, il messaggio non viene inviato), per 4 secondi al posto della faccia di ogni mascotte visibile compare il tempo passato dalla morte di Charlie Kirk (10 settembre 2025) nella forma `giorni.mesi.anni D.K.` («dopo Kirk»; il 15/12/2026 è `5.3.1 D.K.`). Nessun volto né immagine della persona. Codice: `dataDopoKirk` e `mostraDataDopoKirk` in `Mascotte.tsx`, innesco in `CampoMessaggio.tsx`, test in `Mascotte.test.tsx`.

## 6. Componenti

- **Barra laterale**: fondo kraft con bordo destro, marchio (mascotte 36px + nome timbrato), «Nuova conversazione» come pulsante timbrato a tutta larghezza (nella barra ridotta resta il «+»), ricerca, voci compatte; ogni conversazione è un **post-it** giallo tenue appena storto (−0,8°/+0,7° alternati); quella aperta è il post-it «staccato e fissato»: dritto, alzato, bordo d'inchiostro tutt'intorno, titolo in grassetto e una **puntina verde** in alto; quando la scegli fa una piccola scossa e la puntina ci cade sopra (si capisce anche senza animazioni, niente barra su un solo lato). In fondo, interruttore «Chiaro | Scuro» (icona + scritta; nella barra ridotta solo icona).
- **Apertura dell'app** (richiesta dell'utente, 2026-12-15): l'app si apre su una chat nuova, con il benvenuto. Se la conversazione più recente è ancora vuota (titolo «Nuova conversazione» e nessun messaggio) si riapre quella invece di crearne un'altra, così l'elenco non si riempie di chat vuote. La schermata «Scegli una conversazione o creane una nuova» resta solo se l'elenco non si carica.
- **Intestazione**: fondo pieno, titolo in Figtree 700, filetto sotto. Niente vetro.
- **Messaggio utente**: biglietto kraft chiaro, a destra, con l'angolo in basso a sinistra piegato.
- **Risposta**: testo direttamente sulla carta; tabelle Markdown come etichette con bordo da 2px e intestazione timbrata; codice in linea su un velo d'inchiostro.
- **Lista dei passaggi** ([[adr-006-lista-passaggi]]): righe in griglia «segno | nome | durata a destra | freccia», tra due strappi tratteggiati. **Lo stato si legge dalla forma del segno**: timbro pieno verde = fatto; cerchio tratteggiato che gira = in corso; cerchio tratteggiato fermo = atteso; croce e nome barrato = errore.
- **Dettagli della risposta**: sotto uno strappo tratteggiato, prima i **timbri della prova**, poi una riga tenue con modello, tempi e «Copia». Un timbro è un'etichetta con bordo verde da 2px, appena storta: l'etichetta («FONTE», «STRUMENTO») nella voce del timbro, il contenuto in Figtree (i nomi degli strumenti come nella traccia). Si timbrano **solo** le fonti citate e gli strumenti chiamati **con successo** (stato `ok`), senza doppioni; una chiamata fallita resta solo barrata nella lista dei passaggi.
- **Riga riassuntiva dei passaggi**: a risposta finita mostra il totale ("5 passaggi · 1 strumento · 1 min 04 s"); durante la risposta il tempo è un cronometro che corre dal primo passaggio (prima restava fermo su "0,00 s").
- **Campo**: riquadro bianco con bordo d'inchiostro da 2px e ombra morbida; pulsante rettangolare verde **«Invia →»**; durante la risposta, al suo posto, **«Ferma»** pieno d'inchiostro.
- **Menu del modello**: fondo pieno, bordo da 2px; livelli come interruttore a quattro posizioni.
- **Domande di esempio**: cartellini con bordo da 2px in una griglia a due colonne larghe uguali; su telefono una colonna.
- **Presentazione** (stessi tempi e comportamento di [[2026-11-28-presentazione-design]]: lunga 4,5 s, breve 1,3 s, Esc/clic chiude): il sacchetto cade sul banco, il nome viene «timbrato» lettera per lettera (la «A» in verde), poi si disegna una linea a zig-zag.

## 7. Testi visibili cambiati

**Approvati dall'utente il 2026-12-15** («approvo», dopo il riepilogo finale del rifacimento).

| Dove | Prima | Ora |
|---|---|---|
| Benvenuto | «Benvenuto, accomodati a tavola.» | «Cosa mettiamo nel sacchetto?» + «Chiedimi di un prodotto confezionato, di un allergene o di quanto spesso mangiare un alimento.» |
| Attesa (UI-04) | «Elaborazione in corso…» | «Sto preparando la risposta…» |
| Segnaposto del campo | «Scrivi un messaggio…» | «Scrivi cosa ti serve per la spesa…» |
| Pulsante di invio | solo icona (freccia in su) | scritta «Invia» + freccia a destra |
| Tema | solo icone sole/luna | icona + «Chiaro» / «Scuro» |

Per [[requisiti-traccia-c]] nessuno di questi testi è vincolato; i nomi accessibili dei pulsanti (`Invia`, `Ferma la risposta`, `Tema chiaro`, `Tema scuro`, `Nuova conversazione`) **non** cambiano.

## 8. Cosa è stato tolto

Macchie di colore sfocate (`.macchie`), vetro (`backdrop-filter`) su testata e campo, pulsante di invio tondo con freccia in su, pillole tonde, caratteri Archivo / EB Garamond / IM Fell (pacchetti npm rimossi), capolettera del benvenuto.

## 9. Verifica

- 231 test del frontend verdi (`npx vitest run` in `app/frontend`), TypeScript senza errori.
- Revisione di finitura indipendente (Impeccable): prima passata «fix» con 5 correzioni (timbri, sacchetto visibile, cronometro del riassunto, griglia delle domande, PRODUCT.md), tutte applicate e riverificate sulle catture.
- Catture in `.impeccable/review/` (desktop e telefono, chiaro e scuro, benvenuto, attesa, passaggi aperti, menu del modello, pannello del telefono, presentazione), con una risposta reale di `google/gemma-4-e2b`.
