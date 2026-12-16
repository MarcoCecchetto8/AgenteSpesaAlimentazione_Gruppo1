---
tags: [studio, frontend, react, sse, umani]
stato: bozza
aggiornato: 2026-12-15
---

# Studio: il frontend React (tappe 8, 9 e 10)

Cosa fanno queste tappe: la parte che vedi nel browser, con la barra laterale delle conversazioni (tappa 8), la chat in streaming con la lista dei passaggi (tappa 9, sezioni 6-10), i selettori di modello e ragionamento (tappa 10, sezione 11) e il codice che parla con il backend. Il design completo è in [[2026-11-24-applicazione-design]] (§10); per lo streaming lato Rust vedi [[studio-streaming]]; i termini nuovi sono nel [[glossario]].

## 1. Componenti React e stato

Un **componente** è una funzione che riceve dei dati (le *props*) e restituisce ciò che va disegnato. La struttura attuale:

- `App` — contiene lo **stato** (con `useReducer`, vedi sezione 6) e gli *effetti* che chiamano il backend;
- `BarraLaterale` e `VoceConversazione` — il pulsante, l'elenco e la voce di conversazione, che si trasforma in riga di azioni, conferma o campo di rinomina (vedi [[#Le azioni dentro la voce (rinomina ed elimina)]]);
- `VistaChat` — la conversazione aperta: `Intestazione` (titolo e selettori), i messaggi (`MessaggioUtente`, `MessaggioAssistente` con `ListaPassaggi`, `Fonti`, `Metriche`) e `CampoMessaggio`.

Lo **stato** è ciò che React ricorda tra un disegno e l'altro: quando cambia, React ridisegna. Il nostro vive in `App`, dentro un `useReducer` (la logica è nella sezione 6): ogni cambiamento è un'azione con nome mandata con `dispatch`.

