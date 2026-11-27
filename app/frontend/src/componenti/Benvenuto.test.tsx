import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { MessaggioVista } from "../stato/messaggi";
import { VistaChat } from "./VistaChat";

const NOME = "Benvenuto, accomodati a tavola.";

const messaggio: MessaggioVista = {
  id: "m1", conversazione_id: "c1", posizione: 0, ruolo: "utente", contenuto: "Ciao",
  stato: "completato", errore_codice: null, errore_messaggio: null, modello_id: null,
  livello_ragionamento: null, ttft_ms: null, durata_ms: null, token_al_secondo: null,
  token_generati: null, creato_il: "2026-11-27T10:00:00Z", passaggi: [], fonti: [],
};

function vista(messaggi: MessaggioVista[]) {
  return render(
    <VistaChat
      conversazioneId="c1" titolo="Prova" conversazione={null} modelli={null}
      agenteRaggiungibile={true} onCambiaModello={vi.fn()} onCambiaLivello={vi.fn()}
      messaggi={messaggi} generazioneAttiva={null} inStreaming={false} interrotta={false}
      suInvia={vi.fn()}
    />,
  );
}

describe("Benvenuto", () => {
  it("compare con zero messaggi, letto come una frase sola, con la B nel capolettera", () => {
    const { container } = vista([]);
    expect(screen.getByRole("heading", { name: NOME })).toBeInTheDocument();
    expect(container.querySelector(".iniziale")?.textContent).toBe("B");
  });

  it("non compare quando c'è almeno un messaggio", () => {
    vista([messaggio]);
    expect(screen.queryByRole("heading", { name: NOME })).not.toBeInTheDocument();
  });
});
