import type { RagionamentoModello } from "../api/tipi";
import { etichettaLivello } from "../stato/formato";
import { Icona } from "./Icona";

interface Props {
  ragionamento: RagionamentoModello | null; // null: il modello non ragiona
  valore: string | null; // livello della conversazione
  disabilitato?: boolean;
  onCambia: (livello: string) => void;
}

// Livello di ragionamento (ADR-004). Qui basta un <select> nativo: tutte le
// opzioni sono valide, quindi non serve spiegare nessun "disattivato".
// Il testo mostrato è in italiano (spento/acceso), il `value` resta quello del contratto (off/on).
// Aspetto: pillola gemella di quella del modello. La scritta "Ragionamento" sta dentro la pillola
// e, essendo nel <label>, è anche il nome del select per gli screen reader. Il select perde la
// grafica del browser (appearance: none nel CSS) e la freccia è la stessa icona SVG del modello.
export function SelettoreRagionamento({ ragionamento, valore, disabilitato = false, onCambia }: Props) {
  if (ragionamento === null) return null; // il controllo non compare per i modelli che non ragionano
  // Se la conversazione non ha ancora un livello (o non è valido per questo modello) si mostra il predefinito.
  const mostrato = valore !== null && ragionamento.livelli.includes(valore) ? valore : ragionamento.predefinito;
  return (
    <label className="pillola selettore-ragionamento">
      <span className="pillola-nome">Ragionamento</span>
      <select value={mostrato} disabled={disabilitato} onChange={(e) => onCambia(e.target.value)}>
        {ragionamento.livelli.map((l) => (
          <option key={l} value={l}>
            {etichettaLivello(l)}
          </option>
        ))}
      </select>
      <Icona nome="freccia-giu" />
    </label>
  );
}
