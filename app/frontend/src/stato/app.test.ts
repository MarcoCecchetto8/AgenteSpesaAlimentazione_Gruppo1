import { describe, expect, it } from "vitest";
import { riduci, statoIniziale } from "./app";

describe("riduci", () => {
  it("aperta con lo stesso id restituisce lo stesso stato (la chat non si svuota)", () => {
    const aperto = riduci(statoIniziale, { tipo: "aperta", id: "c1" });
    expect(aperto.apertaId).toBe("c1");
    expect(riduci(aperto, { tipo: "aperta", id: "c1" })).toBe(aperto);
  });

  it("aperta con un altro id azzera i messaggi", () => {
    const aperto = riduci(statoIniziale, { tipo: "aperta", id: "c1" });
    const altro = riduci(aperto, { tipo: "aperta", id: "c2" });
    expect(altro.apertaId).toBe("c2");
    expect(altro.messaggi).toEqual([]);
  });

  it("modelli_non_ottenuti: elenco null e agente non raggiungibile; modelli li ripristina", () => {
    const giu = riduci(statoIniziale, { tipo: "modelli_non_ottenuti" });
    expect(giu.modelli).toBeNull();
    expect(giu.agenteRaggiungibile).toBe(false);
    const su = riduci(giu, { tipo: "modelli", modelli: [] });
    expect(su.modelli).toEqual([]);
    expect(su.agenteRaggiungibile).toBe(true);
  });

  it("conversazione_modificata aggiorna la conversazione aperta, ma ignora una risposta in ritardo", () => {
    const c = {
      id: "c1", titolo: "t", titolo_manuale: false, modello_id: "m2", livello_ragionamento: "alto",
      creata_il: "x", aggiornata_il: "x",
    };
    const aperto = riduci(statoIniziale, { tipo: "aperta", id: "c1" });
    expect(riduci(aperto, { tipo: "conversazione_modificata", conversazione: c }).conversazioneAperta).toEqual(c);
    const altro = riduci(aperto, { tipo: "aperta", id: "c2" });
    expect(riduci(altro, { tipo: "conversazione_modificata", conversazione: c }).conversazioneAperta).toBeNull();
  });
});
