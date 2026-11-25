import { useState } from "react";
import { Icona } from "./Icona";

interface Props {
  onInvia: (testo: string) => void;
  disabilitato?: boolean;
  motivo?: string; // perché è disabilitato (mostrato sopra il campo)
  inAttesa?: boolean; // mostra l'indicatore di attesa (UI-04)
}

// Campo di inserimento (UI-07): Invio invia, Maiusc+Invio va a capo.
export function CampoMessaggio({ onInvia, disabilitato = false, motivo, inAttesa = false }: Props) {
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
      <div className="campo-riga">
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
        {/* Pulsante a icona: il nome per screen reader sta in aria-label, la freccia è decorativa. */}
        <button onClick={invia} disabled={disabilitato} aria-label="Invia">
          <Icona nome="invio" />
        </button>
      </div>
    </div>
  );
}
