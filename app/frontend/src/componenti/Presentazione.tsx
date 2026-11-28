import { useEffect, useRef, useState } from "react";

export type VersionePresentazione = "lunga" | "corta";

// Questi valori sono gli stessi delle durate in stili.css (sezione «Presentazione»):
// se ne cambi uno, cambia anche l'altro.
export const DURATA_MS: Record<VersionePresentazione, number> = { lunga: 4500, corta: 1300 };
export const CHIUSURA_MS = 200;        // dissolvenza della chiusura anticipata (click o Esc)
export const ATTESA_CARATTERI_MS = 800; // oltre questo tempo si parte anche senza i caratteri

const NOME = "ssistente culinario"; // la «A» è disegnata a parte, in grande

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
    Promise.all([
      document.fonts.load('1em "IM Fell French Canon"'),
      document.fonts.load('500 1em "EB Garamond"'),
    ]).then(parti, parti);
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
        <svg viewBox="0 0 640 260">
          <text className="lettera" x="20" y="200">A</text>
          <text className="resto" x="154" y="200">
            {NOME.split("").map((c, i) => (
              <tspan key={i} style={{ "--i": i } as React.CSSProperties}>{c === " " ? "\u00a0" : c}</tspan>
            ))}
          </text>
          <path className="svolazzo" d="M175 222 C 260 238, 380 214, 470 226 S 590 236, 615 212 c 8 -8 -4 -16 -10 -8" />
        </svg>
      </div>
    </div>
  );
}
