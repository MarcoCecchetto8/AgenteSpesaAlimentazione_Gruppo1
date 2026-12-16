import { useEffect, useRef, useState } from "react";
import { Mascotte } from "./Mascotte";

export type VersionePresentazione = "lunga" | "corta";

// Questi valori sono gli stessi delle durate in stili.css (sezione «Presentazione»):
// se ne cambi uno, cambia anche l'altro.
export const DURATA_MS: Record<VersionePresentazione, number> = { lunga: 4500, corta: 1300 };
export const CHIUSURA_MS = 200;        // dissolvenza della chiusura anticipata (click o Esc)
export const ATTESA_CARATTERI_MS = 800; // oltre questo tempo si parte anche senza i caratteri

const NOME = "ssistente culinario"; // la «A» è timbrata a parte, per prima

// Linea a zig-zag sotto il nome, come il bordo tagliato del sacchetto: 32 denti da 12,5 px tra
// x 120 e x 520. pathLength="1" (nel JSX) permette al CSS di «disegnarla» con stroke-dashoffset.
const ZIGZAG = "M120 104 " + Array.from({ length: 32 }, (_, i) => `L${120 + (i + 1) * 12.5} ${i % 2 === 0 ? 96 : 104}`).join(" ");

// La prima volta si vede la versione lunga; dalle volte successive la breve.
export function versioneIniziale(vista: string | null): VersionePresentazione {
  return vista === "1" ? "corta" : "lunga";
}

interface Props {
  versione: VersionePresentazione;
  movimentoRidotto: boolean;
  suFine: () => void;
}

type Fase = "attesa" | "in-corso" | "chiusa";

export function Presentazione({ versione, movimentoRidotto, suFine }: Props) {
  const [fase, setFase] = useState<Fase>("attesa");
  const finito = useRef(false);
  const timerChiusura = useRef<number | undefined>(undefined);

  // suFine al massimo una volta, anche se Esc e timer si incrociano.
  const finisci = () => {
    if (finito.current) return;
    finito.current = true;
    suFine();
  };

  // Effetto 1: aspetta i caratteri, ma mai più di 800 ms, altrimenti con la rete
  // lenta lo strato resterebbe vuoto. Senza document.fonts (jsdom) si parte subito.
  useEffect(() => {
    let attivo = true; // dopo lo smontaggio non si aggiorna più lo stato
    const parti = () => { if (attivo) setFase((f) => (f === "attesa" ? "in-corso" : f)); };
    if (!document.fonts) {
      parti();
      return;
    }
    const timer = window.setTimeout(parti, ATTESA_CARATTERI_MS);
    document.fonts.load('800 1em "Bricolage Grotesque Variable"').then(parti, parti);
    return () => { attivo = false; window.clearTimeout(timer); };
  }, []);

  // Effetto 2: a animazione partita, un timer per la fine e Esc per chiudere prima.
  useEffect(() => {
    if (fase !== "in-corso") return;
    const durata = movimentoRidotto ? DURATA_MS.corta : DURATA_MS[versione];
    const timer = window.setTimeout(finisci, durata);
    // Fase di cattura sulla finestra: gira prima del listener (a bolla) con cui il pannello del telefono
    // si chiude con Esc. stopPropagation evita che Esc chiuda anche il pannello dietro la presentazione.
    const suTasto = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      chiudi();
    };
    window.addEventListener("keydown", suTasto, true);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("keydown", suTasto, true);
    };
    // finisci e chiudi usano solo ref e props stabili per la vita del componente
  }, [fase, versione, movimentoRidotto]);

  // Se il componente sparisce durante la chiusura, il suo timer non deve restare acceso.
  useEffect(() => () => window.clearTimeout(timerChiusura.current), []);

  // Chiusura anticipata: dissolvenza breve, poi suFine. Il timer principale viene
  // annullato dal cleanup dell'effetto 2 appena la fase diventa «chiusa».
  function chiudi() {
    if (finito.current || timerChiusura.current !== undefined) return;
    setFase("chiusa");
    timerChiusura.current = window.setTimeout(finisci, CHIUSURA_MS);
  }

  return (
    <div
      className={movimentoRidotto ? "presentazione ridotto" : "presentazione"}
      aria-hidden="true"
      data-versione={versione}
      data-stato={fase}
      onClick={chiudi}
    >
      <div className="presentazione-scena">
        {/* Il sacchetto cade sul banco (CSS), poi il nome viene timbrato lettera per lettera. */}
        <div className="presentazione-mascotte">
          <Mascotte stato="saluta" />
        </div>
        <svg viewBox="0 0 640 120">
          {/* Un solo <text> centrato: la \u00abA\u00bb e il resto del nome sono tspan in fila, cos\u00ec il nome
              resta centrato qualunque sia la larghezza delle lettere. */}
          <text x="320" y="72" textAnchor="middle">
            <tspan className="lettera">A</tspan>
            <tspan className="resto">
              {NOME.split("").map((c, i) => (
                <tspan key={i} style={{ "--i": i } as React.CSSProperties}>{c === " " ? "\u00a0" : c}</tspan>
              ))}
            </tspan>
          </text>
          <path className="svolazzo" d={ZIGZAG} pathLength={1} />
        </svg>
      </div>
    </div>
  );
}
