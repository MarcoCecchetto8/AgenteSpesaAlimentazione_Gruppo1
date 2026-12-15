import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AvvisoEmbedding } from "./AvvisoEmbedding";

const BGE = "text-embedding-bge-m3";

describe("AvvisoEmbedding", () => {
  it("modello mancante: fascia con il nome del modello da scaricare", () => {
    render(<AvvisoEmbedding stato="mancante" modello={BGE} />);
    const avviso = screen.getByRole("status");
    expect(avviso).toHaveTextContent("Ricerca nelle linee guida non disponibile");
    expect(avviso).toHaveTextContent(`manca il modello di embedding ${BGE}`);
    expect(avviso).toHaveTextContent("Scaricalo e caricalo");
  });

  it("modello scaricato ma non caricato: chiede solo di caricarlo", () => {
    render(<AvvisoEmbedding stato="non_caricato" modello={BGE} />);
    expect(screen.getByRole("status")).toHaveTextContent("scaricato ma non caricato");
  });

  it("modello pronto o stato sconosciuto: nessuna fascia", () => {
    const { container, rerender } = render(<AvvisoEmbedding stato="ok" modello={BGE} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<AvvisoEmbedding stato="sconosciuto" modello={BGE} />);
    expect(container).toBeEmptyDOMElement();
  });
});
