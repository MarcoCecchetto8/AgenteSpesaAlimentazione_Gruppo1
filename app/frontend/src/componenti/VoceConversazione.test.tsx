import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ConversazioneSintesi } from "../api/tipi";
import { VoceConversazione } from "./VoceConversazione";

const conversazione: ConversazioneSintesi = {
  id: "a", titolo: "Prima", aggiornata_il: "2026-11-24T10:00:00Z", modello_id: null,
};

function mostra(suRinomina: (t: string) => Promise<void> = async () => {}, suElimina = vi.fn()) {
  render(
    <>
      <ul>
        <VoceConversazione
          conversazione={conversazione} aperta={false} nomeModello={null}
          suApri={() => {}} suRinomina={suRinomina} suElimina={suElimina}
        />
      </ul>
      <button>Fuori</button>
      <p>Testo fuori</p>
    </>,
  );
  return suElimina;
}

const menu = () => screen.getByRole("button", { name: "Menu conversazione" });

afterEach(() => vi.restoreAllMocks());

describe("VoceConversazione", () => {
  it("••• mostra Rinomina, Elimina e Chiudi e mette il focus su Rinomina", async () => {
    mostra();
    await userEvent.click(menu());
    expect(screen.getByRole("button", { name: "Rinomina" })).toHaveFocus();
    expect(screen.getByRole("button", { name: "Elimina" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Chiudi" })).toBeInTheDocument();
  });

  it("Chiudi ed Esc tornano a riposo e rimettono il focus su •••", async () => {
    mostra();
    await userEvent.click(menu());
    await userEvent.click(screen.getByRole("button", { name: "Chiudi" }));
    expect(screen.queryByRole("button", { name: "Rinomina" })).toBeNull();
    expect(menu()).toHaveFocus();

    await userEvent.click(menu());
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("button", { name: "Rinomina" })).toBeNull();
    expect(menu()).toHaveFocus();
  });

  it("Elimina chiede conferma con il focus su Annulla; Elimina chiama suElimina una volta", async () => {
    const suElimina = mostra();
    await userEvent.click(menu());
    await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    expect(screen.getByRole("group", { name: "Eliminare la conversazione «Prima»?" })).toBeInTheDocument();
    expect(screen.getByText("Eliminare?")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Annulla" })).toHaveFocus();
    expect(suElimina).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    expect(suElimina).toHaveBeenCalledTimes(1);
  });

  it("conferma annullata con Annulla, con Esc e con un click fuori: suElimina non viene chiamato", async () => {
    const suElimina = mostra();
    const apriConferma = async () => {
      await userEvent.click(menu());
      await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    };

    await apriConferma();
    await userEvent.click(screen.getByRole("button", { name: "Annulla" }));
    expect(screen.queryByRole("group")).toBeNull();
    expect(menu()).toHaveFocus();

    await apriConferma();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("group")).toBeNull();

    await apriConferma();
    await userEvent.click(screen.getByRole("button", { name: "Fuori" }));
    expect(screen.queryByRole("group")).toBeNull();
    // Il click fuori non sposta il focus: resta su ciò che è stato cliccato.
    expect(screen.getByRole("button", { name: "Fuori" })).toHaveFocus();

    expect(suElimina).not.toHaveBeenCalled();
  });

  it("click su un elemento non focalizzabile fuori: la riga si chiude e •••  non prende il focus", async () => {
    mostra();
    await userEvent.click(menu());
    await userEvent.click(screen.getByText("Testo fuori"));
    expect(screen.queryByRole("button", { name: "Rinomina" })).toBeNull();
    expect(menu()).not.toHaveFocus();
  });

  it("il fuoco che esce dalla riga (tastiera) la chiude: una sola voce trasformata", async () => {
    mostra();
    await userEvent.click(menu());
    act(() => screen.getByRole("button", { name: "Fuori" }).focus());
    expect(screen.queryByRole("button", { name: "Rinomina" })).toBeNull();
    expect(screen.getByRole("button", { name: "Fuori" })).toHaveFocus();
  });

  it("dopo il primo click «Elimina» si spegne: niente doppia richiesta", async () => {
    const suElimina = mostra();
    await userEvent.click(menu());
    await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    const elimina = screen.getByRole("button", { name: "Elimina" });
    await userEvent.click(elimina);
    await userEvent.click(elimina);
    expect(suElimina).toHaveBeenCalledTimes(1);
  });

  async function apriRinomina() {
    await userEvent.click(menu());
    await userEvent.click(screen.getByRole("button", { name: "Rinomina" }));
    return screen.getByRole("textbox", { name: "Nuovo titolo" }) as HTMLInputElement;
  }

  it("Rinomina: testo selezionato; Invio salva il titolo ripulito; dopo il salvataggio il focus è sul titolo", async () => {
    const suRinomina = vi.fn(async () => {});
    mostra(suRinomina);
    const campo = await apriRinomina();
    expect(campo).toHaveFocus();
    expect(campo.selectionStart).toBe(0);
    expect(campo.selectionEnd).toBe(campo.value.length);
    expect(screen.getByText("Invio per salvare · Esc per annullare")).toBeInTheDocument();

    await userEvent.keyboard("  Spesa  {Enter}");
    expect(suRinomina).toHaveBeenCalledWith("Spesa");
    expect(await screen.findByRole("button", { name: /Prima/ })).toHaveFocus();
  });

  it("✓ Salva fa lo stesso di Invio", async () => {
    const suRinomina = vi.fn(async () => {});
    mostra(suRinomina);
    await apriRinomina();
    await userEvent.keyboard("Cena");
    await userEvent.click(screen.getByRole("button", { name: "Salva" }));
    expect(suRinomina).toHaveBeenCalledWith("Cena");
    expect(await screen.findByRole("button", { name: /Prima/ })).toHaveFocus();
  });

  it("titolo vuoto: messaggio, resta nel campo; ✕ Annulla esce senza salvare", async () => {
    const suRinomina = vi.fn(async () => {});
    mostra(suRinomina);
    const campo = await apriRinomina();
    await userEvent.clear(campo);
    await userEvent.type(campo, "   {Enter}");
    expect(screen.getByText("Il titolo non può essere vuoto")).toBeInTheDocument();
    expect(campo).toBeInTheDocument();
    expect(suRinomina).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole("button", { name: "Annulla" }));
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(suRinomina).not.toHaveBeenCalled();
    expect(menu()).toHaveFocus();
  });

  it("errore del backend: il messaggio compare sotto il campo e si resta in rinomina", async () => {
    mostra(async () => { throw new Error("Titolo già usato"); });
    await apriRinomina();
    await userEvent.keyboard("{Enter}");
    expect(await screen.findByText("Titolo già usato")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Nuovo titolo" })).toBeInTheDocument();
  });

  it("click fuori durante un salvataggio in corso: poi la chiusura di Chiudi rifocalizza •••", async () => {
    let finisci: () => void = () => {};
    mostra(() => new Promise<void>((r) => { finisci = r; }));
    await apriRinomina();
    await userEvent.keyboard("{Enter}");
    await userEvent.click(screen.getByRole("button", { name: "Fuori" }));
    finisci();
    await userEvent.click(menu());
    await userEvent.click(screen.getByRole("button", { name: "Chiudi" }));
    expect(menu()).toHaveFocus();
  });

  it("window.confirm non viene mai chiamato", async () => {
    const conferma = vi.spyOn(window, "confirm");
    mostra();
    await userEvent.click(menu());
    await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    expect(conferma).not.toHaveBeenCalled();
  });
});
