import type { ReactNode } from "react";

export type NomeIcona =
  | "spunta"
  | "croce"
  | "cerchio" // passaggio atteso
  | "freccia-giu" // elenco aperto / menu a tendina
  | "freccia-destra" // elenco chiuso
  | "puntini" // menu della voce
  | "piu"
  | "matita" // rinomina
  | "cestino" // elimina
  | "invio" // freccia verso destra
  | "menu" // tre linee
  | "sole" // tema chiaro
  | "luna" // tema scuro
  | "pannello" // riquadro con colonna a sinistra: riduci/espandi la barra
  | "lente" // campo di ricerca
  | "copia" // due fogli sovrapposti: copia la risposta
  | "ferma"; // quadrato pieno: ferma la risposta in corso

// Perché SVG e non caratteri come ✓ ▾ ⋯: un carattere si disegna con il font del sistema,
// quindi cambia forma e spessore da un computer all'altro (e a volte diventa un'emoji).
// Un SVG è uguale ovunque, e tutte le icone hanno lo stesso tratto: 2px, estremi arrotondati.
// Il colore è currentColor: l'icona prende il colore del testo intorno.
const DISEGNI: Record<NomeIcona, ReactNode> = {
  spunta: <path d="M4.5 10.5l3.5 3.5 7.5-8" />,
  croce: <path d="M5.5 5.5l9 9M14.5 5.5l-9 9" />,
  cerchio: <circle cx="10" cy="10" r="5.5" />,
  "freccia-giu": <path d="M6 8l4 4 4-4" />,
  "freccia-destra": <path d="M8 6l4 4-4 4" />,
  // Cerchietti di raggio 1 con tratto 2: diventano pallini pieni di 4px.
  puntini: (
    <>
      <circle cx="4.5" cy="10" r="1" />
      <circle cx="10" cy="10" r="1" />
      <circle cx="15.5" cy="10" r="1" />
    </>
  ),
  piu: <path d="M10 4.5v11M4.5 10h11" />,
  matita: <path d="M13 4l3 3-8.5 8.5-4 1 1-4zM11.5 5.5l3 3" />,
  cestino: <path d="M4 6h12M8 6V4h4v2M5.5 6l.8 10h7.4l.8-10M8.5 9v4.5M11.5 9v4.5" />,
  // Invio: freccia verso destra, accanto alla scritta «Invia» (spec grafica v3 §4).
  invio: <path d="M4.5 10h11M11 5.5l4.5 4.5-4.5 4.5" />,
  menu: <path d="M3.5 5.5h13M3.5 10h13M3.5 14.5h13" />,
  // Sole: cerchio e otto raggi. Luna: mezzaluna (stessi disegni della bozza, scalati a 20x20).
  sole: (
    <>
      <circle cx="10" cy="10" r="3.5" />
      <path d="M10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.4 1.4M14.3 14.3l1.4 1.4M4.3 15.7l1.4-1.4M14.3 5.7l1.4-1.4" />
    </>
  ),
  luna: <path d="M16.5 12A7 7 0 0 1 8 3.5a7 7 0 1 0 8.5 8.5z" />,
  pannello: (
    <>
      <rect x="2.5" y="3.5" width="15" height="13" rx="2.5" />
      <path d="M7.5 3.5v13" />
    </>
  ),
  // Lente: cerchio e manico in diagonale (come nella bozza esempi-cerca-copia).
  lente: (
    <>
      <circle cx="9" cy="9" r="5.5" />
      <path d="M13 13l3.5 3.5" />
    </>
  ),
  // Copia: foglio davanti (quadrato) e bordo di quello dietro che spunta in alto a sinistra.
  copia: (
    <>
      <rect x="7" y="7" width="9" height="9" rx="2" />
      <path d="M13 7V5.5A1.5 1.5 0 0 0 11.5 4h-6A1.5 1.5 0 0 0 4 5.5v6A1.5 1.5 0 0 0 5.5 13H7" />
    </>
  ),
  // Ferma: il quadrato dei lettori multimediali, pieno (fill) perché si legga anche piccolo.
  ferma: <rect x="6" y="6" width="8" height="8" rx="1.5" fill="currentColor" />,
};

// Icona decorativa: aria-hidden la nasconde agli screen reader (il nome lo dà il pulsante
// con aria-label o il testo accanto) e focusable="false" evita che prenda il fuoco col Tab.
export function Icona({ nome }: { nome: NomeIcona }) {
  return (
    <svg
      className={`icona icona-${nome}`}
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {DISEGNI[nome]}
    </svg>
  );
}
