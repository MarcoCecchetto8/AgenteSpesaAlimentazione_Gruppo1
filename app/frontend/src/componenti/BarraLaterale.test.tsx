import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { ConversazioneSintesi, ModelloAgente } from "../api/tipi";
import { BarraLaterale } from "./BarraLaterale";

const conversazioni: ConversazioneSintesi[] = [
  { id: "a", titolo: "Prima", aggiornata_il: "2026-11-24T10:00:00Z", modello_id: null },
  { id: "b", titolo: "Seconda", aggiornata_il: "2026-11-23T10:00:00Z", modello_id: null },
];

// Registra le chiamate a suRinomina in un array (più semplice di un mock).
function mostra(
  aperta = false,
  suChiudi: () => void = () => {},
  elenco = conversazioni,
  modelli: ModelloAgente[] | null = null,
) {
  const chiamate: [string, string][] = [];
  const suRinomina = async (id: string, titolo: string) => {
    chiamate.push([id, titolo]);
  };
  render(
    <BarraLaterale
      conversazioni={elenco}
      modelli={modelli}
      aperta={aperta}
      suChiudi={suChiudi}
      apertaId="b"
      suNuova={() => {}}
      suApri={() => {}}
      suRinomina={suRinomina}
      suElimina={() => {}}
      tema="chiaro"
      suCambiaTema={() => {}}
    />,
  );
  return chiamate;
}

describe("BarraLaterale", () => {
  it("evidenzia solo la conversazione aperta", () => {
    mostra();
    const voci = screen.getAllByRole("listitem");
    expect(voci[0]).not.toHaveAttribute("aria-current");
    expect(voci[1]).toHaveAttribute("aria-current", "true");
  });

  it("rifiuta un titolo vuoto e salva uno valido con Invio", async () => {
    const utente = userEvent.setup();
    const chiamate = mostra();

    await utente.click(screen.getAllByLabelText("Menu conversazione")[0]);
    await utente.click(screen.getByText("Rinomina"));
    const campo = screen.getByLabelText("Nuovo titolo");

    await utente.clear(campo);
    await utente.type(campo, "   {Enter}");
    expect(screen.getByText("Il titolo non può essere vuoto")).toBeInTheDocument();
    expect(chiamate).toEqual([]);

    await utente.type(campo, "Spesa{Enter}");
    expect(chiamate).toEqual([["a", "Spesa"]]);
  });

  it("raggruppa le conversazioni sotto Oggi", () => {
    mostra(false, () => {}, [{ id: "c", titolo: "Adesso", aggiornata_il: new Date().toISOString(), modello_id: null }]);
    expect(screen.getByRole("heading", { name: "Oggi" })).toBeInTheDocument();
  });

  it("Esc chiude il pannello aperto", async () => {
    const suChiudi = vi.fn();
    mostra(true, suChiudi);
    await userEvent.keyboard("{Escape}");
    expect(suChiudi).toHaveBeenCalledTimes(1);
  });

  it("un tocco sul velo chiude il pannello", async () => {
    const suChiudi = vi.fn();
    mostra(true, suChiudi);
    await userEvent.click(screen.getByLabelText("Chiudi elenco conversazioni"));
    expect(suChiudi).toHaveBeenCalled();
  });

  it("il titolo lungo ha la classe di troncamento", () => {
    mostra();
    expect(screen.getByText("Prima")).toHaveClass("troncato");
  });

  it("all'apertura il focus entra nel pannello", () => {
    mostra(true);
    expect(screen.getByRole("button", { name: /Nuova conversazione/ })).toHaveFocus();
  });

  it("Esc nel campo di rinomina annulla la rinomina senza chiudere il pannello", async () => {
    const suChiudi = vi.fn();
    mostra(true, suChiudi);
    await userEvent.click(screen.getAllByLabelText("Menu conversazione")[0]);
    await userEvent.click(screen.getByText("Rinomina"));
    expect(screen.getByLabelText("Nuovo titolo")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByLabelText("Nuovo titolo")).toBeNull();
    expect(suChiudi).not.toHaveBeenCalled();
  });

  // La voce mostra il nome leggibile del modello (come la pillola), non l'id tecnico.
  const conGemma = [{ id: "g", titolo: "Frutta", aggiornata_il: "2026-11-24T10:00:00Z", modello_id: "google/gemma-4-e2b" }];
  const gemma: ModelloAgente = {
    id: "google/gemma-4-e2b", nome: "Gemma 4 E2B", caricato: true, supporta_strumenti: true, ragionamento: null,
  };

  it("con l'elenco modelli la voce mostra il nome del modello", () => {
    mostra(false, () => {}, conGemma, [gemma]);
    expect(screen.getByText(/Gemma 4 E2B/)).toBeInTheDocument();
    expect(screen.queryByText(/google\/gemma-4-e2b/)).toBeNull();
  });

  it("senza elenco modelli la voce mostra l'id", () => {
    mostra(false, () => {}, conGemma, null);
    expect(screen.getByText(/google\/gemma-4-e2b/)).toBeInTheDocument();
  });

  it("modello non più installato: la voce mostra l'id", () => {
    mostra(false, () => {}, conGemma, []);
    expect(screen.getByText(/google\/gemma-4-e2b/)).toBeInTheDocument();
  });

  it("icone disegnate in SVG, non caratteri: menu della voce e Nuova conversazione", () => {
    mostra();
    const menu = screen.getAllByLabelText("Menu conversazione")[0];
    expect(menu.querySelector("svg.icona-puntini")).not.toBeNull();
    expect(menu.textContent).toBe("");
    const nuova = screen.getByRole("button", { name: "Nuova conversazione" });
    expect(nuova.querySelector("svg.icona-piu")).not.toBeNull();
  });
});
