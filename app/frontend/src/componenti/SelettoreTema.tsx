import type { Tema } from "../stato/preferenze";
import { Icona } from "./Icona";

interface Props {
  tema: Tema;
  onCambia: (t: Tema) => void;
  verticale?: boolean; // barra ridotta: i due pulsanti si impilano e resta solo l'icona
}

// Interruttore a due posizioni, «Chiaro» e «Scuro». Il tema attivo
// si riconosce dal fondo pieno (CSS) e da aria-pressed, che lo dice anche agli screen reader.
// Il nome per lo screen reader sta in aria-label e contiene la scritta visibile (chi comanda
// con la voce dice «chiaro»); la scritta è nascosta agli screen reader perché ripeterebbe il
// nome, e nella barra ridotta sparisce (CSS).
export function SelettoreTema({ tema, onCambia, verticale }: Props) {
  return (
    <div className={verticale ? "selettore-tema verticale" : "selettore-tema"} role="group" aria-label="Tema">
      <button aria-label="Tema chiaro" aria-pressed={tema === "chiaro"} onClick={() => onCambia("chiaro")}>
        <Icona nome="sole" />
        <span className="tema-scritta" aria-hidden="true">Chiaro</span>
      </button>
      <button aria-label="Tema scuro" aria-pressed={tema === "scuro"} onClick={() => onCambia("scuro")}>
        <Icona nome="luna" />
        <span className="tema-scritta" aria-hidden="true">Scuro</span>
      </button>
    </div>
  );
}
