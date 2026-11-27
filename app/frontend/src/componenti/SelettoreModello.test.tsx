import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { ModelloAgente } from "../api/tipi";
import { SelettoreModello } from "./SelettoreModello";

const TESTO_DISATTIVATO =
  "Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida.";

const MODELLI: ModelloAgente[] = [
  { id: "qwen", nome: "Qwen 3", caricato: true, supporta_strumenti: true, ragionamento: null },
  { id: "gemma", nome: "Gemma 2", caricato: true, supporta_strumenti: false, ragionamento: null },
  { id: "llama", nome: "Llama 3", caricato: false, supporta_strumenti: true, ragionamento: null },
  // Modello che ragiona: dichiara solo off/on come fa LM Studio, ma l'interfaccia offre i 4 livelli (ADR-010).
  {
    id: "gemma4",
    nome: "Gemma 4 E2B",
    caricato: true,
    supporta_strumenti: true,
    ragionamento: { livelli: ["off", "on"], predefinito: "on" },
  },
];

interface Opzioni {
  modelli?: ModelloAgente[] | null;
  raggiungibile?: boolean;
  livello?: string | null;
  disabilitato?: boolean;
}

function mostra(selezionato: string | null, opzioni: Opzioni = {}) {
  const { modelli = MODELLI, raggiungibile = true, livello = null, disabilitato = false } = opzioni;
  const onCambia = vi.fn();
  const onCambiaLivello = vi.fn();
  render(
    <div>
      <SelettoreModello
        modelli={modelli}
        selezionato={selezionato}
        agenteRaggiungibile={raggiungibile}
        disabilitato={disabilitato}
        livello={livello}
        onCambia={onCambia}
        onCambiaLivello={onCambiaLivello}
      />
      {/* Un elemento esterno per provare il "click fuori". */}
      <p>fuori</p>
    </div>,
  );
  return { onCambia, onCambiaLivello };
}

// Apre il menu cliccando la pillola che mostra il modello corrente.
async function apri() {
  await userEvent.click(screen.getByRole("button", { name: /Qwen 3|Gemma 4|Scegli un modello|vecchio/ }));
}

describe("SelettoreModello: pillola e menu", () => {
  it("modello che ragiona con livello salvato 'on': la pillola mostra «Gemma 4 · media»", () => {
    mostra("gemma4", { livello: "on" });
    expect(screen.getByRole("button", { name: "Gemma 4 · media" })).toBeInTheDocument();
  });

  it("modello che ragiona senza livello salvato: media", () => {
    mostra("gemma4", { livello: null });
    expect(screen.getByRole("button", { name: "Gemma 4 · media" })).toBeInTheDocument();
  });

  it("modello che non ragiona: solo il nome breve, e niente sezione «Intensità di pensiero»", async () => {
    mostra("qwen", { livello: "on" });
    const pillola = screen.getByRole("button", { name: "Qwen 3" });
    expect(pillola.textContent).not.toContain("·");
    await apri();
    expect(screen.getByText("Modello")).toBeInTheDocument();
    expect(screen.queryByText("Intensità di pensiero")).toBeNull();
    expect(screen.queryByRole("button", { name: "alta" })).toBeNull();
  });

  it("modello che ragiona: quattro livelli con aria-pressed, quello valido è premuto", async () => {
    mostra("gemma4", { livello: "on" });
    await apri();
    expect(screen.getByText("Intensità di pensiero")).toBeInTheDocument();
    for (const nome of ["off", "bassa", "alta"]) {
      expect(screen.getByRole("button", { name: nome })).toHaveAttribute("aria-pressed", "false");
    }
    expect(screen.getByRole("button", { name: "media" })).toHaveAttribute("aria-pressed", "true");
  });

  it("click su «alta» chiama onCambiaLivello('high')", async () => {
    const { onCambiaLivello, onCambia } = mostra("gemma4", { livello: "medium" });
    await apri();
    await userEvent.click(screen.getByRole("button", { name: "alta" }));
    expect(onCambiaLivello).toHaveBeenCalledWith("high");
    expect(onCambia).not.toHaveBeenCalled();
  });

  it("all'apertura il fuoco va sull'opzione del modello scelto; Esc chiude e lo riporta sulla pillola", async () => {
    mostra("llama");
    const pillola = screen.getByRole("button", { name: /Llama 3/ });
    await userEvent.click(pillola);
    expect(screen.getByRole("option", { name: /Llama 3/ })).toHaveFocus();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("listbox")).toBeNull();
    expect(pillola).toHaveFocus();
  });

  it("click fuori chiude il menu", async () => {
    mostra("qwen");
    await apri();
    expect(screen.getByRole("listbox")).toBeInTheDocument();
    await userEvent.click(screen.getByText("fuori"));
    expect(screen.queryByRole("listbox")).toBeNull();
  });

  it("durante la generazione la pillola è spenta e il menu non si apre", async () => {
    mostra("gemma4", { disabilitato: true });
    const pillola = screen.getByRole("button", { name: "Gemma 4 · media" });
    expect(pillola).toBeDisabled();
    await userEvent.click(pillola);
    expect(screen.queryByRole("listbox")).toBeNull();
  });

  it("nome lungo: il testo sta nello span che lo tronca con «…», la freccia resta fuori", () => {
    const lungo: ModelloAgente = {
      id: "lungo",
      nome: "Unsloth Qwen3.8 Instruct Distilled Experimental Edition UD",
      caricato: true,
      supporta_strumenti: true,
      ragionamento: null,
    };
    mostra("lungo", { modelli: [lungo] });
    const pillola = screen.getByRole("button", { name: lungo.nome });
    expect(pillola.querySelector(".troncato")?.textContent).toBe(lungo.nome);
    expect(pillola.querySelector(".troncato svg")).toBeNull();
    expect(pillola.querySelector("svg.icona-freccia-giu")).not.toBeNull();
  });
});

