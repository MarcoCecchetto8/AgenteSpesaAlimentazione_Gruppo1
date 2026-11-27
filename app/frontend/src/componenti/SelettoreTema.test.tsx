import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { SelettoreTema } from "./SelettoreTema";

describe("SelettoreTema", () => {
  it("il pulsante del tema attivo ha aria-pressed true, l'altro false", () => {
    render(<SelettoreTema tema="scuro" onCambia={() => {}} />);
    expect(screen.getByRole("button", { name: "Tema scuro" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Tema chiaro" })).toHaveAttribute("aria-pressed", "false");
  });
  it("il clic su «Tema chiaro» chiama onCambia('chiaro')", async () => {
    const onCambia = vi.fn();
    render(<SelettoreTema tema="scuro" onCambia={onCambia} />);
    await userEvent.click(screen.getByRole("button", { name: "Tema chiaro" }));
    expect(onCambia).toHaveBeenCalledWith("chiaro");
  });
  it("con verticale il contenitore ha la classe verticale", () => {
    render(<SelettoreTema tema="chiaro" onCambia={() => {}} verticale />);
    expect(screen.getByRole("group", { name: "Tema" })).toHaveClass("verticale");
  });
});
