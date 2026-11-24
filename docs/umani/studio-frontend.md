---
tags: [studio, frontend, react, sse, umani]
stato: bozza
aggiornato: 2026-11-24
---

# Studio: il frontend React (tappa 8)

Cosa fa questa tappa: la parte che vedi nel browser, con la barra laterale delle conversazioni, e il codice che parla con il backend. Il design completo è in [[2026-11-24-applicazione-design]] (§10); per lo streaming lato Rust vedi [[studio-streaming]]; i termini nuovi sono nel [[glossario]].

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
