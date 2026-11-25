import { useState } from "react";
import type { ModelloAgente } from "../api/tipi";
import { Icona } from "./Icona";

const TESTO_SENZA_STRUMENTI =
  "Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida.";
const TESTO_NON_CARICATO = "non in memoria: la prima risposta sarà più lenta";

interface Props {
  modelli: ModelloAgente[] | null; // null = elenco non ottenuto (agente giù)
  selezionato: string | null; // modello della conversazione (null = nessuno scelto)
  agenteRaggiungibile: boolean;
  disabilitato?: boolean; // per esempio mentre la conversazione sta generando
  onCambia: (modelloId: string) => void;
}

// Selettore del modello (ADR-004, design §9).
// Perché non un <select>: i modelli senza tool calling devono essere visibili ma
// non selezionabili, e al click/Invio/Spazio devono SPIEGARE perché. Un'<option>
// `disabled` non riceve né click né fuoco, quindi la spiegazione non potrebbe mai
// comparire. Usiamo una piccola lista fatta a mano con `aria-disabled="true"`:
// per gli screen reader l'opzione risulta disattivata, ma resta un elemento
// normale che prende il fuoco e i click, e noi decidiamo cosa farne.
export function SelettoreModello({ modelli, selezionato, agenteRaggiungibile, disabilitato = false, onCambia }: Props) {
  const [aperta, setAperta] = useState(false);
  // Il motivo mostrato dopo un tentativo su un modello disattivato.
  const [motivo, setMotivo] = useState<string | null>(null);

  // Senza elenco non sappiamo quali modelli esistano: niente lista e pulsante spento.
  // Se l'agente è irraggiungibile lo diciamo; se l'elenco è solo in arrivo, no.
  if (!agenteRaggiungibile || modelli === null) {
    return (
      <div className="selettore-modello">
        <button type="button" className="pillola" disabled>
          <span className="troncato">{selezionato ?? "Scegli un modello"}</span>
        </button>
        {!agenteRaggiungibile && <span className="avviso">Agente non raggiungibile</span>}
        {/* Agente vivo ma elenco non ottenuto (tipicamente LM Studio spento): senza
            questa nota il pulsante resterebbe spento senza spiegazione. */}
        {agenteRaggiungibile && modelli === null && <span className="avviso">Elenco modelli non disponibile</span>}
      </div>
    );
  }

  const corrente = modelli.find((m) => m.id === selezionato);
  // "Non più disponibile" ha senso solo con l'elenco in mano e un modello scelto.
  const assente = selezionato !== null && corrente === undefined;
  const etichetta = corrente?.nome ?? selezionato ?? "Scegli un modello";

  function chiudi() {
    setAperta(false);
    setMotivo(null);
  }

  function scegli(modello: ModelloAgente) {
    if (!modello.supporta_strumenti) {
      setMotivo(TESTO_SENZA_STRUMENTI); // spiega, ma NON cambia la selezione
      return;
    }
    onCambia(modello.id);
    chiudi();
  }

  return (
    // Esc chiude la lista da qualunque elemento interno (tastiera, requisito di accessibilità).
    <div className="selettore-modello" onKeyDown={(e) => e.key === "Escape" && chiudi()}>
      {/* Il testo sta in uno span .troncato: così il "…" taglia il nome lungo e la freccia resta visibile. */}
      <button
        type="button"
        className="pillola"
        aria-haspopup="listbox"
        aria-expanded={aperta}
        disabled={disabilitato}
        onClick={() => (aperta ? chiudi() : setAperta(true))}
      >
        <span className="troncato">{etichetta}</span>
        <Icona nome="freccia-giu" />
      </button>
      {assente && <span className="avviso">modello non più disponibile</span>}
      {/* Con la lista chiusa l'avviso "non in memoria" sta sotto il modello scelto;
          con la lista aperta sta accanto a ogni opzione (così non compare due volte). */}
      {!aperta && corrente !== undefined && !corrente.caricato && <span className="nota">{TESTO_NON_CARICATO}</span>}
      {aperta && (
        <ul role="listbox" aria-label="Modelli disponibili" className="elenco-modelli">
          {modelli.map((m) => (
            <li
              key={m.id}
              role="option"
              tabIndex={0} // raggiungibile con Tab, a differenza di un elemento `disabled`
              aria-selected={m.id === selezionato}
              aria-disabled={!m.supporta_strumenti}
              className={m.supporta_strumenti ? "opzione" : "opzione opzione-disattivata"}
              onClick={() => scegli(m)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault(); // lo Spazio altrimenti farebbe scorrere la pagina
                  scegli(m);
                }
              }}
            >
              {/* Il modello scelto ha spunta, grassetto e fondo farina: si riconosce anche dal proiettore.
                  Lo spazio della spunta c'è sempre, così i nomi restano allineati. */}
              <span className="opzione-segno">{m.id === selezionato && <Icona nome="spunta" />}</span>
              <span>
                {m.nome}
                {!m.caricato && <small> {TESTO_NON_CARICATO}</small>}
              </span>
            </li>
          ))}
        </ul>
      )}
      {motivo !== null && (
        <p role="status" className="avviso">
          {motivo}
        </p>
      )}
    </div>
  );
}
