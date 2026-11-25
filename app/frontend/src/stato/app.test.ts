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
});
