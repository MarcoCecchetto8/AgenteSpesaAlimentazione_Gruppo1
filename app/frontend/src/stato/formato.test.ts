import { describe, expect, it } from "vitest";
import { formattaDurata, rigaRiassunto } from "./formato";

describe("formattaDurata", () => {
  it("sotto il secondo usa due decimali", () => {
    expect(formattaDurata(50)).toBe("0,05 s");
  });
  it("sotto il minuto usa un decimale", () => {
    expect(formattaDurata(18200)).toBe("18,2 s");
  });
  it("da un minuto in su mostra minuti e secondi", () => {
    expect(formattaDurata(65000)).toBe("1 min 05 s");
  });
});

describe("rigaRiassunto", () => {
  it("conta passaggi, strumenti e usa il tempo reale", () => {
    // Passaggi uno dopo l'altro: 5 ragionamenti da 2000 ms, poi 4 strumenti da 2050 ms.
    const passaggi = [
      ...Array.from({ length: 5 }, (_, i) => ({ tipo: "ragionamento", inizio_ms: 1000 + i * 2000, durata_ms: 2000 })),
      ...Array.from({ length: 4 }, (_, i) => ({ tipo: "strumento", inizio_ms: 11000 + i * 2050, durata_ms: 2050 })),
    ];
    expect(rigaRiassunto(passaggi)).toBe("9 passaggi · 4 strumenti · 18,2 s");
  });
  it("usa le forme singolari", () => {
    expect(rigaRiassunto([{ tipo: "strumento", inizio_ms: 500, durata_ms: 1000 }])).toBe(
      "1 passaggio · 1 strumento · 1,0 s",
    );
  });
  it("passaggi sovrapposti non contano due volte lo stesso tempo", () => {
    const passaggi = [
      // Il ragionamento resta aperto per tutto il turno (10 s)...
      { tipo: "ragionamento", inizio_ms: 0, durata_ms: 10000 },
      // ...e due strumenti paralleli girano dentro di esso.
      { tipo: "strumento", inizio_ms: 2000, durata_ms: 5000 },
      { tipo: "strumento", inizio_ms: 3000, durata_ms: 5000 },
    ];
    // La somma darebbe 20 s; il tempo reale è 10 s.
    expect(rigaRiassunto(passaggi)).toBe("3 passaggi · 2 strumenti · 10,0 s");
  });
  it("ignora i passaggi ancora aperti", () => {
    expect(
      rigaRiassunto([
        { tipo: "ragionamento", inizio_ms: 0, durata_ms: 2000 },
        { tipo: "strumento", inizio_ms: 2000, durata_ms: null },
      ]),
    ).toBe("2 passaggi · 1 strumento · 2,0 s");
  });
});
