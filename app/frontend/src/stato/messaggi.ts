// Il cuore dello streaming lato browser: una funzione PURA che, dato un messaggio
// e un evento arrivato dal server, restituisce il messaggio aggiornato.
// Pura = niente fetch, niente React, niente modifiche all'oggetto ricevuto:
// per questo si testa con semplici esempi "evento -> risultato".
import type { EventoStream, Messaggio, Passaggio } from "../api/tipi";

// Un passaggio com'è mostrato: quello del backend + "è aperto nella lista?".
export type PassaggioVista = Passaggio & { espanso: boolean };

export type MessaggioVista = Omit<Messaggio, "passaggi"> & { passaggi: PassaggioVista[] };

// Messaggio caricato dal backend -> messaggio da mostrare (tutti i passaggi chiusi).
export function aVista(m: Messaggio): MessaggioVista {
  return { ...m, passaggi: m.passaggi.map((p) => ({ ...p, espanso: false })) };
}

// Sostituisce il solo passaggio con quell'id, lasciando gli altri com'erano.
function aggiornaPassaggio(
  m: MessaggioVista,
  id: string,
  cambia: (p: PassaggioVista) => PassaggioVista,
): MessaggioVista {
  return { ...m, passaggi: m.passaggi.map((p) => (p.id === id ? cambia(p) : p)) };
}

export function applicaEvento(m: MessaggioVista, e: EventoStream): MessaggioVista {
  switch (e.tipo) {
    case "avvio":
      // Fino ad ora il messaggio aveva un id provvisorio: ora il server ci dà quello vero.
      return { ...m, id: e.dati.messaggio_assistente_id };

    case "passaggio_inizio": {
      const d = e.dati;
      const nuovo: PassaggioVista = {
        id: d.passaggio_id,
        posizione: m.passaggi.length,
        tipo: d.tipo,
        stato: "in_corso",
        inizio_ms: d.inizio_ms,
        durata_ms: null,
        testo: d.tipo === "ragionamento" ? "" : null,
        strumento_nome: d.strumento_nome ?? null,
        strumento_invocazione_id: d.strumento_invocazione_id ?? null,
        argomenti_json: d.argomenti === undefined ? null : JSON.stringify(d.argomenti),
        esito_json: null,
        // Il ragionamento in corso si vede subito, in streaming (ADR-006).
        espanso: d.tipo === "ragionamento",
      };
      return { ...m, passaggi: [...m.passaggi, nuovo] };
    }

    case "passaggio_delta":
      return aggiornaPassaggio(m, e.dati.passaggio_id, (p) => ({
        ...p,
        testo: (p.testo ?? "") + e.dati.testo,
      }));

    case "passaggio_fine":
      return aggiornaPassaggio(m, e.dati.passaggio_id, (p) => ({
        ...p,
        stato: e.dati.stato,
        durata_ms: e.dati.durata_ms,
        esito_json: e.dati.esito === undefined ? p.esito_json : JSON.stringify(e.dati.esito),
        espanso: false, // a passaggio finito la riga si richiude da sola
      }));

    case "testo_delta":
      return { ...m, contenuto: m.contenuto + e.dati.testo };

    case "fonti": {
      const nuove = e.dati.fonti.map((f, i) => ({
        id: `fonte-${m.fonti.length + i}`, // provvisorio: il vero id esiste solo nel DB
        posizione: m.fonti.length + i,
        documento: f.documento,
        direttiva: f.direttiva ?? null,
        sezione: f.sezione ?? null,
        pagina: f.pagina ?? null,
        url: f.url ?? null,
        chunk_id: f.chunk_id ?? null,
      }));
      return { ...m, fonti: [...m.fonti, ...nuove] };
    }

    case "metriche":
      return {
        ...m,
        modello_id: e.dati.modello_id,
        livello_ragionamento: e.dati.livello_ragionamento ?? null,
        ttft_ms: e.dati.ttft_ms ?? null,
        token_al_secondo: e.dati.token_al_secondo ?? null,
        token_generati: e.dati.token_generati ?? null,
        durata_ms: e.dati.durata_ms ?? null,
      };

    case "errore":
      return {
        ...m,
        errore_codice: e.dati.codice,
        errore_messaggio: e.dati.messaggio,
        // Come fa il backend: i passaggi rimasti aperti falliscono con il turno.
        passaggi: m.passaggi.map((p) =>
          p.stato === "in_corso" ? { ...p, stato: "errore", espanso: false } : p,
        ),
      };

    case "fine":
      return { ...m, stato: e.dati.stato };

    default:
      // Tipo sconosciuto (design §7.1: "il frontend ignora i tipi sconosciuti").
      return m;
  }
}
