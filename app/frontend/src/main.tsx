import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
// Carattere Archivo servito dal pacchetto locale: nessuna richiesta a Google Fonts.
import "@fontsource/archivo/400.css";
import "@fontsource/archivo/500.css";
import "@fontsource/archivo/700.css";
import "@fontsource/archivo/900.css";
// Titoli (EB Garamond) e benvenuto (IM Fell): anch'essi locali, solo i pesi usati.
import "@fontsource/eb-garamond/500.css";
import "@fontsource/eb-garamond/600.css";
import "@fontsource/im-fell-english/400.css";
import "@fontsource/im-fell-french-canon/400.css";
import "./stili.css";

createRoot(document.getElementById("radice")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
