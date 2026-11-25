import { describe, expect, it } from "vitest";
import type { EventoStream } from "../api/tipi";
import { applicaEvento, type MessaggioVista } from "./messaggi";

function vuoto(): MessaggioVista {
  return {
    id: "m1", conversazione_id: "c1", posizione: 1, ruolo: "assistente", contenuto: "",
    stato: "in_corso", errore_codice: null, errore_messaggio: null, modello_id: null,
    livello_ragionamento: null, ttft_ms: null, durata_ms: null, token_al_secondo: null,
    token_generati: null, creato_il: "2026-11-24T10:00:00Z", passaggi: [], fonti: [],
  };
}

function applica(m: MessaggioVista, ...eventi: EventoStream[]) {
  return eventi.reduce(applicaEvento, m);
}

const inizio = (id: string, tipo: "ragionamento" | "strumento", extra = {}): EventoStream => ({
  tipo: "passaggio_inizio",
  dati: { passaggio_id: id, tipo, inizio_ms: 0, ...extra },
});
const fine = (id: string, durata_ms: number): EventoStream => ({
  tipo: "passaggio_fine",
  dati: { passaggio_id: id, stato: "ok", durata_ms },
});

describe("applicaEvento", () => {
  it("apre un passaggio di ragionamento espanso e in corso", () => {
    const m = applica(vuoto(), inizio("p1", "ragionamento"));
    expect(m.passaggi).toHaveLength(1);
    expect(m.passaggi[0]).toMatchObject({ id: "p1", stato: "in_corso", espanso: true });
  });

  it("conserva l'id di invocazione dello strumento", () => {
    const m = applica(vuoto(), inizio("p1", "strumento", { strumento_invocazione_id: "inv-1" }));
    expect(m.passaggi[0].strumento_invocazione_id).toBe("inv-1");
  });

  it("accoda il delta al passaggio con quell'id", () => {
    const m = applica(
      vuoto(),
      inizio("p1", "ragionamento"),
      { tipo: "passaggio_delta", dati: { passaggio_id: "p1", testo: "Ciao " } },
      { tipo: "passaggio_delta", dati: { passaggio_id: "p1", testo: "mondo" } },
    );
    expect(m.passaggi[0].testo).toBe("Ciao mondo");
  });

  it("chiude il passaggio, lo comprime e registra la durata", () => {
    const m = applica(vuoto(), inizio("p1", "ragionamento"), fine("p1", 1200));
    expect(m.passaggi[0]).toMatchObject({ stato: "ok", espanso: false, durata_ms: 1200 });
  });

  it("due strumenti aperti insieme si chiudono indipendentemente", () => {
    const m = applica(
      vuoto(),
      inizio("a", "strumento", { strumento_nome: "verifica_allergeni" }),
      inizio("b", "strumento", { strumento_nome: "verifica_allergeni" }),
      fine("b", 300),
    );
    expect(m.passaggi[0].stato).toBe("in_corso");
    expect(m.passaggi[1]).toMatchObject({ stato: "ok", durata_ms: 300 });
  });

  it("accoda testo_delta al contenuto", () => {
    const m = applica(
      vuoto(),
      { tipo: "testo_delta", dati: { testo: "Ciao" } },
      { tipo: "testo_delta", dati: { testo: "!" } },
    );
    expect(m.contenuto).toBe("Ciao!");
  });

  it("errore imposta codice e messaggio", () => {
    const m = applica(vuoto(), { tipo: "errore", dati: { codice: "timeout_agente", messaggio: "Troppo tardi" } });
    expect(m.errore_codice).toBe("timeout_agente");
    expect(m.errore_messaggio).toBe("Troppo tardi");
  });

  it("fine con stato errore mette il messaggio in errore", () => {
    expect(applica(vuoto(), { tipo: "fine", dati: { stato: "errore" } }).stato).toBe("errore");
    expect(applica(vuoto(), { tipo: "fine", dati: { stato: "completato" } }).stato).toBe("completato");
  });

  it("avvio imposta l'id vero del messaggio assistente", () => {
    const m = applica(vuoto(), {
      tipo: "avvio",
      dati: { messaggio_utente_id: "u9", messaggio_assistente_id: "a9", titolo: "T" },
    });
    expect(m.id).toBe("a9");
  });

  it("fonti si accodano e metriche riempiono i campi", () => {
    const m = applica(
      vuoto(),
      { tipo: "fonti", dati: { fonti: [{ documento: "CREA 2018", pagina: 12 }] } },
      { tipo: "metriche", dati: { modello_id: "qwen", ttft_ms: 400, token_al_secondo: 31.5, durata_ms: 9000 } },
    );
    expect(m.fonti[0]).toMatchObject({ documento: "CREA 2018", pagina: 12, url: null });
    expect(m).toMatchObject({ modello_id: "qwen", ttft_ms: 400, token_al_secondo: 31.5, durata_ms: 9000 });
  });

  it("un evento sconosciuto restituisce lo stesso oggetto", () => {
    const m = vuoto();
    expect(applicaEvento(m, { tipo: "boh", dati: {} } as unknown as EventoStream)).toBe(m);
  });
});
