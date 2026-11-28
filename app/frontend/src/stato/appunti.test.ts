import { afterEach, describe, expect, it, vi } from "vitest";
import { copiaTesto } from "./appunti";

// jsdom non ha né navigator.clipboard né document.execCommand: li mettiamo a mano test per test.
function impostaClipboard(valore: unknown) {
  Object.defineProperty(navigator, "clipboard", { value: valore, configurable: true });
}
function impostaExecCommand(valore: unknown) {
  Object.defineProperty(document, "execCommand", { value: valore, configurable: true, writable: true });
}

afterEach(() => {
  impostaClipboard(undefined);
  impostaExecCommand(undefined);
});

describe("copiaTesto", () => {
  it("usa navigator.clipboard.writeText quando c'è", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    const execCommand = vi.fn();
    impostaClipboard({ writeText });
    impostaExecCommand(execCommand);
    expect(await copiaTesto("**ciao**")).toBe(true);
    expect(writeText).toHaveBeenCalledWith("**ciao**");
    expect(execCommand).not.toHaveBeenCalled();
  });

  it("senza navigator.clipboard (contesto non sicuro) usa il ripiego con execCommand", async () => {
    let copiato = "";
    // Al momento della copia il testo deve stare selezionato in una textarea della pagina.
    const execCommand = vi.fn(() => {
      copiato = (document.activeElement as HTMLTextAreaElement).value;
      return true;
    });
    impostaExecCommand(execCommand);
    expect(await copiaTesto("riga 1\nriga 2")).toBe(true);
    expect(execCommand).toHaveBeenCalledWith("copy");
    expect(copiato).toBe("riga 1\nriga 2");
    // La textarea temporanea non resta nella pagina.
    expect(document.querySelector("textarea")).toBeNull();
  });

  it("il ripiego rimette il focus dove era", async () => {
    const pulsante = document.createElement("button");
    document.body.appendChild(pulsante);
    pulsante.focus();
    impostaExecCommand(vi.fn(() => true));
    await copiaTesto("x");
    expect(document.activeElement).toBe(pulsante);
    pulsante.remove();
  });

  it("errore di writeText → false", async () => {
    impostaClipboard({ writeText: vi.fn().mockRejectedValue(new Error("negato")) });
    expect(await copiaTesto("x")).toBe(false);
  });

  it("ripiego che non riesce → false", async () => {
    impostaExecCommand(vi.fn(() => false));
    expect(await copiaTesto("x")).toBe(false);
    expect(document.querySelector("textarea")).toBeNull();
  });

  it("nessun modo di copiare → false, senza eccezioni", async () => {
    expect(await copiaTesto("x")).toBe(false);
  });
});
