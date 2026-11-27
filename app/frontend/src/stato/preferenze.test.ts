import { afterEach, describe, expect, it, vi } from "vitest";
import { leggiPreferenza, salvaPreferenza, temaIniziale } from "./preferenze";

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear(); // i test non devono lasciarsi dietro valori salvati
});

describe("temaIniziale", () => {
  it("usa il tema salvato, se valido", () => {
    expect(temaIniziale("scuro", false)).toBe("scuro");
    expect(temaIniziale("chiaro", true)).toBe("chiaro");
  });
  it("senza tema salvato segue il sistema", () => {
    expect(temaIniziale(null, true)).toBe("scuro");
    expect(temaIniziale(null, false)).toBe("chiaro");
  });
  it("un valore salvato strano non conta: chiaro se il sistema è chiaro", () => {
    expect(temaIniziale("boh", false)).toBe("chiaro");
  });
});

describe("leggiPreferenza e salvaPreferenza", () => {
  it("leggiPreferenza restituisce null se localStorage lancia", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("bloccato");
    });
    expect(leggiPreferenza("tema")).toBeNull();
  });
  it("salvaPreferenza non lancia se localStorage lancia", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("bloccato");
    });
    expect(() => salvaPreferenza("tema", "scuro")).not.toThrow();
  });
  it("salva e rilegge un valore", () => {
    salvaPreferenza("tema", "scuro");
    expect(leggiPreferenza("tema")).toBe("scuro");
  });
});