// Comportamenti di ADR-004, invariati con la nuova pillola.
describe("SelettoreModello: regole di ADR-004", () => {
  it("modello senza strumenti: aria-disabled, click mostra il motivo e non cambia", async () => {
    const { onCambia } = mostra("qwen");
    await apri();
    const opzione = screen.getByRole("option", { name: /Gemma 2/ });
    expect(opzione).toHaveAttribute("aria-disabled", "true");
    expect(screen.queryByText(TESTO_DISATTIVATO)).toBeNull();
    await userEvent.click(opzione);
    expect(screen.getByText(TESTO_DISATTIVATO)).toBeInTheDocument();
    expect(onCambia).not.toHaveBeenCalled();
  });

  it.each([["{Enter}"], [" "]])("da tastiera (%j) sull'opzione a fuoco: motivo, nessun cambio", async (tasto) => {
    const { onCambia } = mostra("qwen");
    await apri();
    const opzione = screen.getByRole("option", { name: /Gemma 2/ });
    opzione.focus();
    expect(opzione).toHaveFocus();
    await userEvent.keyboard(tasto);
    expect(screen.getByText(TESTO_DISATTIVATO)).toBeInTheDocument();
    expect(onCambia).not.toHaveBeenCalled();
  });

  it("modello supportato: chiama onCambia e chiude il menu", async () => {
    const { onCambia } = mostra("qwen");
    await apri();
    await userEvent.click(screen.getByRole("option", { name: /Llama 3/ }));
    expect(onCambia).toHaveBeenCalledWith("llama");
    expect(screen.queryByRole("listbox")).toBeNull();
  });

  it("la pillola ha la freccia in SVG, non il carattere ▾", () => {
    mostra("qwen");
    const pillola = screen.getByRole("button", { name: "Qwen 3" });
    expect(pillola).toHaveClass("pillola");
    expect(pillola.textContent).not.toContain("▾");
    expect(pillola.querySelector("svg.icona-freccia-giu")).not.toBeNull();
  });

  it("il modello selezionato nell'elenco ha la spunta, gli altri no", async () => {
    mostra("qwen");
    await apri();
    expect(screen.getByRole("option", { name: /Qwen 3/ }).querySelector(".icona-spunta")).not.toBeNull();
    expect(screen.getByRole("option", { name: /Llama 3/ }).querySelector(".icona-spunta")).toBeNull();
  });

  it("modello non caricato: avvisa che la prima risposta sarà più lenta", () => {
    mostra("llama");
    expect(screen.getByText("non in memoria: la prima risposta sarà più lenta")).toBeInTheDocument();
  });

  it("nel menu ogni opzione ha l'etichetta breve «in memoria» / «da caricare», non la frase lunga", async () => {
    mostra("qwen");
    await apri();
    expect(screen.getByRole("option", { name: /Qwen 3/ })).toHaveTextContent("in memoria");
    expect(screen.getByRole("option", { name: /Llama 3/ })).toHaveTextContent("da caricare");
    expect(screen.queryByText("non in memoria: la prima risposta sarà più lenta")).toBeNull();
  });

  // Modello "disclosure": il pannello non è un role="menu", quindi niente aria-haspopup
  // (che vale "menu"). Bastano aria-expanded e aria-controls.
  it("la pillola è un pulsante disclosure: aria-expanded e aria-controls, niente aria-haspopup", async () => {
    mostra("qwen");
    const pillola = screen.getByRole("button", { name: "Qwen 3" });
    expect(pillola).not.toHaveAttribute("aria-haspopup");
    expect(pillola).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(pillola);
    expect(pillola).toHaveAttribute("aria-expanded", "true");
    const pannello = document.getElementById(pillola.getAttribute("aria-controls") ?? "");
    expect(pannello).toContainElement(screen.getByRole("listbox"));
  });

  it("all'apertura porta in vista il modello selezionato", async () => {
    // jsdom non ha scrollIntoView: lo aggiungiamo finto solo per questo test.
    const scorri = vi.fn();
    Element.prototype.scrollIntoView = scorri;
    mostra("llama");
    await userEvent.click(screen.getByRole("button", { name: /Llama 3/ }));
    expect(scorri).toHaveBeenCalledWith({ block: "nearest" });
    expect(scorri.mock.contexts[0]).toBe(screen.getByRole("option", { name: /Llama 3/ }));
    delete (Element.prototype as Partial<Element>).scrollIntoView;
  });

  it("con molti modelli la sezione «Intensità di pensiero» c'è comunque", async () => {
    const molti: ModelloAgente[] = Array.from({ length: 9 }, (_, i) => ({
      id: `m${i}`, nome: `Modello ${i}`, caricato: i % 2 === 0, supporta_strumenti: true, ragionamento: null,
    }));
    molti.push(MODELLI[3]);
    mostra("gemma4", { modelli: molti, livello: "medium" });
    await apri();
    expect(screen.getByText("Intensità di pensiero")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "alta" })).toBeInTheDocument();
  });

  it("scegliere il modello già selezionato non chiama onCambia e chiude il menu", async () => {
    const { onCambia } = mostra("qwen");
    await apri();
    await userEvent.click(screen.getByRole("option", { name: /Qwen 3/ }));
    expect(onCambia).not.toHaveBeenCalled();
    expect(screen.queryByRole("listbox")).toBeNull();
  });

  it("se la pillola si spegne con il menu aperto, il menu si chiude e non ricompare a fine generazione", async () => {
    const onCambia = vi.fn();
    const props = {
      modelli: MODELLI, selezionato: "qwen", agenteRaggiungibile: true, livello: null,
      onCambia, onCambiaLivello: vi.fn(),
    };
    const { rerender } = render(<SelettoreModello {...props} disabilitato={false} />);
    await userEvent.click(screen.getByRole("button", { name: "Qwen 3" }));
    expect(screen.getByRole("listbox")).toBeInTheDocument();
    rerender(<SelettoreModello {...props} disabilitato={true} />);
    rerender(<SelettoreModello {...props} disabilitato={false} />);
    expect(screen.queryByRole("listbox")).toBeNull();
  });

  it("modello selezionato assente dall'elenco ottenuto: modello non più disponibile", () => {
    mostra("vecchio");
    expect(screen.getByText("modello non più disponibile")).toBeInTheDocument();
  });

  it("nessun modello scelto: segnaposto, e niente avviso di modello assente", () => {
    mostra(null);
    expect(screen.getByRole("button", { name: /Scegli un modello/ })).toBeInTheDocument();
    expect(screen.queryByText("modello non più disponibile")).toBeNull();
  });

  it("agente non raggiungibile: messaggio e nessuna opzione selezionabile", async () => {
    mostra("qwen", { modelli: null, raggiungibile: false });
    expect(screen.getByText("Agente non raggiungibile")).toBeInTheDocument();
    const pulsante = screen.getByRole("button");
    expect(pulsante).toBeDisabled();
    await userEvent.click(pulsante);
    expect(screen.queryAllByRole("option")).toHaveLength(0);
    // Senza elenco non sappiamo se il modello esista: nessun avviso "non più disponibile".
    expect(screen.queryByText("modello non più disponibile")).toBeNull();
  });

  it("agente raggiungibile ma elenco non ottenuto: spiega perché il pulsante è spento", () => {
    mostra("qwen", { modelli: null, raggiungibile: true });
    expect(screen.getByText("Elenco modelli non disponibile")).toBeInTheDocument();
    expect(screen.getByRole("button")).toBeDisabled();
    expect(screen.queryByText("Agente non raggiungibile")).toBeNull();
  });
});
