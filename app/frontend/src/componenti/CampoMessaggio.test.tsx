import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState, type ComponentProps } from "react";
import { describe, expect, it } from "vitest";
import { CampoMessaggio } from "./CampoMessaggio";

// Il campo è controllato: il testo lo tiene chi lo usa (nell'app, VistaChat).
// Questo involucro fa la stessa cosa, così i test provano il campo come nell'app.
function CampoConStato(props: Omit<ComponentProps<typeof CampoMessaggio>, "testo" | "suCambiaTesto">) {
  const [testo, setTesto] = useState("");
  return <CampoMessaggio {...props} testo={testo} suCambiaTesto={setTesto} />;
}

function mostra(disabilitato = false) {
  const inviati: string[] = [];
  render(<CampoConStato onInvia={(t) => inviati.push(t)} disabilitato={disabilitato} />);
  return inviati;
}

describe("CampoMessaggio", () => {
  it("Invio invia il testo e svuota il campo", async () => {
    const inviati = mostra();
    const campo = screen.getByRole("textbox");
    await userEvent.type(campo, "ciao{Enter}");
    expect(inviati).toEqual(["ciao"]);
    expect(campo).toHaveValue("");
  });

  it("Maiusc+Invio va a capo senza inviare", async () => {
    const inviati = mostra();
    const campo = screen.getByRole("textbox");
    await userEvent.type(campo, "a{Shift>}{Enter}{/Shift}b");
    expect(inviati).toEqual([]);
    expect(campo).toHaveValue("a\nb");
  });

  it("disabilitato: pulsante spento e Invio non invia", async () => {
    const inviati = mostra(true);
    expect(screen.getByRole("button", { name: "Invia" })).toBeDisabled();
    await userEvent.type(screen.getByRole("textbox"), "ciao{Enter}");
    expect(inviati).toEqual([]);
  });

  it("il pulsante di invio ha la scritta «Invia» e la freccia in SVG, non un carattere", () => {
    mostra();
    const pulsante = screen.getByRole("button", { name: "Invia" });
    expect(pulsante.querySelector("svg.icona-invio")).not.toBeNull();
    expect(pulsante.textContent).toBe("Invia");
  });

  it("in attesa: sacchetto della mascotte e testo, senza emoji", () => {
    render(<CampoConStato onInvia={() => {}} inAttesa />);
    const attesa = screen.getByRole("status");
    expect(attesa.textContent?.trim()).toBe("Sto preparando la risposta…");
    const mascotte = attesa.querySelector("svg.mascotte");
    expect(mascotte).toHaveClass("mascotte-attesa");
    expect(mascotte).toHaveAttribute("aria-hidden", "true");
  });

  it("in attesa: il sacchetto si riempie di un prodotto per passaggio concluso, al massimo 5", () => {
    const { rerender } = render(<CampoConStato onInvia={() => {}} inAttesa passiFatti={2} />);
    expect(document.querySelectorAll(".attesa .prodotto")).toHaveLength(2);
    rerender(<CampoConStato onInvia={() => {}} inAttesa passiFatti={9} />);
    expect(document.querySelectorAll(".attesa .prodotto")).toHaveLength(5);
  });

  it("mostra gli strumenti (la pillola del modello) prima del pulsante Invia", () => {
    render(<CampoConStato onInvia={() => {}} strumenti={<button type="button">Gemma 4</button>} />);
    const strumento = screen.getByRole("button", { name: "Gemma 4" });
    const invia = screen.getByRole("button", { name: "Invia" });
    // FOLLOWING: nel documento "Invia" viene dopo lo strumento, quindi sta alla sua destra.
    expect(strumento.compareDocumentPosition(invia) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    // Stanno sulla stessa riga, sotto il campo di testo.
    expect(strumento.parentElement).toBe(invia.parentElement);
  });

  it("mostra il testo ricevuto da fuori (es. una domanda di esempio)", () => {
    render(<CampoMessaggio onInvia={() => {}} testo="Domanda pronta" suCambiaTesto={() => {}} />);
    expect(screen.getByRole("textbox")).toHaveValue("Domanda pronta");
  });

  it("solo spazi: non invia", async () => {
    const inviati = mostra();
    await userEvent.type(screen.getByRole("textbox"), "   {Enter}");
    expect(inviati).toEqual([]);
  });

  it("risposta in corso: al posto di Invia c'è Ferma, cliccabile anche col campo spento", async () => {
    let fermate = 0;
    render(<CampoConStato onInvia={() => {}} disabilitato inAttesa onFerma={() => fermate++} />);
    expect(screen.queryByRole("button", { name: "Invia" })).toBeNull();
    const ferma = screen.getByRole("button", { name: "Ferma la risposta" });
    expect(ferma).toBeEnabled();
    expect(ferma.querySelector("svg.icona-ferma")).not.toBeNull();
    await userEvent.click(ferma);
    expect(fermate).toBe(1);
  });

  it("senza onFerma resta il pulsante Invia anche in attesa", () => {
    render(<CampoConStato onInvia={() => {}} disabilitato inAttesa />);
    expect(screen.getByRole("button", { name: "Invia" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Ferma la risposta" })).toBeNull();
  });
});
