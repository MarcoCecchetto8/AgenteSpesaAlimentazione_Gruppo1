import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Conversazione } from "../api/tipi";
import type { MessaggioVista } from "../stato/messaggi";
import { VistaChat } from "./VistaChat";

const NOME = "Cosa mettiamo nel sacchetto?";

const messaggio: MessaggioVista = {
  id: "m1", conversazione_id: "c1", posizione: 0, ruolo: "utente", contenuto: "Ciao",
  stato: "completato", errore_codice: null, errore_messaggio: null, modello_id: null,
  livello_ragionamento: null, ttft_ms: null, durata_ms: null, token_al_secondo: null,
  token_generati: null, creato_il: "2026-11-27T10:00:00Z", passaggi: [], fonti: [],
};

const conversazione: Conversazione = {
  id: "c1", titolo: "Prova", titolo_manuale: false, modello_id: null, livello_ragionamento: null,
  creata_il: "2026-11-27T10:00:00Z", aggiornata_il: "2026-11-27T10:00:00Z",
};

function vista(messaggi: MessaggioVista[], conv: Conversazione | null = conversazione) {
  return render(
    <VistaChat
      conversazioneId="c1" titolo="Prova" conversazione={conv} modelli={null}
      agenteRaggiungibile={true} onCambiaModello={vi.fn()} onCambiaLivello={vi.fn()}
      messaggi={messaggi} generazioneAttiva={null} inStreaming={false} interrotta={false}
      suInvia={vi.fn()}
      suFerma={vi.fn()}
    />,
  );
}

describe("Benvenuto", () => {
  it("compare con zero messaggi: titolo e mascotte che saluta, nascosta agli screen reader", () => {
    const { container } = vista([]);
    expect(screen.getByRole("heading", { name: NOME })).toBeInTheDocument();
    const mascotte = container.querySelector(".benvenuto svg.mascotte");
    expect(mascotte).toHaveClass("mascotte-saluta");
    expect(mascotte).toHaveAttribute("aria-hidden", "true");
  });

  it("non compare finché la conversazione non è caricata (niente lampo all'apertura)", () => {
    vista([], null);
    expect(screen.queryByRole("heading", { name: NOME })).not.toBeInTheDocument();
  });

  it("non compare quando c'è almeno un messaggio", () => {
    vista([messaggio]);
    expect(screen.queryByRole("heading", { name: NOME })).not.toBeInTheDocument();
  });
});
