import type { Tema } from "../stato/preferenze";
import { Icona } from "./Icona";

interface Props {
  tema: Tema;
  onCambia: (t: Tema) => void;
  verticale?: boolean; // barra ridotta: i due pulsanti si impilano
}

// Due pulsanti a icona (sole = chiaro, luna = scuro). Il tema attivo si riconosce
// dal fondo pieno (CSS) e da aria-pressed, che lo dice anche agli screen reader.
export function SelettoreTema({ tema, onCambia, verticale }: Props) {
  return (
    <div className={verticale ? "selettore-tema verticale" : "selettore-tema"} role="group" aria-label="Tema">
      <button aria-label="Tema chiaro" aria-pressed={tema === "chiaro"} onClick={() => onCambia("chiaro")}>
        <Icona nome="sole" />
      </button>
      <button aria-label="Tema scuro" aria-pressed={tema === "scuro"} onClick={() => onCambia("scuro")}>
        <Icona nome="luna" />
      </button>
    </div>
  );
}
