import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Conversazione } from "../api/tipi";
import type { MessaggioVista } from "../stato/messaggi";
import { DomandeEsempio } from "./DomandeEsempio";
import { VistaChat } from "./VistaChat";

const TESTI = [
  "Sono allergico alla frutta a guscio: quali biscotti posso comprare?",
  "Confronta due yogurt: quale ha meno zuccheri?",
  "Quante volte a settimana si possono mangiare i dolci?",
  "Che cereali mi consigli per la colazione di un bambino?",
];

const conversazione: Conversazione = {
  id: "c1", titolo: "Prova", titolo_manuale: false, modello_id: null, livello_ragionamento: null,
  creata_il: "2026-11-28T10:00:00Z", aggiornata_il: "2026-11-28T10:00:00Z",
};

const messaggio: MessaggioVista = {
  id: "m1", conversazione_id: "c1", posizione: 0, ruolo: "utente", contenuto: "Ciao",
  stato: "completato", errore_codice: null, errore_messaggio: null, modello_id: null,
  livello_ragionamento: null, ttft_ms: null, durata_ms: null, token_al_secondo: null,
  token_generati: null, creato_il: "2026-11-28T10:00:00Z", passaggi: [], fonti: [],
};

function vista(messaggi: MessaggioVista[] = [], generazioneAttiva: string | null = null) {
  const suInvia = vi.fn();
  render(
    <VistaChat
      conversazioneId="c1" titolo="Prova" conversazione={conversazione} modelli={null}
      agenteRaggiungibile={true} onCambiaModello={vi.fn()} onCambiaLivello={vi.fn()}
      messaggi={messaggi} generazioneAttiva={generazioneAttiva} inStreaming={false} interrotta={false}
      suInvia={suInvia}
      suFerma={vi.fn()}
    />,
  );
  return suInvia;
}

describe("DomandeEsempio", () => {
  it("quattro pulsanti con i testi esatti, in ordine, dentro «Domande di esempio»", () => {
    render(<DomandeEsempio suScegli={() => {}} />);
    const elenco = screen.getByRole("list", { name: "Domande di esempio" });
    const pulsanti = within(elenco).getAllByRole("button");
    expect(pulsanti.map((p) => p.textContent)).toEqual(TESTI);
  });

  it("il click passa la domanda a suScegli", async () => {
    const scelte: string[] = [];
    render(<DomandeEsempio suScegli={(d) => scelte.push(d)} />);
    await userEvent.click(screen.getByRole("button", { name: TESTI[1] }));
    expect(scelte).toEqual([TESTI[1]]);
  });

  it("disattivate: nessun pulsante si può premere", () => {
    render(<DomandeEsempio suScegli={() => {}} disabilitato />);
    for (const p of screen.getAllByRole("button")) expect(p).toBeDisabled();
  });
});

describe("Domande di esempio nella chat", () => {
  it("il click mette la domanda nel campo, con il focus e il cursore alla fine, senza inviare", async () => {
    const suInvia = vista();
    const campo = screen.getByRole<HTMLTextAreaElement>("textbox");
    await userEvent.type(campo, "testo vecchio");
    await userEvent.click(screen.getByRole("button", { name: TESTI[0] }));
    expect(campo).toHaveValue(TESTI[0]);
    expect(campo).toHaveFocus();
    expect(campo.selectionStart).toBe(TESTI[0].length);
    expect(campo.selectionEnd).toBe(TESTI[0].length);
    expect(suInvia).not.toHaveBeenCalled();
  });

  it("dopo il click Invio invia la domanda e svuota il campo", async () => {
    const suInvia = vista();
    await userEvent.click(screen.getByRole("button", { name: TESTI[2] }));
    await userEvent.keyboard("{Enter}");
    expect(suInvia).toHaveBeenCalledWith(TESTI[2]);
    expect(screen.getByRole("textbox")).toHaveValue("");
  });

  it("con il campo disattivato (risposta in corso) anche le pillole sono disattivate", () => {
    vista([], "c1");
    expect(screen.getByRole("textbox")).toBeDisabled();
    const elenco = screen.getByRole("list", { name: "Domande di esempio" });
    for (const p of within(elenco).getAllByRole("button")) expect(p).toBeDisabled();
  });

  it("non compaiono in una chat con messaggi", () => {
    vista([messaggio]);
    expect(screen.queryByRole("list", { name: "Domande di esempio" })).not.toBeInTheDocument();
  });
});