`useEffect` esegue codice "a lato" del disegno, per esempio caricare l'elenco una volta sola all'avvio (l'array vuoto `[]` significa "una volta"). Dopo l'`await` della chiamata non si modifica lo stato a mano: si manda al reducer **il risultato ricevuto**.

```tsx
useEffect(() => {
  elencoConversazioni()
    .then((conversazioni) => dispatch({ tipo: "elenco_caricato", conversazioni }))
    .catch((e: Error) => dispatch({ tipo: "errore", messaggio: e.message }));
}, []);
```

I dati scendono con le props, le azioni salgono con le funzioni: `BarraLaterale` non sa *come* si elimina, chiama `suElimina(id)` e `App` fa il lavoro (chiama il backend e poi manda un'azione al reducer). Così ogni pezzo è piccolo e spiegabile.

> **Alla lavagna:** "Lo stato sta in `App`, in un reducer; i figli ricevono dati e funzioni dalle props e non sanno nulla del backend. Le funzioni di `App` chiamano il backend e mandano al reducer il risultato; quando lo stato cambia React ridisegna."

## 2. `fetch` e il file `client.ts`

`fetch` è la funzione del browser per fare richieste HTTP. Tutte le chiamate a `/api/*` stanno in un solo file, `client.ts`: i componenti non usano mai `fetch` direttamente. Se il backend risponde con un errore, lo trasformiamo in un `ErroreApi` con `stato`, `codice` e `messaggio` (il formato `{"errore": {...}}` del design §7).

In sviluppo il browser parla con Vite (porta 5173) e `vite.config.ts` gira le richieste `/api` al backend sulla porta 8080 (`proxy`): niente problemi di CORS.

I **tipi** in `tipi.ts` descrivono la forma dei JSON e hanno gli stessi nomi dei campi del backend. Gli eventi dello stream sono una *unione discriminata*: il campo `tipo` dice quali `dati` ci sono.

> **Alla lavagna:** "`client.ts` è l'unica porta verso il backend; i tipi in `tipi.ts` copiano i JSON di Rust."

## 3. Perché un lettore SSE scritto a mano e non `EventSource`

Il browser ha un oggetto pronto per gli SSE, `EventSource`, ma **fa solo richieste GET e non può mandare un corpo JSON**. Noi dobbiamo inviare il testo del messaggio con una **POST**. Quindi usiamo `fetch`, leggiamo la risposta a pezzi (`response.body.getReader()`) e interpretiamo il formato SSE con una piccola classe, `LettoreSse`.

Il problema vero: i pezzi arrivano a dimensione casuale, anche a metà di un evento. `LettoreSse` tiene un *buffer* e restituisce solo gli eventi completi (finiti da una riga vuota):

```ts
this.buffer = (this.buffer + pezzo).replace(/\r\n/g, "\n");
const blocchi = this.buffer.split("\n\n");
// L'ultimo blocco è incompleto (o vuoto): lo teniamo per il prossimo pezzo.
this.buffer = blocchi.pop() ?? "";
```

Ignora le righe di commento (`:` keep-alive) e unisce più righe `data:`. Essendo una funzione isolata, si testa senza rete (`sse.test.ts`). Gli eventi con un nome sconosciuto vengono saltati, come richiede il design §7.1.

> **Alla lavagna:** "`EventSource` non sa fare POST; quindi `fetch` + un lettore che accumula i pezzi e consegna solo gli eventi finiti da riga vuota."

## 4. Rinomina ed elimina

La rinomina valida come il backend: titolo non vuoto dopo il `trim` e al massimo 100 caratteri (`validaTitolo`). Invio salva, Esc annulla. L'eliminazione chiede conferma dentro la voce stessa («Eliminare? Annulla / Elimina»), senza `window.confirm` né finestre del browser (vedi [[#Le azioni dentro la voce (rinomina ed elimina)]]); se la conversazione era aperta, l'area di destra torna vuota.

> **Alla lavagna:** "La validazione sta sia nel frontend (risposta immediata) sia nel backend (la regola vera)."

## 5. Un trabocchetto dei test

Nei test dei componenti, senza `afterEach(cleanup)` il DOM del test precedente resta in pagina e il test cerca i pulsanti nel posto sbagliato. L'abbiamo risolto in `setup-test.ts`.

## 6. Il reducer puro: perché si testa facilmente

Con tanti pezzi di stato che cambiano insieme (messaggi, generazione attiva, errori...) `useState` diventa confuso. Usiamo `useReducer`: un **reducer** è una funzione `(stato, azione) -> nuovo stato`. Ogni cambiamento ha un'azione con un nome (`invio_iniziato`, `evento`, `eliminata`...), e tutta la logica sta in un posto solo (`src/stato/app.ts`).

Due funzioni sono **pure**: `riduci` (stato dell'app) e soprattutto `applicaEvento` (`src/stato/messaggi.ts`). Pura significa: stesso input, stesso output, niente `fetch`, niente React, niente modifica dei dati ricevuti (si restituisce una copia con `{ ...m, contenuto: ... }`). Per questo i test sono semplicissimi, senza server e senza browser:

```ts
const m = applica(vuoto(), inizio("p1", "ragionamento"), fine("p1", 1200));
expect(m.passaggi[0]).toMatchObject({ stato: "ok", espanso: false, durata_ms: 1200 });
```

Un bonus: dopo un `await` non si calcola mai il nuovo stato da una variabile "vecchia" (che nel frattempo può essere cambiata). Si manda al reducer **il risultato ricevuto** (`dispatch({ tipo: "creata", conversazione })`) e lui lo applica allo stato di quel momento.

> **Alla lavagna:** "Il reducer è una funzione pura: ogni evento del server diventa un'azione e il nuovo stato dipende solo da stato e azione, per questo lo testo con esempi."

## 7. Come il frontend segue gli eventi (esempio passo passo)

Il backend manda eventi SSE (vedi [[studio-streaming]]). `inviaMessaggio` li legge e per ciascuno chiama `dispatch({ tipo: "evento", ... })`; il reducer li passa ad `applicaEvento`. Esempio con "Quanto zucchero c'è nelle Oro Saiwa?":

| Evento | Cosa cambia nello stato |
|---|---|
| (click su Invia) `invio_iniziato` | compaiono subito il messaggio dell'utente e un messaggio assistente vuoto, `in_corso`, con id provvisori; `generazioneAttiva` = questa conversazione, il campo si disabilita |
| `avvio` | gli id provvisori diventano quelli veri; il titolo nella barra laterale si aggiorna |
| `passaggio_inizio` (ragionamento) | si aggiunge un passaggio `in_corso` con `espanso: true` |
| `passaggio_delta` | il testo si accoda a **quel** passaggio (cercato per `passaggio_id`) |
| `passaggio_fine` | il passaggio diventa `ok`, ha la durata e `espanso: false`: la riga si richiude da sola |
| `passaggio_inizio` / `passaggio_fine` (strumento) | stessa cosa; due strumenti in parallelo hanno id diversi e si chiudono ognuno per conto suo |
| `testo_delta` | il testo si accoda al contenuto, che React ridisegna come Markdown |
| `fonti`, `metriche` | si aggiungono le fonti, si riempiono modello, token/s e durata |
| `fine` | lo stato diventa `completato` (o `errore`); la lista si comprime nella riga "N passaggi · M strumenti · durata" ([[adr-006-lista-passaggi]]). La durata è il tempo reale (`max(inizio+durata) − min(inizio)`), non la somma: il ragionamento resta aperto durante gli strumenti e gli strumenti paralleli si sovrappongono, quindi sommare conterebbe lo stesso tempo più volte |

Un tipo di evento sconosciuto lascia il messaggio **identico** (`return m`): se il backend ne aggiunge uno nuovo, il frontend vecchio non si rompe. Alla fine il frontend ricarica la conversazione dal server, così i dati mostrati sono quelli definitivi.

> **Alla lavagna:** "Ogni evento è una piccola modifica a una copia del messaggio; l'ordine degli eventi è l'ordine delle modifiche."

## 8. Markdown sicuro (niente HTML grezzo)

Il testo dell'assistente è Markdown (tabelle, elenchi, grassetto) e lo disegna `react-markdown` con `remark-gfm` per le tabelle. Il punto delicato è la sicurezza: il testo lo scrive un modello, e potrebbe contenere `<script>alert(1)</script>`. Se lo inserissimo nella pagina come HTML il browser lo eseguirebbe (attacco **XSS**: un codice altrui girerebbe dentro la nostra pagina).

`react-markdown` per default **non interpreta l'HTML grezzo**: lo mostra come testo. Noi non aggiungiamo mai il plugin `rehype-raw`, che lo permetterebbe, e un test controlla che con `<script>...` nel testo non esista nessun elemento `script` nel DOM. I link, poi, si aprono in una nuova scheda con `rel="noopener noreferrer"`: senza, la pagina aperta potrebbe controllare la nostra tramite `window.opener`.

> **Alla lavagna:** "Il modello è una fonte non fidata: niente HTML grezzo, i link con noopener."

## 9. Se la connessione cade: la ricarica ogni 2 secondi

Il backend continua a generare e salvare anche se il browser smette di leggere ([[studio-streaming]]). Quindi:

- se lo stream si chiude **senza** l'evento `fine`, o c'è un errore di rete, mostriamo `Connessione interrotta`;
- se l'utente riapre una conversazione con un messaggio `in_corso` vede `Risposta in corso…`;
- in entrambi i casi un `useEffect` con `setInterval` chiede ogni 2 secondi lo stato (`/api/salute`) e ricarica la conversazione, finché `generazione_attiva` torna `null`. La *conversazione* però si ricarica solo se è quella che sta generando: chi legge un'altra conversazione non vede la vista saltare in fondo ogni 2 secondi. Il cleanup dell'effetto spegne il timer quando cambia la conversazione o ci si smonta.
- se invece è l'**utente** a cambiare conversazione, lo stream viene interrotto con un `AbortController` e **non** si mostra nessun errore (non è un guasto).

Lo stato "generazione in corso" è **globale**: nelle altre conversazioni il campo è disabilitato con "Risposta in corso in un'altra conversazione", perché LM Studio è uno solo.

> **Alla lavagna:** "Il polling è la scelta semplice: evita di dover riagganciare lo stream, e il backend salva comunque tutto."

## 10. Cronometro e passaggio "atteso" nella lista

Nella lista dei passaggi ([[adr-006-lista-passaggi]]) il passaggio in corso ha un indicatore che gira (solo CSS: `@keyframes`) e un **cronometro**: un piccolo componente che con `setInterval` si ridisegna 5 volte al secondo e mostra `adesso - inizio_ms`, portato a 0 se gli orologi non coincidono. Il timer si spegne nel *cleanup* dell'`useEffect` quando il passaggio finisce. La riga grigia "Scrittura risposta" mentre si aspetta il testo è **solo disegnata**: non è nello stato, quindi i conteggi della riga riassuntiva restano giusti.

**Quali righe si aprono.** Si possono aprire solo i passaggi che hanno qualcosa da mostrare: lo **strumento** (argomenti ed esito) e il **ragionamento** (il testo del thinking, apribile anche vuoto mentre è in corso perché il testo sta arrivando). «Lettura domanda», «Scrittura risposta» e «Caricamento modello» invece, per il [[contratto-app-agente]], segnalano solo inizio e fine: il loro riquadro sarebbe sempre vuoto. Prima erano comunque pulsanti e aprivano un riquadro vuoto; ora sono righe semplici (un `<div>`, non un `<button>`), con la stessa icona, lo stesso nome e la stessa durata. Lo decide una funzioncina, `haDettaglio(p)`, in `ListaPassaggi.tsx`. Le righe apribili hanno una piccola freccia e `aria-expanded`, così chi vede e chi usa uno screen reader sanno che lì c'è qualcosa da aprire.

> **Alla lavagna:** "Un elemento cliccabile promette qualcosa. Se il click non mostra niente, il pulsante sta mentendo: meglio non metterlo."

## 11. Selettori di modello e ragionamento (tappa 10)

Nell'intestazione della chat ci sono due controlli ([[adr-004-scelta-modello-dal-client]], design §9): il **modello** e, solo se il modello ragiona, il **livello di ragionamento**. Ogni cambio manda subito un `PATCH` e vale dal messaggio successivo. Se scegli un modello nuovo, il livello diventa il `predefinito` di quel modello (o si azzera se non ragiona). Lo stato si aggiorna con la **risposta** del server (`conversazione_modificata`), non con un valore calcolato prima dell'`await`. I selettori sono spenti mentre la conversazione sta generando: cambiare modello a metà turno non cambierebbe quel turno e confonderebbe.

### `aria-disabled` e non `disabled`

I modelli senza tool calling devono essere **visibili ma non selezionabili**, e quando l'utente ci prova deve comparire il motivo ("Disattivato: il modello non supporta il tool calling..."). Con l'attributo HTML `disabled` il browser non manda né il click né il fuoco: il motivo non potrebbe mai comparire. Per questo il selettore non è un `<select>`, ma una piccola lista fatta da noi:

- ogni opzione è un `<li role="option" tabIndex={0}>` dentro un `<ul role="listbox">`;
- quelle senza strumenti hanno `aria-disabled="true"` (per uno screen reader sono "disattivate") e uno stile attenuato, ma restano elementi normali: prendono il fuoco e i click;
- il nostro codice, al click, **non** chiama `onCambia` e mostra il motivo in una riga `role="status"` (gli screen reader la leggono da soli).

> **Alla lavagna:** "`disabled` toglie l'elemento dalle interazioni, quindi non può spiegare nulla. `aria-disabled` lo dichiara disattivato ma lo lascia cliccabile: lo disattiviamo noi nel codice."

### Accessibilità da tastiera

Chi non usa il mouse deve poter fare tutto:

- `tabIndex={0}` mette le opzioni nell'ordine del tasto Tab (un `<li>` normale non prende il fuoco);
- **Invio** e **Spazio** sull'opzione a fuoco fanno ciò che farebbe il click (`e.preventDefault()` evita che lo Spazio scorra la pagina);
- **Esc** chiude la lista: il gestore sta sul contenitore, così funziona da qualunque elemento interno.

I test ricreano questi gesti con `userEvent` (click, `keyboard("{Enter}")`, `keyboard(" ")`) e controllano che `onCambia` non sia stato chiamato.

### Perché l'invio resta abilitato se l'agente non risponde

L'elenco dei modelli viene dall'agente. Se `GET /api/modelli` fallisce, lo stato ricorda `modelli = null` e `agenteRaggiungibile = false`: i selettori si spengono con "Agente non raggiungibile". Ma **non sappiamo** quali modelli esistano, quindi non possiamo dire che quello della conversazione sia sparito: l'invio resta abilitato e l'eventuale errore comparirà nella conversazione, come per ogni altro guasto. Le conversazioni restano consultabili. L'invio si blocca **solo** se l'elenco è stato ottenuto e il modello della conversazione non c'è ("modello non più disponibile"). Se la conversazione non ha nessun modello non si blocca nulla: ci pensa il backend con l'errore `nessun_modello`.

> **Alla lavagna:** "Bloccare l'invio senza sapere se il modello esiste sarebbe una supposizione: preferiamo lasciare che sia il backend a dire la verità."

## Autoscroll della chat

`VistaChat` scorre in fondo a ogni aggiornamento dei messaggi (token in arrivo, ricarichi ogni 2 s), ma **solo se l'utente è già vicino al fondo** (entro 80 px, funzione pura `vicinoAlFondo` in `stato/scorrimento.ts`). Un riferimento (`useRef`) aggiornato da `onScroll` ricorda lo stato; così durante un turno lungo si può scorrere in alto per rileggere senza essere riportati giù. Quando l'utente invia un messaggio, o cambia conversazione, si torna sempre in fondo.

## La nuova grafica «L'etichetta»

> **Superata** dalla grafica v2: vedi [[#La grafica v2 «Assistente culinario»]] in fondo a questa pagina. Resta come storia e per le tecniche ancora valide (variabili CSS, `100dvh`, off-canvas).

Spec: [[2026-11-25-grafica-design]]; piano: [[2026-11-25-grafica-piano]]. L'idea: ogni risposta ha la sua "etichetta nutrizionale" (strumenti, fonti, tempi), su carta e inchiostro con un verde oliva. Qui spieghiamo le tecniche usate, con il codice vero.

### Colori come variabili CSS: un colore, un compito

In `stili.css` ogni colore vive una volta sola in `:root`, come **custom property**; il resto del file scrive `var(--nome)`. Cambiare un colore è un ritocco in un punto.

```css
:root {
  --farina: #f2efe8;   /* fondo della pagina */
  --pomodoro: #b83c26; /* SOLO invio, passaggio in corso, errori */
}
```

La regola è "un colore, un compito": il pomodoro compare solo dove succede qualcosa (invio, passaggio in corso, errore), così quando lo vedi sai che richiede attenzione. Se lo usassimo anche per decorare, perderebbe significato. Per lo stesso motivo i colori del Nutri-Score sono riservati ai dati nutrizionali.

`--pomodoro` era `#C8442D`, ma su `--farina` il contrasto era 4,2:1, sotto la soglia **AA** (4,5:1 per il testo normale). L'abbiamo scurito a `#B83C26`: circa 4,9:1 su farina e 5,7:1 con testo bianco sopra. Gli errori e il pulsante di invio ora sono leggibili anche da chi vede poco.

### Font locali con @fontsource

```tsx
import "@fontsource/archivo/400.css";
import "@fontsource/archivo/700.css";
```

I caratteri (oggi Figtree e Bricolage Grotesque, vedi «La grafica v3» più sotto) arrivano dai pacchetti npm, quindi vengono impacchettati con l'app: **nessuna chiamata a Google Fonts**. In classe, senza internet o con la rete della scuola, la grafica è identica.

### Layout a griglia e `100dvh`

```css
.layout { display: grid; grid-template-columns: var(--larghezza-barra) 1fr; height: 100vh; height: 100dvh; }
```

Due colonne: barra fissa di 288px e `1fr` ("tutto il resto") per la chat. `100dvh` è l'altezza *dinamica* dello schermo: su telefono la barra degli indirizzi si nasconde e riappare, e con `100vh` il fondo (il campo messaggio) verrebbe tagliato. La riga `100vh` prima serve da ripiego: i browser che non capiscono `dvh` ignorano la seconda riga e usano la prima.

### Telefono e la regola della cascata

Sotto i 900px si usa `@media (max-width: 900px)`: la griglia diventa a una colonna e la barra diventa un pannello a scomparsa. Qui c'è il bug vero trovato dalla revisione finale: **una media query non aggiunge specificità**. Se due regole hanno lo stesso selettore, vince **quella scritta dopo**. Quindi il blocco `@media` va **dopo** la regola base; se lo metti prima, la regola base lo sovrascrive e il telefono mostra lo stile del computer, senza nessun errore. Per questo in `stili.css` ogni sezione ha prima la base e poi il suo `@media`.

### Il pannello a scomparsa (off-canvas)

```css
@media (max-width: 900px) {
  .barra-laterale { position: fixed; transform: translateX(-100%); visibility: hidden;
    transition: transform 200ms ..., visibility 0s linear 200ms; }
  .barra-laterale.aperta { transform: translateX(0); visibility: visible;
    transition: transform 200ms ..., visibility 0s; }
}
```

Chiuso, il pannello è spostato fuori schermo con `transform`. Ma spostato non vuol dire nascosto: con Tab si potrebbe ancora arrivare ai suoi pulsanti. Per questo c'è anche `visibility: hidden`, **ritardata** di 200ms (`visibility 0s linear 200ms`): resta visibile mentre scivola via, poi sparisce per tastiera e screen reader. All'apertura il ritardo è 0 e torna visibile subito.

Poi la gestione del **focus**, in `BarraLaterale.tsx` e `App.tsx`:

```tsx
const nuovaRef = useRef<HTMLButtonElement>(null);
useEffect(() => {
  if (aperta) nuovaRef.current?.focus();   // all'apertura il focus entra nel pannello
}, [aperta]);
```

`useRef` tiene un riferimento al bottone vero nel DOM; quando il pannello si apre ci mettiamo il focus, altrimenti chi usa la tastiera resterebbe sul pulsante menu, ora dietro il velo. Alla chiusura `App` fa il contrario e rimette il focus sul pulsante menu (un secondo `useRef` ricorda se prima era aperta).

Per **Esc** si ascolta la finestra, ma solo mentre il pannello è aperto:

```tsx
useEffect(() => {
  if (!aperta) return;
  function suTasto(e: KeyboardEvent) { if (e.key === "Escape") suChiudi(); }
  window.addEventListener("keydown", suTasto);
  return () => window.removeEventListener("keydown", suTasto); // cleanup
}, [aperta, suChiudi]);
```

Il *cleanup* toglie l'ascoltatore alla chiusura, altrimenti ne resterebbe attaccato uno alla finestra a ogni apertura. C'è un caso delicato: se stai rinominando una voce e premi Esc, vuoi annullare la rinomina, non chiudere il pannello. Per questo il campo di rinomina chiama `e.stopPropagation()` sull'Esc: l'evento non sale fino alla finestra.

### `:focus-visible` e `prefers-reduced-motion`

`:focus-visible` disegna l'anello di focus **solo** quando serve (navigazione da tastiera), non a ogni click del mouse. Sullo sfondo oliva l'anello è chiaro (`--su-oliva`), sulla carta è scuro: sempre visibile.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
```

Chi ha chiesto al sistema operativo "meno animazioni" non le vede. Dettaglio: senza rotazione la rotellina diventerebbe un cerchio con un lato colorato, quindi per lei c'è una regola apposta (un pallino pieno fisso).

### Funzioni pure per i giorni: `formato.ts`

La barra raggruppa le conversazioni in "Oggi", "Ieri", "23 novembre". Le funzioni sono pure (si testano senza React):

```ts
function chiaveGiorno(data: Date): number {
  return data.getFullYear() * 10000 + (data.getMonth() + 1) * 100 + data.getDate();
}
```

`gruppoGiorno` confronta **numeri** come `20261125` e non stringhe o ore UTC: confrontare stringhe ISO in UTC sbaglia giorno vicino a mezzanotte a causa del fuso orario; con la chiave del giorno *locale* no. Una data futura (orologi di container e browser non allineati) finisce in "Oggi". "Ieri" si calcola sul calendario (`getDate() - 1`), non sottraendo 24 ore, che sbaglia nei giorni del cambio d'ora. `raggruppaPerGiorno` poi scorre la lista già ordinata e apre un nuovo gruppo quando l'etichetta cambia: **non riordina**, perché l'ordine che vede l'utente è quello del backend.

### L'Etichetta della risposta

`EtichettaRisposta.tsx` mostra una riga solo se il dato esiste:

```tsx
if (m.fonti.length === 0 && m.modello_id === null && strumenti === 0) return null;
...
{strumenti > 0 && (<div className="riga riga-principale">...</div>)}
```

`return null` significa "non disegnare niente": una risposta senza strumenti né fonti non ha un'etichetta vuota. Ogni riga è condizionata (`condizione && <riga>`), così non compaiono mai righe con "null". Un dettaglio di accessibilità, spiegato nel commento del codice: l'etichetta è una `<section>` **senza nome accessibile**. Con `aria-labelledby` diventerebbe un *landmark* ("region"), e in una conversazione lunga ci sarebbero decine di landmark identici, uno per risposta: la navigazione per landmark dello screen reader diventerebbe inutile. Basta il titolo `<h3>`.

### Tabelle che scorrono

Il Markdown produce `<table>`, che su telefono può essere più larga dello schermo. Le tabelle sono avvolte in un contenitore:

```css
.tabella-scorrevole { overflow-x: auto; margin: 8px 0 14px; }
```

Scorre la tabella, non la pagina intera.

### Icone SVG (`Icona.tsx`)

Prima c'erano caratteri come ✓ ▾ ⋯. Un carattere si disegna con il font del sistema: forma e spessore cambiano da un computer all'altro e a volte diventa un'emoji colorata. Un **SVG** è identico ovunque, e tutte le icone hanno lo stesso tratto (2px, estremi arrotondati). Il colore è `currentColor`: l'icona prende il colore del testo intorno. Le icone sono decorative, quindi `aria-hidden`: lo screen reader legge il testo del pulsante (o il suo `aria-label`), non "immagine".

### L'evidenza «appena concluso»

Quando un passaggio finisce, la sua riga si illumina di oliva e sfuma in 1,2 secondi:

```css
.lista-passaggi.in-corso .passaggio-ok { animation: appena-concluso 1.2s ease-out; }
```

Il selettore richiede la classe `in-corso` sulla lista: l'animazione vale **solo mentre la risposta si sta generando**. Senza questa condizione, ogni volta che riapri una conversazione vecchia tutti i passaggi lampeggerebbero, perché gli elementi `.passaggio-ok` vengono creati di nuovo.

### Domande che potrebbero farti alla lavagna

- **Perché hai scurito il rosso?** Su farina il contrasto era 4,2:1, sotto AA (4,5:1). Con `#B83C26` è circa 4,9:1, e col testo bianco sul pulsante circa 5,7:1.
- **Perché il blocco `@media` sta dopo le regole base?** Una media query non aumenta la specificità: tra due regole uguali vince l'ultima scritta. Se sta prima, viene annullata senza errori.
- **Perché `transform` e anche `visibility` per nascondere il pannello?** `transform` lo sposta ma Tab lo raggiunge ancora; `visibility: hidden` (ritardata di 200ms per tenere l'animazione) lo toglie a tastiera e screen reader.
- **Perché i font non vengono da Google?** Con `@fontsource` sono nel pacchetto: nessuna richiesta esterna, funziona offline.
- **A cosa serve `stopPropagation` nel campo di rinomina?** Esc deve annullare solo la rinomina; senza lo stop l'evento salirebbe alla finestra e chiuderebbe anche il pannello.
- **Perché `gruppoGiorno` usa un numero come 20261125?** Confrontare giorni *locali* come numeri evita gli errori di fuso orario e di cambio d'ora che si hanno con le stringhe UTC o sottraendo 24 ore.


## La grafica v3 «Il sacchetto della bottega»

Spec: [[2026-12-15-grafica-v3-design]]. L'utente ha chiesto una struttura pulita e chiara, una piccola mascotte, colori nuovi e di **togliere l'aspetto tipico delle chat AI** (macchie sfocate, vetro, freccia tonda). L'idea: la spesa finisce nel sacchetto della bottega, e ogni esito porta il suo timbro. Le funzioni non sono cambiate: è cambiato solo *come appaiono*.

### Perché un mondo «di carta» e non un'altra palette a caso
Una chat qualsiasi si riconosce per tre cose: grigi neutri, effetti di vetro e una freccia tonda. Qui ogni scelta viene invece da un oggetto che chi fa la spesa conosce: la **carta kraft** del sacchetto (la barra laterale), la **carta bianca** del bancone (il fondo), un solo **inchiostro** per il testo e il **verde del tampone** per le azioni («Invia», le spunte). Bordi netti da 2px e linee tratteggiate (come uno strappo nella carta) sostituiscono ombre e sfocature.

### Un colore, un compito
Ogni colore è una variabile CSS con **un solo** lavoro: inchiostro = testo, verde = azione o «fatto», kraft = struttura, rosso = errore, colori Nutri-Score = solo dati nutrizionali. Il tema scuro ridefinisce le stesse variabili con `[data-tema="scuro"]`, esattamente come nella v2 (vedi sotto «Due temi con le variabili CSS»). Accanto a ogni token il CSS annota il contrasto misurato (es. `7,5:1`): così si dimostra il rispetto delle WCAG AA.

### La mascotte è un componente React che disegna un SVG
`Mascotte.tsx` disegna il sacchetto **visto di tre quarti** con pochi tracciati SVG: la facciata (il bordo seghettato è calcolato con un ciclo, 16 dentini), il soffietto laterale più scuro, la bocca aperta e due manici. Il «trucco» della vista di tre quarti è solo l'ordine di disegno: prima il manico dietro e la bocca, poi i prodotti, poi il manico davanti, il soffietto e la facciata, che copre i prodotti dalla bocca in giù. Il manico di carta ritorta sono due tratti sovrapposti sullo stesso percorso: uno largo e scuro, uno sottile chiaro e tratteggiato (`strokeDasharray`), che sembra la torsione della carta. Riceve due props:

```tsx
<Mascotte stato="attesa" pieni={passiFatti} />
```

- `stato` (`saluta` | `attesa` | `ferma`) diventa una classe CSS (`mascotte-attesa`) che sceglie l'animazione: saltello, fruscio, battito delle palpebre.
- `pieni` dice quanti prodotti mettere nel sacchetto. `VistaChat` lo calcola contando i passaggi **conclusi** della risposta in corso; `PRODOTTI.slice(0, quanti)` monta un prodotto in più a ogni passaggio, e poiché React lo **monta** solo in quel momento, la sua animazione CSS d'entrata («cade dentro») parte proprio allora.
- È decorativa (`aria-hidden="true"`): lo screen reader legge il testo accanto, «Sto preparando la risposta…», nel `role="status"`.

Una trappola incontrata: un'animazione CSS che usa `transform` **sostituisce** l'attributo `transform` di un elemento SVG. Il porro era ruotato con `transform="rotate(-14 …)"` sul gruppo animato e la rotazione spariva: la soluzione è mettere la rotazione su un gruppo **interno**.

### Lo stato si legge dalla forma, non solo dal colore
Nella lista dei passaggi: timbro **pieno** = fatto, cerchio **tratteggiato che gira** = in corso, tratteggiato **fermo** = atteso, croce e nome **barrato** = errore. Chi non distingue i colori (o guarda un proiettore sbiadito) capisce lo stesso. Ogni riga è una griglia a quattro colonne (`segno | nome | durata | freccia`): la durata sta sempre allineata a destra, anche quando la freccia manca, perché le colonne sono fissate per classe (`.riga-passaggio > small { grid-column: 3 }`).

### Il biglietto con l'angolo piegato
Il messaggio dell'utente usa `clip-path: polygon(...)` con cinque punti per «tagliare» l'angolo in basso a sinistra, e uno pseudo-elemento `::before` di 14×14 px con un gradiente a metà netta (`transparent 50%, colore 50%`) che disegna la piega. Nessuna immagine.

### Nome accessibile e scritta visibile
I pulsanti del tema mostrano «Chiaro» e «Scuro» ma il loro nome per lo screen reader è «Tema chiaro» / «Tema scuro»: la scritta visibile **è contenuta** nel nome (regola WCAG 2.5.3 «Label in name»), così chi comanda il computer con la voce può dire «clic chiaro».

## La grafica v2 «Assistente culinario» (superata)

> Questa sezione descrive la grafica **precedente**, sostituita dalla v3 qui sopra: macchie, vetro, caratteri Fell e capolettera non esistono più nel codice. Le tecniche generali (variabili CSS per i temi, pillola del modello, livelli di pensiero) restano valide.

Spec: [[2026-11-27-grafica-v2-design]]; piano: [[2026-11-27-grafica-v2-piano]]; livelli di pensiero: [[adr-010-quattro-livelli-pensiero]]. Il nome del prodotto è stato scelto («Assistente culinario»). Rispetto alla v1 cambiano tavolozza (prugna e mango), barra laterale riducibile, pillola del modello nel campo di scrittura e dettagli della risposta. Qui le tecniche nuove, con il codice vero.

### Due temi con le variabili CSS
Il tema chiaro è in `:root`; quello scuro **ridefinisce le stesse variabili** quando `<html>` ha `data-tema="scuro"`:

```css
[data-tema="scuro"] {
  --fondo: #1c1726;
  --superficie: rgba(43, 34, 56, 0.62);
  --superficie-piena: #2b2238;
```
Nessun componente sa di che tema è: usano `var(--fondo)` e il browser prende il valore giusto.

### Lo script in `index.html`: il tema prima del primo disegno
Se il tema lo impostasse React in un effetto, in tema scuro si vedrebbe per un istante la pagina chiara (il «lampo bianco»). Per questo in `index.html` c'è un piccolo script **inline**, eseguito prima che il browser disegni:

```js
var tema = null;
try { tema = localStorage.getItem("tema"); } catch (e) {}
if (tema !== "chiaro" && tema !== "scuro") {
  tema = matchMedia("(prefers-color-scheme: dark)").matches ? "scuro" : "chiaro";
}
document.documentElement.dataset.tema = tema;
```
Deve seguire la stessa regola di `temaIniziale()` in `stato/preferenze.ts`: prima la scelta salvata, poi il sistema.

### `localStorage` in `try/catch` e «salva solo se l'utente sceglie»
In navigazione privata o con i dati del sito bloccati `localStorage` **lancia un'eccezione**: `leggiPreferenza` e `salvaPreferenza` la assorbono, così l'app funziona comunque (la scelta vale solo per la sessione). Inoltre si salva **solo quando l'utente clicca** il selettore del tema, mai all'avvio: finché non sceglie, il tema segue il sistema (il *default*); appena sceglie, la sua *preferenza* vince.

### Barra laterale ridotta a 72 px
Il layout è una griglia la cui prima colonna legge una variabile; ridurre la barra vuol dire solo **ridefinirla**:

```css
.layout { display: grid; grid-template-columns: var(--larghezza-barra) 1fr; }
@media (min-width: 901px) {
  .layout { transition: grid-template-columns 0.25s ease; }
  .layout.ridotta { --larghezza-barra: 72px; }
}
```
Sotto i 900 px la barra è il pannello a scomparsa e non si riduce.

### Il «+» che mostra la scritta dopo 1,5 s
La scritta «Nuova conversazione» ha `max-width: 0` e compare con il mouse sopra, **ritardata** da `transition-delay`; con la tastiera (`:focus-visible`) compare subito, perché chi naviga con Tab non deve aspettare:

```css
.pulsante-nuova:hover .scritta { max-width: 220px; opacity: 1; transition-delay: 1.5s; }
.pulsante-nuova:focus-visible .scritta { max-width: 220px; opacity: 1; transition-delay: 0s; }
```
Il ritardo evita che la scritta lampeggi quando il mouse passa solo di lì.

### Vetro, sfocature e un fondo che deve essere pieno
`backdrop-filter: blur(16px)` sfoca ciò che sta **dietro** un elemento semitrasparente (l'effetto vetro del campo di scrittura e della testata). Attenzione: un elemento con `backdrop-filter` diventa il «backdrop root» per i suoi figli, quindi un secondo `backdrop-filter` annidato **non sfoca** ciò che sta fuori dal genitore. Il menu del modello sta dentro la scheda del campo: con un fondo semitrasparente si leggerebbero i messaggi attraverso il menu, perciò usa un fondo pieno (`background: var(--superficie-piena)`).

Le «macchie» colorate dietro la pagina sono tre cerchi con `filter: blur(70px)` su un contenitore `position: fixed; z-index: -1; pointer-events: none` (così non intercettano i clic). Chi ha attivato `prefers-reduced-transparency` toglie il vetro:

```css
@media (prefers-reduced-transparency: reduce) {
  .campo-scheda, .intestazione { background: var(--superficie-piena); backdrop-filter: none; }
}
```

### Font storici locali e il capolettera
I font vengono dai pacchetti `@fontsource` (importati in `main.tsx`, nessuna richiesta a Google a runtime): **IM Fell English** e **French Canon** sono i caratteri «Fell», incisi intorno al 1670 a Oxford. Il capolettera del benvenuto è una `<span>` **attaccata** al resto della parola:

```tsx
<h2 className="benvenuto"><span className="iniziale">B</span>envenuto, accomodati a tavola.</h2>
```
Senza spazi tra la span e «envenuto» lo screen reader legge «Benvenuto» intero: il nome accessibile non si spezza.

### La pillola del modello e i quattro livelli
La pillola mostra un nome breve. `nomeBreve` toglie le taglie **dalla fine** con una regex (una lettera facoltativa, un numero, la B):

```ts
const TAGLIA = /^[A-Za-z]?\d+(\.\d+)?B$/i;   // "Gemma 4 E2B" -> "Gemma 4"
```
I livelli sono quattro (`off`, `bassa`, `media`, `alta`, ADR-010). Le conversazioni vecchie possono avere `"on"` o niente: `livelloDaNormalizzare` dice se il livello salvato non è tra i quattro, e un `useEffect` in `App.tsx` lo salva come `"medium"`, così all'agente arriva lo stesso livello che l'utente vede. Scegliere **lo stesso modello** già selezionato non azzera il livello.

### Il pattern «disclosure»
Il pulsante della pillola apre un pannello: schema *disclosure*. Si usano `aria-expanded` (aperto o chiuso) e `aria-controls` (quale pannello). Non `aria-haspopup="true"`: significa «apre un **menu**» (role `menu`, con frecce e tutto il resto), e il nostro pannello contiene una lista di scelta e quattro pulsanti, non è un menu.

### Invio rotondo: 38 px visibili, 44 px cliccabili
Il bersaglio minimo è 44 px, ma il disegno ne vuole 38. Si fa un pulsante da 44 px con `padding: 3px` e `background-clip: content-box`: il colore riempie solo l'interno, i 3 px intorno sono trasparenti ma cliccabili. Da disabilitato si usa `background-color` e non `background`, perché la scorciatoia azzererebbe il `background-clip`.

### Un titolo visibile solo a chi non vede
Nei dettagli della risposta c'è `<h3 className="solo-lettore-schermo">Dettagli della risposta</h3>`: la classe lo nasconde alla vista ma non allo screen reader, che lo trova saltando di titolo in titolo. La `<section>` resta senza nome (con `aria-labelledby` diventerebbe un landmark `region`, e in una chat lunga ce ne sarebbero decine uguali).

### La regola della cascata e il bug vero
A parità di specificità vince la regola scritta **dopo**. Ogni `@media` che modifica una regola base deve quindi stare **dopo** quella regola. Il bug reale: `.pulsante-pannello { display: none }` nel blocco per telefono stava *prima* della regola base `.pulsante-pannello`, che lo annullava: su telefono il pulsante «Riduci la barra» restava visibile e inutile. Corretto spostandolo in un `@media (max-width: 900px)` dopo la regola base.

### Domande che potrebbero farti alla lavagna (grafica v2)
1. **Perché uno script inline in `index.html` e non un effetto React?** Perché deve girare prima del primo disegno; un effetto parte dopo e si vedrebbe il lampo del tema sbagliato.
2. **Perché `try/catch` attorno a `localStorage`?** In navigazione privata o con dati bloccati lancia eccezioni; così l'app funziona lo stesso, senza salvare.
3. **Perché il menu del modello ha il fondo pieno?** `backdrop-filter` annidato non sfoca ciò che sta fuori dalla scheda: con il fondo semitrasparente si leggerebbero i messaggi attraverso.
4. **Perché `aria-expanded` e non `aria-haspopup`?** Il pannello non è un menu (role `menu`); `aria-haspopup="true"` promette frecce e comportamento da menu che non abbiamo.
5. **Come fa l'invio a essere 38 px ma cliccabile su 44?** `padding: 3px` e `background-clip: content-box`: il colore copre solo l'interno.
6. **Perché la scritta del «+» ha un ritardo di 1,5 s?** Per non farla lampeggiare al passaggio del mouse; con la tastiera (`:focus-visible`) invece compare subito.

## La presentazione «Il capolettera»
Specifica normativa: [[2026-11-28-presentazione-design]]. Riferimento visivo: `.impeccable/reference/bozza-presentazione.html`. Codice: `componenti/Presentazione.tsx` e la sezione dedicata di `stili.css`.

### Un timer, non `animationend`
Lo strato si smonta con un `setTimeout` (4500 ms la lunga, 1300 ms la breve), non quando finisce un'animazione. Motivo: ci sono decine di animazioni (la «A», ogni lettera, lo svolazzo) e bisognerebbe sapere quale finisce per ultima; inoltre con `prefers-reduced-motion` le animazioni sono disattivate e `animationend` non arriverebbe mai. Un timer si prova con i timer finti di Vitest. Le durate in TypeScript e in CSS hanno lo stesso valore e un commento che le collega.

### `key` per rimontare e ripartire
Il click sul nome nella barra incrementa un contatore passato come `key` al componente. React, vedendo una `key` diversa, **smonta e rimonta** il componente: stato, timer e animazioni CSS ripartono da zero, senza codice di «reset». Il timer è pulito nella funzione di ritorno dell'`useEffect`, quindi non ne resta mai acceso più di uno.

### `stroke-dashoffset` per «disegnare» una lettera
La «A» è un `<text>` SVG con un contorno (`stroke`) e il riempimento trasparente all'inizio (`fill-opacity: 0` è nel fotogramma `from` di `traccia`, che con `fill-mode: both` vale anche prima che l'animazione parta, non nello stile di base). Con `stroke-dasharray: 1400` (più lungo del contorno) e `stroke-dashoffset` che scende da 1400 a 0, il tratto compare poco alla volta, come se una penna lo tracciasse. Verso la fine `fill-opacity` sale a 1 e la lettera si riempie.

### La prima volta si ricorda in `localStorage`
Chiave `presentazione-vista`, valore `"1"`, letta e scritta con `leggiPreferenza` / `salvaPreferenza` (che non lanciano mai eccezioni). Si salva **all'avvio** della versione lunga, non alla fine: chi ricarica a metà non la rivede intera. Se `localStorage` non c'è, si vede sempre la lunga.

### Chiusura anticipata senza «scatti»
Con click o Esc lo strato svanisce in 200 ms. Gli elementi sono due: lo strato esterno (`.presentazione`) copre lo schermo e fa la dissolvenza con una `transition` sull'opacità; la scena interna (`.presentazione-scena`, con lo sfondo e l'SVG) porta l'uscita finale `esci`. Servono due livelli perché un elemento la cui opacità è guidata da un'animazione non riesce ad avviare una `transition` sulla stessa proprietà quando l'animazione viene tolta (in Chrome salta direttamente a 0); con due elementi le opacità si moltiplicano e anche chiudere durante `esci` è morbido. Le animazioni di scena, lettere e svolazzo vengono messe in pausa nello stesso istante: altrimenti una lettera in ritardo potrebbe comparire proprio mentre lo strato sparisce.

Esc è ascoltato sulla finestra in **fase di cattura** e ferma la propagazione: sul telefono il pannello laterale ascolta Esc a sua volta (fase di bolla) e, senza questo accorgimento, si chiuderebbe anche lui dietro la presentazione.

### Domande che potrebbero farti alla lavagna (presentazione)
1. **Perché un timer e non `animationend`?** Perché le animazioni sono molte, non si sa quale finisce per ultima, e con movimento ridotto non partono: il timer è prevedibile e testabile.
2. **Come riparte la presentazione quando clicco il nome?** Cambia la `key` del componente: React lo rimonta e tutto riparte da zero.
3. **Come si «disegna» una lettera con il CSS?** `stroke-dasharray` pari alla lunghezza del tratto e `stroke-dashoffset` animato fino a 0.

## Le azioni dentro la voce (rinomina ed elimina)

Il design è in [[2026-11-28-voce-azioni-design]]. Prima, «•••» apriva un menu fluttuante; ora la voce stessa si trasforma.

### Perché il menu fluttuante allungava l'elenco
Un elemento con `position: absolute` dentro un contenitore con `overflow: auto` (qui `.gruppi`) conta nell'area scorrevole: se esce dal bordo in basso, il contenitore diventa più lungo e compare lo scroll, oppure il menu resta tagliato. Succedeva soprattutto sull'ultima voce. La soluzione è non uscire dal flusso: la riga cambia contenuto, resta nello stesso posto e cresce al massimo di una riga (il suggerimento «Invio per salvare…»). Per quell'unico caso, aprendo la rinomina chiamiamo `scrollIntoView({ block: "nearest" })`, così la riga dei tasti non resta fuori vista.

### Un solo stato `modo`, non più booleani
Con più booleani (ad esempio `staModificando`, `staEliminando`...) la combinazione «modifico ed elimino insieme» sarebbe possibile per errore. Con `type Modo = "riposo" | "azioni" | "conferma" | "rinomina"` e `useState<Modo>` la voce è in **un solo** modo alla volta: gli stati impossibili non si possono nemmeno scrivere, e il JSX è un semplice elenco di `modo === "..."`.

### Click fuori: perché non sposta il focus
Un click fuori chiude la voce (ascoltiamo `pointerdown` sul documento, solo quando `modo !== "riposo"`); lo stesso fa il fuoco che esce dalla voce con Tab (`focusin`), così non restano mai due voci trasformate. Ma l'utente ha appena scelto un'altra cosa su cui cliccare: se rimettessimo il focus su «•••» gli ruberemmo quello che ha scelto. Esc, ✕ e Annulla invece riportano il focus su «•••», perché chi usa la tastiera deve ritrovare il punto da cui era partito.

### Domande che potrebbero farti alla lavagna (azioni nella voce)
1. **Perché un solo `useState<Modo>` e non tre booleani?** Con tre booleani ci sono 8 combinazioni e solo 4 hanno senso; con un'unione di stringhe le combinazioni impossibili non esistono.
2. **Perché un menu `position: absolute` in un `overflow: auto` dava problemi?** Perché il contenitore scorrevole ne include l'area: sull'ultima voce allunga lo scroll o il menu viene tagliato; trasformare la riga nel flusso evita il problema.

## Domande di esempio, ricerca e «Copia»

Il design è in [[2026-11-28-esempi-cerca-copia-design]], il piano in [[2026-11-28-esempi-cerca-copia-piano]]. Tre aggiunte piccole, ognuna con un'idea da saper spiegare.

### Lo stato «sollevato» e il componente controllato
Prima il testo del campo stava dentro `CampoMessaggio` (`useState` lì dentro). Le domande di esempio però stanno **fuori** dal campo, in `VistaChat`: un componente non può cambiare lo stato interno di un altro. La soluzione classica di React è **sollevare lo stato** al genitore comune: ora `VistaChat` ha `const [testo, setTesto] = useState("")` e lo passa giù a `CampoMessaggio` come props `testo` e `suCambiaTesto`.

**Una bozza per conversazione.** `VistaChat` non viene ricreata quando si cambia chat: un solo `testo` farebbe «viaggiare» la bozza da una conversazione all'altra. Per questo lo stato è un oggetto `bozze` che associa a ogni id di conversazione il suo testo non inviato: `const testo = bozze[conversazioneId] ?? ""`, e `setTesto` aggiorna solo la voce della chat aperta (`{ ...prima, [conversazioneId]: nuovo }`). Cambiando chat ognuna ritrova la sua bozza; dopo l'invio si svuota solo quella. Le bozze vivono in memoria: ricaricando o chiudendo la pagina si perdono, come ha chiesto l'utente.

Un campo il cui valore arriva dalle props si chiama **componente controllato**: il `<textarea>` mostra sempre `value={testo}` e a ogni tasto chiama `suCambiaTesto`. Così chi sta sopra può anche *scrivere* nel campo: il click su una pillola fa `setTesto(domanda)`. Dopo serve mettere il cursore alla fine, ma il `<textarea>` contiene il nuovo testo solo dopo il disegno: per questo `scegliDomanda` usa `flushSync`, che applica subito l'aggiornamento, e poi `setSelectionRange(lunghezza, lunghezza)`. Il click **non invia**: chi presenta può ancora correggere la domanda.

### Cercare senza accenti: la normalizzazione NFD
In Unicode «é» si può scrivere come un carattere solo oppure come «e» + accento a parte. `testo.normalize("NFD")` sceglie sempre la seconda forma («scompone»); poi una espressione regolare toglie gli accenti (`/[\u0300-\u036f]/g`) e `toLowerCase()` toglie le maiuscole. Così «perche», «PERCHÉ» e «Perchè» diventano tutti «perche» (vedi `normalizzaRicerca` in `stato/formato.ts`).

Per evidenziare la parte trovata con `<mark>` serve la sua posizione nel titolo **originale**. Se il titolo fosse già scomposto, togliendo gli accenti le posizioni si sposterebbero: `trovaInTitolo` normalizza una lettera alla volta e ricorda da quale lettera originale viene ogni carattere. Il filtro si applica **prima** di raggruppare per giorno: così i gruppi senza voci trovate non nascono proprio. Il testo cercato è stato locale di `BarraLaterale` e non si salva: ricaricando riparte vuoto. Esc nel campo, solo se c'è testo da svuotare, svuota la ricerca e chiama `stopPropagation()`, altrimenti su telefono lo stesso Esc chiuderebbe anche il pannello; a campo vuoto Esc arriva alla finestra e chiude il pannello come sempre.

### Gli appunti e il «contesto sicuro»
`navigator.clipboard.writeText(testo)` è il modo moderno di copiare, ma il browser lo offre solo in un **contesto sicuro**: `https://` oppure `localhost`. Se l'app è aperta da un telefono via `http://192.168.…`, `navigator.clipboard` non esiste. Per quel caso `copiaTesto` (in `stato/appunti.ts`) usa il vecchio ripiego: una `<textarea>` invisibile con il testo, `select()`, `document.execCommand("copy")`, poi la toglie e rimette il focus dove era. La funzione non lancia mai eccezioni: restituisce `true` o `false`, e il pulsante mostra «Copiata» o «Copia non riuscita» per 2 secondi. Si copia il Markdown così com'è salvato: incollato nel rapporto di valutazione mantiene grassetti ed elenchi. Il pulsante c'è solo a risposta **completata**: durante lo streaming il testo è ancora a metà.

Un'area `aria-live="polite"` sempre presente nella pagina annuncia «Risposta copiata»: lo screen reader legge ciò che vi compare dentro, aspettando di aver finito la frase in corso.

### Un trabocchetto di flexbox trovato nel browser
Nella colonna della barra (`display: flex; flex-direction: column`) ogni elemento può **restringersi** (`flex-shrink: 1`) se l'elenco è più lungo dello spazio. Il «+» ha `height: 44px` ma, in un contenitore flex, il minimo di default è il suo contenuto (31 px): con 10 conversazioni scendeva a 31 px, e filtrando con la ricerca tornava a 44 px, facendo saltare il campo «Cerca…». Con `flex: none` l'elemento non si restringe più: a ridursi è solo l'elenco, che ha `overflow-y: auto` e scorre.

### Domande che potrebbero farti alla lavagna (esempi, ricerca, copia)
1. **Perché il testo del campo sta in `VistaChat` e non in `CampoMessaggio`?** Perché anche le domande di esempio, che stanno fuori dal campo, devono poterlo cambiare: lo stato si solleva al genitore comune e il campo diventa controllato.
2. **Come fa «perche» a trovare «Perché»?** `normalize("NFD")` separa la lettera dall'accento, una regex toglie gli accenti e `toLowerCase()` le maiuscole, sia sul titolo sia sul testo cercato.
3. **Perché c'è un ripiego per la copia?** `navigator.clipboard` esiste solo in un contesto sicuro (https o localhost); aprendo l'app da un altro dispositivo in http serve il vecchio `execCommand("copy")` su una textarea temporanea.

## Il pulsante «Ferma» (2026-12-10)

Decisione: [[adr-031-pulsante-ferma]]; lato backend: [[studio-streaming]] § 9.1.

- **Dove compare.** In `CampoMessaggio` c'è una variabile `mostraFerma = inAttesa && onFerma !== undefined`: quando la conversazione aperta sta generando (`inAttesa`, cioè `qui` in `VistaChat`), al posto della freccia «Invia» si disegna un pulsante con l'icona quadrata e `aria-label="Ferma la risposta"`. Non ha `disabled`: è proprio il pulsante che deve funzionare mentre il campo è spento.
- **Cosa fa il clic.** `App.ferma()` chiama `interrompiGenerazione(id)` (`POST …/interrompi`) e **non cambia lo stato da solo**. La fine arriva come sempre dal backend: nello stream (`errore` + `fine`) se lo stiamo leggendo, altrimenti con il controllo ogni 2 secondi. Una sola strada per chiudere una risposta = meno casi da gestire.
- **Il 409 si ignora.** Se la risposta finisce da sola un attimo prima del clic, il backend risponde 409 «niente da fermare»: non è un errore per l'utente, quindi non mostriamo nulla.
- **Icona.** Un `<rect>` pieno (`fill="currentColor"`) nello stesso sistema SVG delle altre icone (`Icona.tsx`).

### Domande da lavagna
1. **Perché il pulsante Ferma non è disabilitato come il campo?** Perché serve proprio mentre la risposta è in corso, cioè quando il campo è spento.
2. **Perché `ferma()` non aggiorna lo stato dell'interfaccia?** Perché la chiusura vera la decide il backend e arriva con gli stessi eventi di un errore: così c'è un solo percorso.
3. **Cosa vede l'utente dopo?** Il testo scritto fino a quel momento e sotto il riquadro «Risposta interrotta.»; la risposta non viene mandata all'agente nei turni dopo.
