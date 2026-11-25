import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
// Carattere Archivo servito dal pacchetto locale: nessuna richiesta a Google Fonts.
import "@fontsource/archivo/400.css";
import "@fontsource/archivo/500.css";
import "@fontsource/archivo/700.css";
import "@fontsource/archivo/900.css";
import "./stili.css";

createRoot(document.getElementById("radice")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
