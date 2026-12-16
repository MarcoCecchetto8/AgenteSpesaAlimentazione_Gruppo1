import { act, fireEvent, render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Benvenuto } from "./Benvenuto";
import { CampoMessaggio } from "./CampoMessaggio";
import { dataDopoKirk, DURATA_DATA_MS, DURATA_FESTA_MS, festaDelSacchetto, Mascotte, mostraDataDopoKirk } from "./Mascotte";

describe("dataDopoKirk", () => {
  it("conta anni, mesi e giorni dal 10 settembre 2025", () => {
    expect(dataDopoKirk(new Date(2025, 8, 10))).toBe("0.0.0 D.K.");
    expect(dataDopoKirk(new Date(2026, 11, 15))).toBe("5.3.1 D.K.");
    // Giorno «in prestito» dal mese prima: dal 10/09 al 05/10 sono 25 giorni (settembre ne ha 30).
    expect(dataDopoKirk(new Date(2025, 9, 5))).toBe("25.0.0 D.K.");
    // Mese «in prestito» dall'anno: dal 10/09/2025 al 10/03/2026 sono 6 mesi.
    expect(dataDopoKirk(new Date(2026, 2, 10))).toBe("0.6.0 D.K.");
  });
});

afterEach(() => {
  vi.useRealTimers();
});

const svg = (container: HTMLElement) => container.querySelector("svg.mascotte") as SVGSVGElement;

describe("Mascotte", () => {
  it("in attesa mostra un prodotto per passaggio concluso, al massimo 5; negli altri stati nessuno", () => {
    const { container, rerender } = render(<Mascotte stato="attesa" pieni={3} />);
    expect(container.querySelectorAll(".prodotto")).toHaveLength(3);
    rerender(<Mascotte stato="ferma" pieni={3} />);
    expect(container.querySelectorAll(".prodotto")).toHaveLength(0);
  });

  it("festa del sacchetto: sacchetto pieno e occhi felici, poi torna com'era", () => {
    vi.useFakeTimers();
    const { container } = render(<Mascotte stato="saluta" />);
    act(() => festaDelSacchetto());
    expect(svg(container)).toHaveClass("mascotte-festa");
    expect(container.querySelectorAll(".prodotto")).toHaveLength(5);
    expect(container.querySelector(".occhi-felici")).not.toBeNull();
    act(() => { vi.advanceTimersByTime(DURATA_FESTA_MS); });
    expect(svg(container)).toHaveClass("mascotte-saluta");
    expect(container.querySelectorAll(".prodotto")).toHaveLength(0);
  });

  it("data «dopo Kirk»: al posto della faccia per qualche secondo, poi torna la faccia", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 11, 15, 12, 0));
    const { container } = render(<Mascotte stato="ferma" />);
    act(() => mostraDataDopoKirk());
    expect(container.querySelector(".data-dk")?.textContent).toBe("5.3.1D.K.");
    expect(container.querySelector(".occhi")).toBeNull();
    act(() => { vi.advanceTimersByTime(DURATA_DATA_MS); });
    expect(container.querySelector(".data-dk")).toBeNull();
    expect(container.querySelector(".occhi")).not.toBeNull();
  });

  it("la data «dopo Kirk» parte scrivendo il nome nel campo", () => {
    const data = vi.fn();
    window.addEventListener("data-dopo-kirk", data);
    const { getByRole } = render(<CampoMessaggio onInvia={() => {}} testo="" suCambiaTesto={() => {}} />);
    fireEvent.change(getByRole("textbox"), { target: { value: "Charlie  Kirk" } });
    expect(data).toHaveBeenCalledTimes(1);
    window.removeEventListener("data-dopo-kirk", data);
  });

  it("la festa parte scrivendo «sacchetto pieno» nel campo, anche con maiuscole e spazi", async () => {
    const festa = vi.fn();
    window.addEventListener("festa-del-sacchetto", festa);
    function Campo() {
      return <CampoMessaggio onInvia={() => {}} testo="" suCambiaTesto={() => {}} />;
    }
    const { getByRole } = render(<Campo />);
    fireEvent.change(getByRole("textbox"), { target: { value: "  Sacchetto   PIENO " } });
    expect(festa).toHaveBeenCalledTimes(1);
    fireEvent.change(getByRole("textbox"), { target: { value: "sacchetto" } });
    expect(festa).toHaveBeenCalledTimes(1);
    window.removeEventListener("festa-del-sacchetto", festa);
  });

  it("la festa parte con cinque clic di fila sul sacchetto del benvenuto", async () => {
    const festa = vi.fn();
    window.addEventListener("festa-del-sacchetto", festa);
    const { container } = render(<Benvenuto />);
    const sacchetto = container.querySelector(".benvenuto-mascotte") as HTMLElement;
    for (let i = 0; i < 4; i++) await userEvent.click(sacchetto);
    expect(festa).not.toHaveBeenCalled();
    await userEvent.click(sacchetto);
    expect(festa).toHaveBeenCalledTimes(1);
    window.removeEventListener("festa-del-sacchetto", festa);
  });
});
