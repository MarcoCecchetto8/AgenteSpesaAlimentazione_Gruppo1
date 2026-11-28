import { DOMANDE_ESEMPIO } from "../esempi";

interface Props {
  suScegli: (domanda: string) => void;
  disabilitato?: boolean; // spente insieme al campo: riempirlo non servirebbe a nulla
}

// Pillole sotto il saluto della chat vuota (UI-01): un click mette la domanda nel campo,
// non la invia, così si può ancora correggere prima di premere Invio.
// Un elenco (<ul>) con un nome: lo screen reader annuncia «Domande di esempio, 4 elementi».
export function DomandeEsempio({ suScegli, disabilitato = false }: Props) {
  return (
    <ul className="domande-esempio" aria-label="Domande di esempio">
      {DOMANDE_ESEMPIO.map((domanda) => (
        <li key={domanda}>
          <button type="button" disabled={disabilitato} onClick={() => suScegli(domanda)}>
            {domanda}
          </button>
        </li>
      ))}
    </ul>
  );
}
