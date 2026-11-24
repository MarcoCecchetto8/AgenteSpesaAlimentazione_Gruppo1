// Aggiunge a `expect` i controlli sul DOM (toBeInTheDocument, ...).
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Dopo ogni test toglie dal DOM i componenti disegnati: senza questo, un test
// si ritroverebbe in pagina anche quelli del test precedente.
afterEach(cleanup);
