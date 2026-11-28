import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Icona, type NomeIcona } from "./Icona";

const NOMI: NomeIcona[] = [
  "spunta", "croce", "cerchio", "freccia-giu", "freccia-destra", "puntini", "piu", "matita", "cestino", "invio", "menu", "sole", "luna", "lente", "copia",
];

describe("Icona", () => {
  it.each(NOMI)("%s: SVG 20x20 decorativo, senza testo", (nome) => {
    const { container } = render(<Icona nome={nome} />);
    const svg = container.querySelector("svg") as SVGSVGElement;
    expect(svg).not.toBeNull();
    // Decorativa: gli screen reader la saltano, il nome sta nel pulsante che la contiene.
    expect(svg).toHaveAttribute("aria-hidden", "true");
    expect(svg).toHaveAttribute("focusable", "false");
    expect(svg).toHaveAttribute("viewBox", "0 0 20 20");
    expect(svg).toHaveClass(`icona-${nome}`);
    expect(svg.textContent).toBe("");
  });
});
