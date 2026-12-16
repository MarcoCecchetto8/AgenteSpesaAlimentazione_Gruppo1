import { useRef } from "react";
import { festaDelSacchetto, Mascotte } from "./Mascotte";

// Easter egg: cinque clic sul sacchetto, ciascuno entro 1,5 s dal precedente, fanno partire
// la festa del sacchetto (vedi festaDelSacchetto in Mascotte.tsx).
const CLIC_PER_LA_FESTA = 5;
const PAUSA_MASSIMA_MS = 1500;

// Saluto della chat vuota (spec grafica v3 §6): il sacchetto saluta, sotto una domanda e
// una riga che dice cosa si può chiedere. Le domande di esempio arrivano subito dopo (VistaChat).
export function Benvenuto() {
  const clic = useRef({ quanti: 0, ultimo: 0 });
  function contaClic() {
    const adesso = Date.now();
    const c = clic.current;
    c.quanti = adesso - c.ultimo <= PAUSA_MASSIMA_MS ? c.quanti + 1 : 1;
    c.ultimo = adesso;
    if (c.quanti >= CLIC_PER_LA_FESTA) {
      c.quanti = 0;
      festaDelSacchetto();
    }
  }

  return (
    <div className="benvenuto">
      {/* Il clic sta su un contenitore: la mascotte resta un disegno decorativo (aria-hidden). */}
      <span className="benvenuto-mascotte" onClick={contaClic}>
        <Mascotte stato="saluta" />
      </span>
      <h2>Cosa mettiamo nel sacchetto?</h2>
      <p>Chiedimi di un prodotto confezionato, di un allergene o di quanto spesso mangiare un alimento.</p>
    </div>
  );
}
