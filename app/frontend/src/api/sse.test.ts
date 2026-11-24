import { describe, expect, it } from "vitest";
import { LettoreSse } from "./sse";

describe("LettoreSse", () => {
  it("accumula i pezzi, separa gli eventi e ignora i commenti", () => {
    const l = new LettoreSse();
    // Un evento spezzato a metà: finché manca la riga vuota non esce nulla.
    expect(l.aggiungi('event: testo_delta\ndata: {"te')).toEqual([]);
    expect(l.aggiungi('sto":"ciao"}\n\n')).toEqual([
      { evento: "testo_delta", dati: '{"testo":"ciao"}' },
    ]);
    // Riga di commento (keep-alive): nessun evento.
    expect(l.aggiungi(": keep-alive\n\n")).toEqual([]);
    // Fine riga in stile Windows.
    expect(l.aggiungi('event: fine\r\ndata: {"stato":"completato"}\r\n\r\n')).toHaveLength(1);
  });

  it("unisce più righe data con un a capo", () => {
    const l = new LettoreSse();
    expect(l.aggiungi("event: x\ndata: a\ndata: b\n\n")).toEqual([{ evento: "x", dati: "a\nb" }]);
  });

  it("restituisce più eventi arrivati nello stesso pezzo", () => {
    const l = new LettoreSse();
    const eventi = l.aggiungi("event: a\ndata: 1\n\nevent: b\ndata: 2\n\n");
    expect(eventi.map((e) => e.evento)).toEqual(["a", "b"]);
  });
});
