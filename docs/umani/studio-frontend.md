---
tags: [studio, frontend, react, sse, umani]
stato: bozza
aggiornato: 2026-11-24
---

# Studio: il frontend React (tappe 8 e 9)

Cosa fanno queste tappe: la parte che vedi nel browser, con la barra laterale delle conversazioni (tappa 8), la chat in streaming con la lista dei passaggi (tappa 9, sezioni 6-9), e il codice che parla con il backend. Il design completo è in [[2026-11-24-applicazione-design]] (§10); per lo streaming lato Rust vedi [[studio-streaming]]; i termini nuovi sono nel [[glossario]].

## 1. Componenti React e stato

Un **componente** è una funzione che riceve dei dati (le *props*) e restituisce ciò che va disegnato. Noi ne abbiamo tre:

- `App` — contiene lo **stato** (elenco conversazioni, quale è aperta) e le funzioni che lo cambiano;
- `BarraLaterale` — disegna il pulsante e l'elenco, non decide nulla;
- `VoceConversazione` — una riga dell'elenco, con il suo menu e il campo di rinomina.

Lo **stato** si crea con `useState`: React ridisegna il componente ogni volta che lo cambi.

```tsx
const [conversazioni, setConversazioni] = useState<ConversazioneSintesi[]>([]);
const [apertaId, setApertaId] = useState<string | null>(null);
```

I dati scendono con le props, le azioni salgono con le funzioni: `BarraLaterale` non sa *come* si elimina, chiama `suElimina(id)` e `App` fa il lavoro. Così ogni pezzo è piccolo e spiegabile.

`useEffect` esegue codice "a lato" del disegno, per esempio caricare l'elenco una volta sola all'avvio (l'array vuoto `[]` significa "una volta"):

```tsx
useEffect(() => {
  elencoConversazioni().then(setConversazioni).catch((e: Error) => setErrore(e.message));
}, []);
```

> **Alla lavagna:** "Lo stato sta in `App`; i figli ricevono dati e funzioni dalle props, e quando lo stato cambia React ridisegna."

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

La rinomina valida come il backend: titolo non vuoto dopo il `trim` e al massimo 100 caratteri (`validaTitolo`). Invio salva, Esc annulla. L'eliminazione chiede conferma con `window.confirm`; se la conversazione era aperta, l'area di destra torna vuota.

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
| `fine` | lo stato diventa `completato` (o `errore`); la lista si comprime nella riga "N passaggi · M strumenti · durata" ([[adr-006-lista-passaggi]]) |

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
