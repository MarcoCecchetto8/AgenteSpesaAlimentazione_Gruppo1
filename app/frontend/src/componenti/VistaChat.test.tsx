import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Conversazione } from "../api/tipi";
import { VistaChat } from "./VistaChat";

function conversazione(id: string): Conversazione {
  return {
    id, titolo: id, titolo_manuale: false, modello_id: null, livello_ragionamento: null,
    creata_il: "2026-11-28T10:00:00Z", aggiornata_il: "2026-11-28T10:00:00Z",
  };
}

// Stesse props per tutte le prove: cambia solo la conversazione aperta.
function elemento(id: string, suInvia: (testo: string) => void = vi.fn()) {
  return (
    <VistaChat
      conversazioneId={id} titolo={id} conversazione={conversazione(id)} modelli={null}
      agenteRaggiungibile={true} onCambiaModello={vi.fn()} onCambiaLivello={vi.fn()}
      messaggi={[]} generazioneAttiva={null} inStreaming={false} interrotta={false}
      suInvia={suInvia}
    />
  );
}

describe("VistaChat: bozza del messaggio per conversazione", () => {
  it("il testo non inviato resta nella sua chat: le altre partono vuote, tornando si ritrova", async () => {
    const { rerender } = render(elemento("a"));
    await userEvent.type(screen.getByRole("textbox"), "bozza della chat A");

    rerender(elemento("b"));
    expect(screen.getByRole("textbox")).toHaveValue("");
    await userEvent.type(screen.getByRole("textbox"), "bozza B");

    rerender(elemento("a"));
    expect(screen.getByRole("textbox")).toHaveValue("bozza della chat A");
    rerender(elemento("b"));
    expect(screen.getByRole("textbox")).toHaveValue("bozza B");
  });

  it("dopo l'invio la bozza di quella chat si svuota, quella delle altre no", async () => {
    const suInvia = vi.fn();
    const { rerender } = render(elemento("a", suInvia));
    await userEvent.type(screen.getByRole("textbox"), "resto qui");
    rerender(elemento("b", suInvia));
    await userEvent.type(screen.getByRole("textbox"), "invio questo{Enter}");
    expect(suInvia).toHaveBeenCalledWith("invio questo");
    expect(screen.getByRole("textbox")).toHaveValue("");

    rerender(elemento("a", suInvia));
    expect(screen.getByRole("textbox")).toHaveValue("resto qui");
  });
});
