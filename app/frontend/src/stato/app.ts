// Stato globale dell'applicazione e suo reducer (puro).
// Un reducer è una funzione (stato, azione) -> nuovo stato. Ogni cambiamento
// passa da un'azione con nome: così non si calcola mai un aggiornamento a partire
// da uno stato "vecchio" catturato prima di un await (dopo un await si manda
// al reducer il RISULTATO ricevuto, e lui lo applica allo stato di quel momento).
import type {
  Conversazione,
  ConversazioneCompleta,
  ConversazioneSintesi,
  EventoStream,
  ModelloAgente,
} from "../api/tipi";
import { aVista, applicaEvento, type MessaggioVista } from "./messaggi";

export interface StatoApp {
  conversazioni: ConversazioneSintesi[];
  apertaId: string | null;
  messaggi: MessaggioVista[]; // i messaggi della conversazione aperta
  generazioneAttiva: string | null; // id della conversazione che sta generando (in tutta l'app)
  inStreaming: boolean; // true solo mentre QUESTO browser legge lo stream
  interrotta: boolean; // lo stream si è chiuso a metà: "Connessione interrotta"
  conversazioneAperta: Conversazione | null; // modello e livello della conversazione aperta
  modelli: ModelloAgente[] | null; // null = elenco non ottenuto (agente giù o ancora in arrivo)
  agenteRaggiungibile: boolean;
  errore: string | null;
}

export const statoIniziale: StatoApp = {
  conversazioni: [],
  apertaId: null,
  messaggi: [],
  generazioneAttiva: null,
  inStreaming: false,
  interrotta: false,
  conversazioneAperta: null,
  modelli: null,
  agenteRaggiungibile: true,
  errore: null,
};

export type Azione =
  | { tipo: "elenco_caricato"; conversazioni: ConversazioneSintesi[] }
  | { tipo: "salute"; generazioneAttiva: string | null; agenteRaggiungibile: boolean }
  | { tipo: "modelli"; modelli: ModelloAgente[] }
  | { tipo: "modelli_non_ottenuti" } // GET /api/modelli fallita (502, rete): agente giù
  | { tipo: "conversazione_modificata"; conversazione: Conversazione } // risposta di un PATCH
  | { tipo: "creata"; conversazione: Conversazione }
  | { tipo: "aperta"; id: string }
  | { tipo: "caricata"; conversazione: ConversazioneCompleta }
  | { tipo: "rinominata"; id: string; titolo: string }
  | { tipo: "eliminata"; id: string }
  | { tipo: "errore"; messaggio: string | null }
  | { tipo: "invio_iniziato"; conversazioneId: string; testo: string }
  | { tipo: "evento"; conversazioneId: string; evento: EventoStream }
  | { tipo: "invio_terminato" } // stream chiuso con `fine`
  | { tipo: "connessione_interrotta" } // stream chiuso senza `fine` o errore di rete
  | { tipo: "stream_abbandonato" } // l'utente ha cambiato conversazione
  | { tipo: "invio_fallito" }; // rifiutato prima dello stream (409, 422, ...)

// Id provvisori dei due messaggi mostrati subito, prima che il server li confermi con `avvio`.
export const ID_UTENTE_PROVVISORIO = "provvisorio-utente";
export const ID_ASSISTENTE_PROVVISORIO = "provvisorio-assistente";

function nuovoMessaggio(
  id: string,
  conversazioneId: string,
  ruolo: "utente" | "assistente",
  posizione: number,
  contenuto: string,
  stato: "in_corso" | "completato",
): MessaggioVista {
  return {
    id, conversazione_id: conversazioneId, posizione, ruolo, contenuto, stato,
    errore_codice: null, errore_messaggio: null, modello_id: null, livello_ragionamento: null,
    ttft_ms: null, durata_ms: null, token_al_secondo: null, token_generati: null,
    creato_il: new Date().toISOString(), passaggi: [], fonti: [],
  };
}

// Applica un evento dello stream: l'`avvio` fissa gli id veri e il titolo, tutti
// gli altri riguardano l'ultimo messaggio (quello dell'assistente).
function conEvento(stato: StatoApp, evento: EventoStream): StatoApp {
  const ultimo = stato.messaggi.length - 1;
  if (ultimo < 0 || stato.messaggi[ultimo].ruolo !== "assistente") return stato;

  let messaggi = stato.messaggi.map((m, i) => (i === ultimo ? applicaEvento(m, evento) : m));
  let conversazioni = stato.conversazioni;
  if (evento.tipo === "avvio") {
    messaggi = messaggi.map((m) =>
      m.id === ID_UTENTE_PROVVISORIO ? { ...m, id: evento.dati.messaggio_utente_id } : m,
    );
    // Il titolo (derivato dal primo messaggio) aggiorna subito la barra laterale.
    conversazioni = conversazioni.map((c) =>
      c.id === stato.apertaId ? { ...c, titolo: evento.dati.titolo } : c,
    );
  }
  return { ...stato, messaggi, conversazioni };
}

