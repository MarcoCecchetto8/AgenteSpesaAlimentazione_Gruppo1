import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { CampoMessaggio } from "./CampoMessaggio";

function mostra(disabilitato = false) {
  const inviati: string[] = [];
  render(<CampoMessaggio onInvia={(t) => inviati.push(t)} disabilitato={disabilitato} />);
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

  it("il pulsante di invio è un'icona con nome Invia", () => {
    mostra();
    const pulsante = screen.getByRole("button", { name: "Invia" });
    expect(pulsante.textContent).not.toBe("Invia");
  });

  it("solo spazi: non invia", async () => {
    const inviati = mostra();
    await userEvent.type(screen.getByRole("textbox"), "   {Enter}");
    expect(inviati).toEqual([]);
  });
});
