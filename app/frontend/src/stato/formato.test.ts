import { describe, expect, it } from "vitest";
import {
  descriviFonte,
  etichettaLivello,
  formattaDurata,
  gruppoGiorno,
  LIVELLI_PENSIERO,
  livelloDaNormalizzare,
  livelloValido,
  nomeBreve,
  normalizzaRicerca,
  oraBreve,
  raggruppaPerGiorno,
  rigaRiassunto,
  trovaInTitolo,
} from "./formato";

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

describe("helper per gruppi, ora, livello e fonti", () => {
  // Date costruite in ora locale: il test non dipende dal fuso della macchina.
  const adesso = new Date(2026, 10, 25, 12, 0);
  const iso = (g: number, h = 9) => new Date(2026, 10, g, h, 0).toISOString();

  it("gruppoGiorno: oggi, ieri, data, futuro", () => {
    expect(gruppoGiorno(iso(25), adesso)).toBe("Oggi");
    expect(gruppoGiorno(iso(24, 23), adesso)).toBe("Ieri");
    expect(gruppoGiorno(iso(23), adesso)).toBe("23 novembre");
    expect(gruppoGiorno(iso(26), adesso)).toBe("Oggi");
  });
  it("raggruppaPerGiorno mantiene l'ordine e unisce i consecutivi", () => {
    const g = raggruppaPerGiorno(
      [{ aggiornata_il: iso(25, 11) }, { aggiornata_il: iso(25, 8) }, { aggiornata_il: iso(23) }],
      adesso,
    );
    expect(g.map((x) => [x.etichetta, x.voci.length])).toEqual([
      ["Oggi", 2],
      ["23 novembre", 1],
    ]);
  });
  it("etichettaLivello: i quattro livelli in italiano, il resto invariato (ADR-010)", () => {
    expect(etichettaLivello("off")).toBe("off");
    expect(etichettaLivello("low")).toBe("bassa");
    expect(etichettaLivello("medium")).toBe("media");
    expect(etichettaLivello("high")).toBe("alta");
    expect(etichettaLivello("on")).toBe("on");
  });
  it("descriviFonte salta le parti assenti", () => {
    expect(descriviFonte({ documento: "Linee guida CREA 2018", direttiva: null, sezione: null, pagina: null })).toBe(
      "Linee guida CREA 2018",
    );
    expect(descriviFonte({ documento: "Linee guida CREA 2018", direttiva: "6", sezione: "Dolci", pagina: 87 })).toBe(
      "Linee guida CREA 2018 · direttiva 6 · sezione Dolci · pagina 87",
    );
  });
  it("oraBreve", () => expect(oraBreve(iso(25, 16))).toBe("16:00"));
});

describe("nomeBreve", () => {
  it("toglie dalla fine le parole che indicano la taglia", () => {
    expect(nomeBreve("Gemma 4 E2B")).toBe("Gemma 4");
    expect(nomeBreve("Qwen3.5 9B")).toBe("Qwen3.5");
    expect(nomeBreve("Lfm2 24B A2B")).toBe("Lfm2");
  });
  it("si ferma alla prima parola finale che non è una taglia", () => {
    expect(nomeBreve("Qwen3.8 27B UD")).toBe("Qwen3.8 27B UD");
  });
  it("se resterebbe vuoto, restituisce la prima parola", () => {
    expect(nomeBreve("9B")).toBe("9B");
  });
});

describe("livelli di pensiero (ADR-010)", () => {
  it("sono quattro, con valore del contratto ed etichetta italiana", () => {
    expect(LIVELLI_PENSIERO).toEqual([
      { valore: "off", etichetta: "off" },
      { valore: "low", etichetta: "bassa" },
      { valore: "medium", etichetta: "media" },
      { valore: "high", etichetta: "alta" },
    ]);
  });
  it("livelloValido: un valore non previsto o assente diventa medium", () => {
    expect(livelloValido("on")).toBe("medium");
    expect(livelloValido(null)).toBe("medium");
    expect(livelloValido("off")).toBe("off");
    expect(livelloValido("high")).toBe("high");
  });
});

describe("livelloDaNormalizzare (ADR-010)", () => {
  const ragiona = { id: "gemma4", ragionamento: { livelli: ["off", "on"], predefinito: "on" } };
  const nonRagiona = { id: "qwen", ragionamento: null };
  const modelli = [ragiona, nonRagiona];
  const conv = (modello_id: string | null, livello_ragionamento: string | null) => ({ modello_id, livello_ragionamento });

  it("modello che ragiona con livello vecchio o assente: va portato a medium", () => {
    expect(livelloDaNormalizzare(conv("gemma4", "on"), modelli)).toBe(true);
    expect(livelloDaNormalizzare(conv("gemma4", null), modelli)).toBe(true);
  });
  it("modello che ragiona con un livello dei quattro: niente da fare", () => {
    expect(livelloDaNormalizzare(conv("gemma4", "medium"), modelli)).toBe(false);
    expect(livelloDaNormalizzare(conv("gemma4", "off"), modelli)).toBe(false);
  });
  it("modello che non ragiona, modello assente, elenco o conversazione mancanti: niente da fare", () => {
    expect(livelloDaNormalizzare(conv("qwen", null), modelli)).toBe(false);
    expect(livelloDaNormalizzare(conv("vecchio", "on"), modelli)).toBe(false);
    expect(livelloDaNormalizzare(conv(null, null), modelli)).toBe(false);
    expect(livelloDaNormalizzare(conv("gemma4", "on"), null)).toBe(false);
    expect(livelloDaNormalizzare(null, modelli)).toBe(false);
  });
});

describe("ricerca tra le conversazioni (UI-02)", () => {
  it("normalizzaRicerca toglie accenti, maiuscole e spazi ai lati", () => {
    expect(normalizzaRicerca("  Perché ")).toBe("perche");
    expect(normalizzaRicerca("CAFFÈ e Più")).toBe("caffe e piu");
    expect(normalizzaRicerca("   ")).toBe("");
  });
  it("trovaInTitolo ignora accenti e maiuscole", () => {
    expect(trovaInTitolo("Perché i dolci?", "perche")).toEqual({ inizio: 0, fine: 6 });
    expect(trovaInTitolo("perche i dolci?", "PERCHÉ")).toEqual({ inizio: 0, fine: 6 });
  });
  it("trovaInTitolo ignora gli spazi ai lati della ricerca, non quelli in mezzo", () => {
    expect(trovaInTitolo("Frutta a guscio", "  a gus ")).toEqual({ inizio: 7, fine: 12 });
    expect(trovaInTitolo("Frutta a guscio", "aguscio")).toBeNull();
  });
  it("trovaInTitolo: posizione giusta nel titolo originale anche dopo lettere accentate", () => {
    // C-a-f-f-è-spazio-e-spazio-p-i-ù: «piu» parte dall'indice 8 e finisce all'11 (escluso).
    expect(trovaInTitolo("Caffè e più", "piu")).toEqual({ inizio: 8, fine: 11 });
    expect(trovaInTitolo("Caffè e più", "Caffe")).toEqual({ inizio: 0, fine: 5 });
    // Titolo con accento separato (NFD: \u0301 è l'accento, all'indice 6): «no» resta agli indici 8-10.
    expect(trovaInTitolo("Perche\u0301 no", "no")).toEqual({ inizio: 8, fine: 10 });
  });
  it("trovaInTitolo: nessuna corrispondenza o ricerca vuota -> null", () => {
    expect(trovaInTitolo("Spesa della settimana", "yogurt")).toBeNull();
    expect(trovaInTitolo("Spesa della settimana", "   ")).toBeNull();
  });
});
