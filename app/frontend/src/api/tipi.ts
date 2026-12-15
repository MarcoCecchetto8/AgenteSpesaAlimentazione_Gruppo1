// Tipi TypeScript speculari ai JSON del backend (design §6 e §7).
// I nomi dei campi sono IDENTICI a quelli di app/backend/src/modelli_dati.rs
// e eventi.rs: se cambiano là, vanno cambiati qui.

export interface ConversazioneSintesi {
  id: string;
  titolo: string;
  aggiornata_il: string;
  modello_id: string | null;
}

export interface Conversazione {
  id: string;
  titolo: string;
  titolo_manuale: boolean;
  modello_id: string | null;
  livello_ragionamento: string | null;
  creata_il: string;
  aggiornata_il: string;
}

export type TipoPassaggio =
  | "caricamento_modello"
  | "lettura_prompt"
  | "ragionamento"
  | "strumento"
  | "scrittura";

export interface Passaggio {
  id: string;
  posizione: number;
  tipo: TipoPassaggio;
  stato: "in_corso" | "ok" | "errore";
  inizio_ms: number;
  durata_ms: number | null;
  testo: string | null;
  strumento_nome: string | null;
  strumento_invocazione_id: string | null;
  argomenti_json: string | null;
  esito_json: string | null;
}

export interface Fonte {
  id: string;
  posizione: number;
  documento: string;
  direttiva: string | null;
  sezione: string | null;
  pagina: number | null;
  url: string | null;
  chunk_id: string | null;
}

export interface Messaggio {
  id: string;
  conversazione_id: string;
  posizione: number;
  ruolo: "utente" | "assistente";
  contenuto: string;
  stato: "in_corso" | "completato" | "errore";
  errore_codice: string | null;
  errore_messaggio: string | null;
  modello_id: string | null;
  livello_ragionamento: string | null;
  ttft_ms: number | null;
  durata_ms: number | null;
  token_al_secondo: number | null;
  token_generati: number | null;
  creato_il: string;
  passaggi: Passaggio[];
  fonti: Fonte[];
}

// Il backend "appiattisce" la conversazione: i suoi campi stanno allo stesso
// livello di `messaggi`. `extends` esprime proprio questo.
export interface ConversazioneCompleta extends Conversazione {
  messaggi: Messaggio[];
}

export interface RagionamentoModello {
  livelli: string[];
  predefinito: string;
}

export interface ModelloAgente {
  id: string;
  nome: string;
  caricato: boolean;
  supporta_strumenti: boolean;
  ragionamento: RagionamentoModello | null;
}

// Modello di embedding del RAG in LM Studio (adr-032): "sconosciuto" = LM Studio non risponde.
export type StatoEmbedding = "ok" | "non_caricato" | "mancante" | "sconosciuto";

export interface Salute {
  backend: string;
  agente: "ok" | "irraggiungibile";
  generazione_attiva: string | null;
  embedding: StatoEmbedding;
  modello_embedding: string;
}

// Una fonte come arriva nell'evento `fonti` (senza id e posizione).
export interface FonteEvento {
  documento: string;
  direttiva?: string;
  sezione?: string;
  pagina?: number;
  url?: string;
  chunk_id?: string;
}

// Gli eventi dello stream (design §7.1). Unione discriminata: il campo `tipo`
// dice quale forma hanno i `dati`, e TypeScript lo sfrutta negli `switch`.
export type EventoStream =
  | {
      tipo: "avvio";
      dati: { messaggio_utente_id: string; messaggio_assistente_id: string; titolo: string };
    }
  | {
      tipo: "passaggio_inizio";
      dati: {
        passaggio_id: string;
        tipo: TipoPassaggio;
        inizio_ms: number;
        strumento_nome?: string;
        strumento_invocazione_id?: string;
        argomenti?: unknown;
      };
    }
  | { tipo: "passaggio_delta"; dati: { passaggio_id: string; testo: string } }
  | {
      tipo: "passaggio_fine";
      dati: { passaggio_id: string; stato: "ok" | "errore"; durata_ms: number; esito?: unknown };
    }
  | { tipo: "testo_delta"; dati: { testo: string } }
  | { tipo: "fonti"; dati: { fonti: FonteEvento[] } }
  | {
      tipo: "metriche";
      dati: {
        modello_id: string;
        livello_ragionamento?: string;
        ttft_ms?: number;
        token_al_secondo?: number;
        token_generati?: number;
        durata_ms?: number;
      };
    }
  | { tipo: "errore"; dati: { codice: string; messaggio: string } }
  | { tipo: "fine"; dati: { stato: "completato" | "errore" } };
