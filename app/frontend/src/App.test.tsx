import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

// Il backend in questi test non c'è: le chiamate rispondono con elenchi vuoti.
// Interessa solo quando l'app SALVA le preferenze, non cosa mostra la chat.
vi.mock("./api/client", () => ({
  ErroreApi: class extends Error {},
  elencoConversazioni: vi.fn(() => Promise.resolve([])),
  elencoModelli: vi.fn(() => Promise.resolve([])),
  salute: vi.fn(() => Promise.resolve({ generazione_attiva: null, agente: "ok" })),
  creaConversazione: vi.fn(),
  eliminaConversazione: vi.fn(),
  inviaMessaggio: vi.fn(),
  leggiConversazione: vi.fn(),
  modificaConversazione: vi.fn(),
}));

afterEach(() => {
  localStorage.clear();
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
