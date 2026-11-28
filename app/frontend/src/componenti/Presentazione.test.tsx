import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Presentazione, versioneIniziale } from "./Presentazione";

// Tempi finti: l'animazione dura secondi, il test deve restare istantaneo.
beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
  // jsdom non ha document.fonts: ogni test che lo simula lo toglie alla fine.
  delete (document as unknown as { fonts?: unknown }).fonts;
});

const radice = () => document.querySelector(".presentazione") as HTMLElement;
const avanza = (ms: number) => act(() => { vi.advanceTimersByTime(ms); });

describe("versioneIniziale", () => {
  it("lunga se non c'è nulla o il valore è strano, corta solo con «1»", () => {
    expect(versioneIniziale(null)).toBe("lunga");
    expect(versioneIniziale("1")).toBe("corta");
    expect(versioneIniziale("x")).toBe("lunga");
  });
});

describe("Presentazione", () => {
  it("senza document.fonts parte subito", () => {
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={() => {}} />);
    expect(radice()).toHaveAttribute("data-stato", "in-corso");
  });

  it("la lunga chiama suFine dopo 4500 ms, non prima", () => {
    const suFine = vi.fn();
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={suFine} />);
    avanza(4499);
    expect(suFine).not.toHaveBeenCalled();
    avanza(1);
    expect(suFine).toHaveBeenCalledTimes(1);
  });

  it("la breve chiama suFine dopo 1300 ms", () => {
    const suFine = vi.fn();
    render(<Presentazione versione="corta" movimentoRidotto={false} suFine={suFine} />);
    avanza(1299);
    expect(suFine).not.toHaveBeenCalled();
    avanza(1);
    expect(suFine).toHaveBeenCalledTimes(1);
  });

  it("movimento ridotto: dura 1300 ms anche se lunga, e ha la classe ridotto", () => {
    const suFine = vi.fn();
    render(<Presentazione versione="lunga" movimentoRidotto suFine={suFine} />);
    expect(radice()).toHaveClass("ridotto");
    avanza(1300);
    expect(suFine).toHaveBeenCalledTimes(1);
  });

  it("Esc chiude: data-stato chiusa, poi suFine dopo 200 ms", () => {
    const suFine = vi.fn();
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={suFine} />);
    act(() => { window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" })); });
    expect(radice()).toHaveAttribute("data-stato", "chiusa");
    avanza(199);
    expect(suFine).not.toHaveBeenCalled();
    avanza(1);
    expect(suFine).toHaveBeenCalledTimes(1);
    avanza(5000);
    expect(suFine).toHaveBeenCalledTimes(1);
  });

  it("Esc non arriva ai listener a bolla della finestra (non chiude il pannello del telefono)", () => {
    const altro = vi.fn();
    window.addEventListener("keydown", altro);
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={() => {}} />);
    act(() => { window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" })); });
    expect(radice()).toHaveAttribute("data-stato", "chiusa");
    expect(altro).not.toHaveBeenCalled();
    window.removeEventListener("keydown", altro);
  });

  it("click sullo strato chiude", () => {
    const suFine = vi.fn();
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={suFine} />);
    fireEvent.click(radice());
    expect(radice()).toHaveAttribute("data-stato", "chiusa");
    avanza(200);
    expect(suFine).toHaveBeenCalledTimes(1);
    avanza(5000);
    expect(suFine).toHaveBeenCalledTimes(1);
  });

  it("caratteri lenti: con document.fonts.load che non si risolve mai, parte dopo 800 ms", () => {
    Object.defineProperty(document, "fonts", { configurable: true, value: { load: () => new Promise(() => {}) } });
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={() => {}} />);
    expect(radice()).toHaveAttribute("data-stato", "attesa");
    avanza(799);
    expect(radice()).toHaveAttribute("data-stato", "attesa");
    avanza(1);
    expect(radice()).toHaveAttribute("data-stato", "in-corso");
  });

  it("smontato prima della fine: suFine non viene chiamato", () => {
    const suFine = vi.fn();
    const { unmount } = render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={suFine} />);
    avanza(1000);
    unmount();
    avanza(10000);
    expect(suFine).not.toHaveBeenCalled();
  });

  it("le lettere sono 19 tspan con --i da 0 a 18", () => {
    render(<Presentazione versione="lunga" movimentoRidotto={false} suFine={() => {}} />);
    const lettere = document.querySelectorAll(".resto tspan");
    expect(lettere).toHaveLength(19);
    lettere.forEach((t, i) => expect((t as SVGElement).style.getPropertyValue("--i")).toBe(String(i)));
    expect(lettere[9].textContent).toBe("\u00a0"); // lo spazio è indivisibile
    expect(screen.queryByRole("button")).toBeNull();
  });
});
