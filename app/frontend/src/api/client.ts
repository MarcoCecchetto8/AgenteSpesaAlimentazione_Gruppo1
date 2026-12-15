// Unico punto del frontend che parla con il backend (/api/*).
// I componenti chiamano queste funzioni e non usano mai `fetch` direttamente.
import { LettoreSse } from "./sse";
import type {
  Conversazione,
  ConversazioneCompleta,
  ConversazioneSintesi,
  EventoStream,
  ModelloAgente,
  Salute,
} from "./tipi";

// Errore con i campi del JSON `{"errore": {"codice", "messaggio"}}` del backend.
export class ErroreApi extends Error {
  stato: number;
  codice: string;

  constructor(stato: number, codice: string, messaggio: string) {
    super(messaggio);
    this.stato = stato;
    this.codice = codice;
  }
}

// Se la risposta non è 2xx, legge il corpo d'errore e lancia ErroreApi.
async function controlla(risposta: Response): Promise<void> {
  if (risposta.ok) return;
  let codice = "errore_sconosciuto";
  let messaggio = `Errore ${risposta.status}`;
  try {
    const corpo = await risposta.json();
    codice = corpo.errore.codice;
    messaggio = corpo.errore.messaggio;
  } catch {
    // Corpo assente o non JSON (per esempio il proxy è giù): restano i valori di prima.
  }
  throw new ErroreApi(risposta.status, codice, messaggio);
}

// Chiamata JSON generica: manda `corpo` (se c'è) e restituisce il JSON letto.
async function chiama<T>(metodo: string, percorso: string, corpo?: unknown): Promise<T> {
  const risposta = await fetch(percorso, {
    method: metodo,
    headers: corpo === undefined ? {} : { "Content-Type": "application/json" },
    body: corpo === undefined ? undefined : JSON.stringify(corpo),
  });
  await controlla(risposta);
  if (risposta.status === 204) return undefined as T; // niente corpo (DELETE)
  return (await risposta.json()) as T;
}

export const salute = () => chiama<Salute>("GET", "/api/salute");

export const elencoConversazioni = () =>
  chiama<ConversazioneSintesi[]>("GET", "/api/conversazioni");

export const creaConversazione = (
  corpo: { modello_id?: string; livello_ragionamento?: string } = {},
) => chiama<Conversazione>("POST", "/api/conversazioni", corpo);

export const leggiConversazione = (id: string) =>
  chiama<ConversazioneCompleta>("GET", `/api/conversazioni/${id}`);

export const modificaConversazione = (
  id: string,
  corpo: { titolo?: string; modello_id?: string | null; livello_ragionamento?: string | null },
) => chiama<Conversazione>("PATCH", `/api/conversazioni/${id}`, corpo);

export const eliminaConversazione = (id: string) =>
  chiama<void>("DELETE", `/api/conversazioni/${id}`);

export const elencoModelli = () => chiama<ModelloAgente[]>("GET", "/api/modelli");

// Pulsante «Ferma»: chiede al backend di fermare la risposta in corso (204, nessun corpo).
// La fine vera arriva poi nello stream, con l'evento `errore` (codice `interrotto`) e `fine`.
export const interrompiGenerazione = (id: string) =>
  chiama<void>("POST", `/api/conversazioni/${id}/interrompi`);

const TIPI_NOTI = new Set([
  "avvio",
  "passaggio_inizio",
  "passaggio_delta",
  "passaggio_fine",
  "testo_delta",
  "fonti",
  "metriche",
  "errore",
  "fine",
]);

// Invia un messaggio e legge lo stream SSE della risposta.
// Non usiamo EventSource: supporta solo GET e non può mandare un corpo JSON.
// Per ogni evento letto chiama `suEvento`; la promessa si risolve quando lo
// stream finisce e fallisce se il segnale `segnale` interrompe la richiesta.
export async function inviaMessaggio(
  id: string,
  testo: string,
  suEvento: (e: EventoStream) => void,
  segnale: AbortSignal,
): Promise<void> {
  const risposta = await fetch(`/api/conversazioni/${id}/messaggi`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ testo }),
    signal: segnale,
  });
  await controlla(risposta);
  if (risposta.body === null) return;

  const lettore = risposta.body.getReader();
  const decodificatore = new TextDecoder(); // un carattere può essere spezzato tra due pezzi: lo gestisce lui
  const sse = new LettoreSse();

  try {
    while (true) {
      const { done, value } = await lettore.read();
      if (done) break;
      for (const grezzo of sse.aggiungi(decodificatore.decode(value, { stream: true }))) {
        // Eventi con un nome sconosciuto vengono saltati (design §7.1: "il
        // frontend ignora i tipi sconosciuti"): il backend può aggiungerne di
        // nuovi senza rompere un frontend più vecchio.
        if (!TIPI_NOTI.has(grezzo.evento)) continue;
        let dati: unknown;
        try {
          dati = JSON.parse(grezzo.dati);
        } catch {
          // Un evento con JSON rotto non deve far cadere tutta la risposta:
          // lo saltiamo, e il ricaricamento finale dal server rimette a posto i dati.
          continue;
        }
        suEvento({ tipo: grezzo.evento, dati } as EventoStream);
      }
    }
  } finally {
    // Qualunque sia l'esito (fine, errore, abort) la connessione va rilasciata.
    lettore.cancel().catch(() => {});
  }
}
