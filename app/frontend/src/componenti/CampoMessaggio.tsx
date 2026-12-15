import type { ReactNode, Ref } from "react";
import { Icona } from "./Icona";
import { festaDelSacchetto, Mascotte, mostraDataDopoKirk } from "./Mascotte";

// Easter egg: scrivere questa frase nel campo (senza inviarla) fa partire la festa del sacchetto.
const FRASE_FESTA = "sacchetto pieno";
// Scrivere questo nome mostra la data «dopo Kirk» al posto della faccia della mascotte (spec grafica v3 §5).
const FRASE_DATA_DK = "charlie kirk";

interface Props {
  // Campo controllato: il testo lo tiene VistaChat, così le domande di esempio possono riempirlo.
  testo: string;
  suCambiaTesto: (testo: string) => void;
  // Riferimento al <textarea>: serve a VistaChat per dargli il focus e spostare il cursore.
  campoRef?: Ref<HTMLTextAreaElement>;
  onInvia: (testo: string) => void;
  disabilitato?: boolean;
  motivo?: string; // perché è disabilitato (mostrato sopra il campo)
  inAttesa?: boolean; // mostra l'indicatore di attesa (UI-04)
  passiFatti?: number; // passaggi già conclusi della risposta in corso: riempiono il sacchetto
  // Controlli mostrati a sinistra del pulsante di invio (la pillola del modello, spec §7).
  // ReactNode: il campo non sa cosa siano, li mette solo al loro posto.
  strumenti?: ReactNode;
  // Se c'è, durante l'attesa il pulsante rotondo diventa «Ferma» e chiama questa funzione.
  onFerma?: () => void;
}

// Campo di inserimento (UI-07): Invio invia, Maiusc+Invio va a capo.
// Un riquadro con il testo in alto e, sotto a destra, gli strumenti e il pulsante «Invia».
export function CampoMessaggio({
  testo, suCambiaTesto, campoRef, onInvia, disabilitato = false, motivo, inAttesa = false, passiFatti = 0, strumenti, onFerma,
}: Props) {
  // Risposta in corso e qualcuno sa fermarla: al posto di «Invia» compare «Ferma».
  const mostraFerma = inAttesa && onFerma !== undefined;

  function invia() {
    const pulito = testo.trim();
    if (disabilitato || pulito === "") return;
    onInvia(pulito);
    suCambiaTesto("");
  }

  return (
    <div className="campo-messaggio">
      {inAttesa && (
        // Il sacchetto è solo decorazione (aria-hidden): lo screen reader legge il testo dello status.
        // Si riempie di un prodotto per ogni passaggio concluso (spec grafica v3 §5).
        <p className="attesa" role="status">
          <Mascotte stato="attesa" pieni={passiFatti} /> Sto preparando la risposta…
        </p>
      )}
      {motivo !== undefined && <p className="motivo-disabilitato">{motivo}</p>}
      <div className="campo-scheda">
        <textarea
          ref={campoRef}
          value={testo}
          disabled={disabilitato}
          placeholder="Scrivi cosa ti serve per la spesa…"
          rows={2}
          onChange={(e) => {
            suCambiaTesto(e.target.value);
            // Maiuscole e spazi in più non contano: «Sacchetto  pieno» vale come «sacchetto pieno».
            const frase = e.target.value.trim().toLowerCase().replace(/\s+/g, " ");
            if (frase === FRASE_FESTA) festaDelSacchetto();
            if (frase === FRASE_DATA_DK) mostraDataDopoKirk();
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault(); // senza questo Invio aggiungerebbe un a capo
              invia();
            }
          }}
        />
        <div className="campo-azioni">
          {strumenti}
          {/* Pulsante con scritta e icona (l'icona è decorativa). Durante la risposta lo stesso
              posto ospita «Ferma», sempre attivo anche se il campo è spento: è l'unico modo per
              fermare un messaggio inviato per sbaglio. Il nome completo per lo screen reader sta
              in aria-label («Ferma la risposta» è più chiaro della sola scritta «Ferma»). */}
          {mostraFerma ? (
            <button type="button" className="pulsante-invia pulsante-ferma" onClick={onFerma} aria-label="Ferma la risposta" title="Ferma la risposta">
              <Icona nome="ferma" />
              <span>Ferma</span>
            </button>
          ) : (
            <button type="button" className="pulsante-invia" onClick={invia} disabled={disabilitato} aria-label="Invia">
              <span>Invia</span>
              <Icona nome="invio" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
