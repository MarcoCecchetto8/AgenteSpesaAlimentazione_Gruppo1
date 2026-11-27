import { useState, type ReactNode } from "react";
import { Icona } from "./Icona";

interface Props {
  onInvia: (testo: string) => void;
  disabilitato?: boolean;
  motivo?: string; // perché è disabilitato (mostrato sopra il campo)
  inAttesa?: boolean; // mostra l'indicatore di attesa (UI-04)
  // Controlli mostrati a sinistra del pulsante di invio (la pillola del modello, spec §7).
  // ReactNode: il campo non sa cosa siano, li mette solo al loro posto.
  strumenti?: ReactNode;
}

// Campo di inserimento (UI-07): Invio invia, Maiusc+Invio va a capo.
// Una scheda con il testo in alto e, sotto a destra, gli strumenti e l'invio rotondo.
export function CampoMessaggio({ onInvia, disabilitato = false, motivo, inAttesa = false, strumenti }: Props) {
  const [testo, setTesto] = useState("");

  function invia() {
    const pulito = testo.trim();
    if (disabilitato || pulito === "") return;
    onInvia(pulito);
    setTesto("");
  }

  return (
    <div className="campo-messaggio">
      {inAttesa && (
        // La rotellina è solo decorazione: lo screen reader legge il testo dello status.
        <p className="attesa" role="status">
          <span className="spinner" aria-hidden="true" /> Elaborazione in corso…
        </p>
      )}
      {motivo !== undefined && <p className="motivo-disabilitato">{motivo}</p>}
      <div className="campo-scheda">
        <textarea
          value={testo}
          disabled={disabilitato}
          placeholder="Scrivi un messaggio…"
          rows={2}
          onChange={(e) => setTesto(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault(); // senza questo Invio aggiungerebbe un a capo
              invia();
            }
          }}
        />
        <div className="campo-azioni">
          {strumenti}
          {/* Pulsante a icona: il nome per screen reader sta in aria-label, la freccia è decorativa. */}
          <button type="button" className="pulsante-invia" onClick={invia} disabled={disabilitato} aria-label="Invia">
            <Icona nome="invio" />
          </button>
        </div>
      </div>
    </div>
  );
}
