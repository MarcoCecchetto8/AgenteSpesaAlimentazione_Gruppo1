import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { DURATA_MS } from "./componenti/Presentazione";

// Il backend in questi test non c'è: le chiamate rispondono con elenchi vuoti.
// Interessa solo quando l'app SALVA le preferenze, non cosa mostra la chat.
vi.mock("./api/client", () => ({
  ErroreApi: class extends Error {},
  elencoConversazioni: vi.fn(() => Promise.resolve([])),
  elencoModelli: vi.fn(() => Promise.resolve([])),
  salute: vi.fn(() =>
    Promise.resolve({ generazione_attiva: null, agente: "ok", embedding: "ok", modello_embedding: "text-embedding-bge-m3" }),
  ),
  creaConversazione: vi.fn(),
  eliminaConversazione: vi.fn(),
  inviaMessaggio: vi.fn(),
  leggiConversazione: vi.fn(),
  modificaConversazione: vi.fn(),
}));

afterEach(() => {
  localStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("App: preferenze salvate solo per scelta dell'utente", () => {
  it("al primo avvio imposta il tema su <html> ma non salva né tema né barra", async () => {
    render(<App />);
    await screen.findByText("Scegli una conversazione o creane una nuova.");
    expect(document.documentElement.dataset.tema).toBe("chiaro");
    // Niente di salvato: alla prossima visita l'app seguirà ancora il tema del sistema.
    expect(localStorage.getItem("tema")).toBeNull();
    expect(localStorage.getItem("barra-ridotta")).toBeNull();
  });

  it("il clic su «Tema scuro» cambia il tema e lo salva", async () => {
    render(<App />);
    await userEvent.click(screen.getByRole("button", { name: "Tema scuro" }));
    expect(document.documentElement.dataset.tema).toBe("scuro");
    expect(localStorage.getItem("tema")).toBe("scuro");
  });

  it("il clic su «Riduci la barra» salva la barra ridotta", async () => {
    render(<App />);
    await userEvent.click(screen.getByRole("button", { name: "Riduci la barra" }));
    expect(localStorage.getItem("barra-ridotta")).toBe("1");
    // E il clic opposto salva "0".
    await userEvent.click(screen.getByRole("button", { name: "Espandi la barra" }));
    expect(localStorage.getItem("barra-ridotta")).toBe("0");
  });
});

describe("App: presentazione", () => {
  const strato = () => document.querySelector(".presentazione");

  it("prima apertura: strato con data-versione lunga e chiave salvata", () => {
    render(<App />);
    expect(strato()).toHaveAttribute("data-versione", "lunga");
    expect(localStorage.getItem("presentazione-vista")).toBe("1");
  });

  it("apertura successiva (chiave \"1\"): versione corta", () => {
    localStorage.setItem("presentazione-vista", "1");
    render(<App />);
    expect(strato()).toHaveAttribute("data-versione", "corta");
  });

  it("il clic sul nome fa ripartire la lunga da capo", () => {
    vi.useFakeTimers();
    const avanza = (ms: number) => act(() => { vi.advanceTimersByTime(ms); });
    render(<App />); // prima apertura: lunga, 4500 ms
    avanza(3000);
    fireEvent.click(screen.getByRole("button", { name: "Assistente culinario" }));
    // Senza il rimontaggio (key) il vecchio timer scadrebbe a 4500 ms dall'inizio, cioè 1500 ms dopo il clic.
    avanza(3000);
    expect(strato()).not.toBeNull();
    avanza(DURATA_MS.lunga - 3000);
    expect(strato()).toBeNull();
  });

  it("localStorage che lancia: lunga e nessun errore", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error();
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error();
    });
    render(<App />);
    expect(strato()).toHaveAttribute("data-versione", "lunga");
  });

  it("movimento ridotto alla prima apertura: classe ridotto e chiave salvata", () => {
    vi.stubGlobal("matchMedia", (query: string) => ({
      matches: query.includes("prefers-reduced-motion"),
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
    }));
    render(<App />);
    expect(strato()).toHaveClass("ridotto");
    expect(localStorage.getItem("presentazione-vista")).toBe("1");
  });

  it("dopo DURATA_MS.corta lo strato sparisce", () => {
    vi.useFakeTimers();
    localStorage.setItem("presentazione-vista", "1");
    render(<App />);
    expect(strato()).not.toBeNull();
    act(() => {
      vi.advanceTimersByTime(DURATA_MS.corta);
    });
    expect(strato()).toBeNull();
  });
});
