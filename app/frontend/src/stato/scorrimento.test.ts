import { describe, expect, it } from "vitest";
import { vicinoAlFondo } from "./scorrimento";

describe("vicinoAlFondo", () => {
  it("in fondo: vero", () => {
    expect(vicinoAlFondo({ scrollHeight: 1000, scrollTop: 600, clientHeight: 400 })).toBe(true);
  });
  it("entro la soglia di 80 px: vero", () => {
    expect(vicinoAlFondo({ scrollHeight: 1000, scrollTop: 520, clientHeight: 400 })).toBe(true);
  });
  it("oltre la soglia: falso", () => {
    expect(vicinoAlFondo({ scrollHeight: 1000, scrollTop: 400, clientHeight: 400 })).toBe(false);
  });
  it("contenuto più corto del contenitore: vero", () => {
    expect(vicinoAlFondo({ scrollHeight: 300, scrollTop: 0, clientHeight: 400 })).toBe(true);
  });
});
