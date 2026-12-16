import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
// Caratteri serviti dai pacchetti locali: nessuna richiesta a Google Fonts (l'app funziona offline).
// Figtree: tutto il testo dell'interfaccia e della chat, solo i pesi usati.
import "@fontsource/figtree/400.css";
import "@fontsource/figtree/500.css";
import "@fontsource/figtree/600.css";
import "@fontsource/figtree/700.css";
// Bricolage Grotesque, variabile in peso e larghezza: la «voce del timbro» (nome, pulsanti,
// titoli dei giorni), stretta al 75% e in maiuscolo. Il file wdth contiene anche l'asse del peso.
import "@fontsource-variable/bricolage-grotesque/wdth.css";
import "./stili.css";

createRoot(document.getElementById("radice")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
