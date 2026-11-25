import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { ModelloAgente } from "../api/tipi";
import { SelettoreModello } from "./SelettoreModello";
import { SelettoreRagionamento } from "./SelettoreRagionamento";

const TESTO_DISATTIVATO =
  "Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida.";

const MODELLI: ModelloAgente[] = [
  { id: "qwen", nome: "Qwen 3", caricato: true, supporta_strumenti: true, ragionamento: null },
  { id: "gemma", nome: "Gemma 2", caricato: true, supporta_strumenti: false, ragionamento: null },
  { id: "llama", nome: "Llama 3", caricato: false, supporta_strumenti: true, ragionamento: null },
];

function mostra(selezionato: string | null, modelli: ModelloAgente[] | null = MODELLI, raggiungibile = true) {
  const onCambia = vi.fn();
  render(
    <SelettoreModello
      modelli={modelli}
      selezionato={selezionato}
      agenteRaggiungibile={raggiungibile}
      onCambia={onCambia}
    />,
  );
  return onCambia;
}

// Apre la lista cliccando il pulsante che mostra il modello corrente.
async function apri() {
  await userEvent.click(screen.getByRole("button", { name: /Qwen 3|Scegli un modello/ }));
}

describe("SelettoreModello", () => {
  it("modello senza strumenti: aria-disabled, click mostra il motivo e non cambia", async () => {
    const onCambia = mostra("qwen");
    await apri();
    const opzione = screen.getByRole("option", { name: /Gemma 2/ });
    expect(opzione).toHaveAttribute("aria-disabled", "true");
    expect(screen.queryByText(TESTO_DISATTIVATO)).toBeNull();
    await userEvent.click(opzione);
    expect(screen.getByText(TESTO_DISATTIVATO)).toBeInTheDocument();
    expect(onCambia).not.toHaveBeenCalled();
  });

  it.each([["{Enter}"], [" "]])("da tastiera (%j) sull'opzione a fuoco: motivo, nessun cambio", async (tasto) => {
    const onCambia = mostra("qwen");
    await apri();
    const opzione = screen.getByRole("option", { name: /Gemma 2/ });
    opzione.focus();
    expect(opzione).toHaveFocus();
    await userEvent.keyboard(tasto);
    expect(screen.getByText(TESTO_DISATTIVATO)).toBeInTheDocument();
    expect(onCambia).not.toHaveBeenCalled();
  });

  it("modello supportato: chiama onCambia e chiude la lista", async () => {
    const onCambia = mostra("qwen");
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

  it("Esc chiude la lista", async () => {
    mostra("qwen");
    await apri();
    expect(screen.getByRole("listbox")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("listbox")).toBeNull();
  });

  it("modello non caricato: avvisa che la prima risposta sarà più lenta", async () => {
    mostra("llama");
    expect(screen.getByText("non in memoria: la prima risposta sarà più lenta")).toBeInTheDocument();
  });

  it("modello non caricato: l'avviso compare anche accanto all'opzione", async () => {
    mostra("qwen");
    await apri();
    expect(screen.getByText("non in memoria: la prima risposta sarà più lenta")).toBeInTheDocument();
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
    mostra("qwen", null, false);
    expect(screen.getByText("Agente non raggiungibile")).toBeInTheDocument();
    const pulsante = screen.getByRole("button");
    expect(pulsante).toBeDisabled();
    await userEvent.click(pulsante);
    expect(screen.queryAllByRole("option")).toHaveLength(0);
    // Senza elenco non sappiamo se il modello esista: nessun avviso "non più disponibile".
    expect(screen.queryByText("modello non più disponibile")).toBeNull();
  });

  it("agente raggiungibile ma elenco non ottenuto: spiega perché il pulsante è spento", () => {
    mostra("qwen", null, true);
    expect(screen.getByText("Elenco modelli non disponibile")).toBeInTheDocument();
    expect(screen.getByRole("button")).toBeDisabled();
    expect(screen.queryByText("Agente non raggiungibile")).toBeNull();
  });
});

describe("SelettoreRagionamento", () => {
  it("mostra spento/acceso ma invia off/on", async () => {
    const onCambia = vi.fn();
    render(
      <SelettoreRagionamento
        ragionamento={{ livelli: ["off", "on"], predefinito: "on" }}
        valore="on"
        onCambia={onCambia}
      />,
    );
    // Il testo è in italiano, il valore che parte verso l'agente resta quello del contratto.
    expect(screen.getByRole("option", { name: "spento" })).toHaveValue("off");
    await userEvent.selectOptions(screen.getByRole("combobox"), "spento");
    expect(onCambia).toHaveBeenCalledWith("off");
  });

  // Pillola gemella di quella del modello: la scritta "Ragionamento" sta dentro, ed è il nome del select.
  it("è una pillola con la scritta dentro e il select etichettato", () => {
    render(
      <SelettoreRagionamento ragionamento={{ livelli: ["off", "on"], predefinito: "on" }} valore="on" onCambia={() => {}} />,
    );
    const select = screen.getByRole("combobox", { name: /Ragionamento/ });
    const pillola = select.closest("label") as HTMLElement;
    expect(pillola).toHaveClass("pillola");
    expect(pillola.querySelector("svg.icona-freccia-giu")).not.toBeNull();
  });
});
