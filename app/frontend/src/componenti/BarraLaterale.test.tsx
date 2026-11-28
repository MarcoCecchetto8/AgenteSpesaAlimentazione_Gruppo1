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
  ridotta = false,
  suRiduci: () => void = () => {},
  suPresentazione: () => void = () => {},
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
      ridotta={ridotta}
      suRiduci={suRiduci}
      suPresentazione={suPresentazione}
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
    await utente.click(screen.getByRole("button", { name: "Rinomina" }));
    const campo = screen.getByLabelText("Nuovo titolo");

    await utente.clear(campo);
    await utente.type(campo, "   {Enter}");
    expect(screen.getByText("Il titolo non può essere vuoto")).toBeInTheDocument();
    expect(chiamate).toEqual([]);

    await utente.type(campo, "Spesa{Enter}");
    expect(chiamate).toEqual([["a", "Spesa"]]);
  });

  it("aprire ••• su una seconda voce chiude la prima", async () => {
    mostra();
    const puntini = screen.getAllByLabelText("Menu conversazione");
    await userEvent.click(puntini[0]);
    expect(screen.getAllByRole("button", { name: "Rinomina" })).toHaveLength(1);
    // La voce aperta ha perso il suo «•••»: quello rimasto è della seconda.
    await userEvent.click(screen.getByLabelText("Menu conversazione"));
    expect(screen.getAllByRole("button", { name: "Rinomina" })).toHaveLength(1);
    // La prima è tornata a riposo: ha di nuovo il suo «•••» (la seconda, trasformata, no).
    expect(screen.getAllByLabelText("Menu conversazione")).toHaveLength(1);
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
    await userEvent.click(screen.getByRole("button", { name: "Rinomina" }));
    expect(screen.getByLabelText("Nuovo titolo")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByLabelText("Nuovo titolo")).toBeNull();
    expect(suChiudi).not.toHaveBeenCalled();
  });

  it("Esc nella riga di azioni e nella conferma non arriva alla finestra né chiude il pannello", async () => {
    const suChiudi = vi.fn();
    const suFinestra = vi.fn();
    window.addEventListener("keydown", suFinestra);
    mostra(true, suChiudi);
    await userEvent.click(screen.getAllByLabelText("Menu conversazione")[0]);
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("button", { name: "Rinomina" })).toBeNull();
    await userEvent.click(screen.getAllByLabelText("Menu conversazione")[0]);
    await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByText("Eliminare?")).toBeNull();
    window.removeEventListener("keydown", suFinestra);
    expect(suFinestra).not.toHaveBeenCalled();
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

  // Il pulsante «•••» è nascosto con la sola opacità (CSS) finché la voce non ha mouse o
  // fuoco: deve restare nell'ordine di tabulazione, altrimenti da tastiera non si raggiunge.
  it("il pulsante «•••» resta raggiungibile con Tab subito dopo il titolo della voce", async () => {
    mostra();
    await userEvent.click(screen.getByRole("button", { name: /Prima/ }));
    await userEvent.tab();
    expect(screen.getAllByLabelText("Menu conversazione")[0]).toHaveFocus();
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

  describe("barra riducibile (UI-01, UI-02)", () => {
    it("barra espansa: il pulsante «Riduci la barra» ha aria-expanded true e chiama suRiduci", async () => {
      const suRiduci = vi.fn();
      mostra(false, () => {}, conversazioni, null, false, suRiduci);
      const pulsante = screen.getByRole("button", { name: "Riduci la barra" });
      expect(pulsante).toHaveAttribute("aria-expanded", "true");
      await userEvent.click(pulsante);
      expect(suRiduci).toHaveBeenCalledTimes(1);
    });

    it("barra ridotta: «Espandi la barra», niente elenco, resta «Nuova conversazione»", () => {
      mostra(false, () => {}, conversazioni, null, true);
      expect(screen.getByRole("button", { name: "Espandi la barra" })).toHaveAttribute("aria-expanded", "false");
      expect(screen.queryByRole("listitem")).toBeNull();
      expect(screen.queryByRole("heading")).toBeNull();
      expect(screen.getByRole("button", { name: "Nuova conversazione" })).toBeInTheDocument();
    });

    it("sole e luna sono verticali solo a barra ridotta", () => {
      mostra(false, () => {}, conversazioni, null, false);
      expect(screen.getByRole("group", { name: "Tema" })).not.toHaveClass("verticale");
    });
    it("sole e luna verticali con la barra ridotta", () => {
      mostra(false, () => {}, conversazioni, null, true);
      expect(screen.getByRole("group", { name: "Tema" })).toHaveClass("verticale");
    });

    it("su telefono il pannello aperto ha la disposizione espansa anche se la preferenza è «ridotta»", () => {
      mostra(true, () => {}, conversazioni, null, true);
      expect(screen.getAllByRole("listitem")).toHaveLength(2);
      expect(screen.getByRole("group", { name: "Tema" })).not.toHaveClass("verticale");
    });

    it("la voce aperta ha solo la classe voce-aperta, senza elementi per una barretta", () => {
      mostra();
      const voce = screen.getAllByRole("listitem")[1];
      expect(voce).toHaveClass("voce-aperta");
      expect(voce.children).toHaveLength(2); // titolo e menu, nient'altro
    });

    it("«Nuova conversazione» contiene l'icona + e la scritta nascosta agli screen reader", () => {
      mostra();
      const nuova = screen.getByRole("button", { name: "Nuova conversazione" });
      expect(nuova.querySelector("svg.icona-piu")).not.toBeNull();
      const scritta = nuova.querySelector("span.scritta");
      expect(scritta).toHaveTextContent("Nuova conversazione");
      expect(scritta).toHaveAttribute("aria-hidden", "true");
    });
  });

  it("il nome è un pulsante con descrizione «Rivedi la presentazione» e chiama suPresentazione", async () => {
    const utente = userEvent.setup();
    const suPresentazione = vi.fn();
    mostra(false, () => {}, conversazioni, null, false, () => {}, suPresentazione);
    const nome = screen.getByRole("button", { name: "Assistente culinario" });
    expect(nome).toHaveAccessibleDescription("Rivedi la presentazione");
    await utente.click(nome);
    expect(suPresentazione).toHaveBeenCalledTimes(1);
  });

  it("a barra ridotta il nome non c'è", () => {
    mostra(false, () => {}, conversazioni, null, true);
    expect(screen.queryByRole("button", { name: "Assistente culinario" })).toBeNull();
  });
});