export function riduci(stato: StatoApp, azione: Azione): StatoApp {
  switch (azione.tipo) {
    case "elenco_caricato":
      return { ...stato, conversazioni: azione.conversazioni };

    case "salute":
      return {
        ...stato,
        generazioneAttiva: azione.generazioneAttiva,
        agenteRaggiungibile: azione.agenteRaggiungibile,
      };

    case "modelli":
      // Se l'elenco è arrivato, l'agente risponde.
      return { ...stato, modelli: azione.modelli, agenteRaggiungibile: true };

    case "modelli_non_ottenuti":
      // Senza elenco non sappiamo quali modelli esistano (design §9): lo stato lo ricorda con null.
      return { ...stato, modelli: null, agenteRaggiungibile: false };

    case "conversazione_modificata": {
      const c = azione.conversazione;
      return {
        ...stato,
        // Il PATCH può rispondere dopo un cambio di conversazione: si aggiorna solo se è ancora quella aperta.
        conversazioneAperta: c.id === stato.apertaId ? c : stato.conversazioneAperta,
        conversazioni: stato.conversazioni.map((v) => (v.id === c.id ? { ...v, modello_id: c.modello_id } : v)),
      };
    }

    case "creata": {
      const c = azione.conversazione;
      // In cima: è la più recente. Sintesi = solo i campi dell'elenco.
      const sintesi = { id: c.id, titolo: c.titolo, aggiornata_il: c.aggiornata_il, modello_id: c.modello_id };
      return { ...stato, conversazioni: [sintesi, ...stato.conversazioni], apertaId: c.id, conversazioneAperta: c, messaggi: [], interrotta: false };
    }

    case "aperta":
      // Click sulla conversazione già aperta: non cambia nulla (l'effetto di App
      // non ripartirebbe, e la chat resterebbe vuota o perderebbe lo stream).
      if (azione.id === stato.apertaId) return stato;
      return { ...stato, apertaId: azione.id, conversazioneAperta: null, messaggi: [], interrotta: false, inStreaming: false };

    case "caricata": {
      const c = azione.conversazione;
      // Risposta arrivata in ritardo (l'utente ha cambiato conversazione) o
      // mentre stiamo mostrando uno stream: i dati "vivi" hanno la precedenza.
      if (c.id !== stato.apertaId) return stato;
      // Modello e livello si aggiornano sempre (non sono toccati dallo stream)...
      const conMetadati = { ...stato, conversazioneAperta: c };
      // ...i messaggi no: durante uno stream i dati "vivi" hanno la precedenza.
      if (stato.inStreaming) return conMetadati;
      const messaggi = c.messaggi.map(aVista);
      const ultimo = messaggi[messaggi.length - 1];
      const ancoraInCorso = ultimo !== undefined && ultimo.stato === "in_corso";
      return { ...conMetadati, messaggi, interrotta: stato.interrotta && ancoraInCorso };
    }

    case "rinominata":
      return {
        ...stato,
        conversazioni: stato.conversazioni.map((c) => (c.id === azione.id ? { ...c, titolo: azione.titolo } : c)),
      };

    case "eliminata":
      return {
        ...stato,
        conversazioni: stato.conversazioni.filter((c) => c.id !== azione.id),
        // Se era quella aperta, l'area di destra torna vuota.
        ...(stato.apertaId === azione.id ? { apertaId: null, conversazioneAperta: null, messaggi: [] } : {}),
      };

    case "errore":
      return { ...stato, errore: azione.messaggio };

    case "invio_iniziato": {
      const n = stato.messaggi.length;
      return {
        ...stato,
        // Il messaggio dell'utente compare subito, senza aspettare il server.
        messaggi: [
          ...stato.messaggi,
          nuovoMessaggio(ID_UTENTE_PROVVISORIO, azione.conversazioneId, "utente", n, azione.testo, "completato"),
          nuovoMessaggio(ID_ASSISTENTE_PROVVISORIO, azione.conversazioneId, "assistente", n + 1, "", "in_corso"),
        ],
        generazioneAttiva: azione.conversazioneId,
        inStreaming: true,
        interrotta: false,
      };
    }

    case "evento":
      // Eventi di una conversazione che non è più aperta: li ignoriamo.
      if (azione.conversazioneId !== stato.apertaId) return stato;
      return conEvento(stato, azione.evento);

    case "invio_terminato":
      return { ...stato, inStreaming: false, generazioneAttiva: null };

    case "connessione_interrotta":
      // Il backend sta comunque finendo e salvando: la generazione resta attiva
      // e App passa a ricaricare ogni 2 secondi.
      return { ...stato, inStreaming: false, interrotta: true };

    case "stream_abbandonato":
      return { ...stato, inStreaming: false };

    case "invio_fallito":
      // Tolgo i due messaggi provvisori; l'elenco vero si ricarica dal server.
      return {
        ...stato,
        messaggi: stato.messaggi.filter(
          (m) => m.id !== ID_UTENTE_PROVVISORIO && m.id !== ID_ASSISTENTE_PROVVISORIO,
        ),
        inStreaming: false,
        generazioneAttiva: null,
      };
  }
}
