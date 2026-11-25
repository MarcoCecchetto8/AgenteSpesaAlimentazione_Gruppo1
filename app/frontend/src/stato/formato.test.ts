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
  it("conta passaggi, strumenti e somma le durate", () => {
    const passaggi = [
      ...Array.from({ length: 5 }, () => ({ tipo: "ragionamento" as const, durata_ms: 2000 })),
      ...Array.from({ length: 4 }, () => ({ tipo: "strumento" as const, durata_ms: 2050 })),
    ];
    expect(rigaRiassunto(passaggi)).toBe("9 passaggi · 4 strumenti · 18,2 s");
  });
  it("usa le forme singolari", () => {
    expect(rigaRiassunto([{ tipo: "strumento", durata_ms: 1000 }])).toBe(
      "1 passaggio · 1 strumento · 1,0 s",
    );
  });
});
