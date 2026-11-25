import { useEffect, useRef, useState } from "react";
import { argomentoPrincipale, formattaDurata, jsonLeggibile, rigaRiassunto } from "../stato/formato";
import type { PassaggioVista } from "../stato/messaggi";
import { Icona } from "./Icona";

interface Props {
  passaggi: PassaggioVista[];
  inCorso: boolean; // la risposta è ancora in generazione
  inErrore: boolean; // la risposta è finita con un errore
}

function etichetta(p: PassaggioVista): string {
  switch (p.tipo) {
    case "caricamento_modello":
      return "Caricamento modello";
    case "lettura_prompt":
      return "Lettura domanda";
    case "ragionamento":
      return "Ragionamento";
    case "scrittura":
      return "Scrittura risposta";
    case "strumento": {
      const arg = argomentoPrincipale(p.argomenti_json);
      return `${p.strumento_nome ?? "strumento"}${arg !== null ? ` · «${arg}»` : ""}`;
    }
  }
}

// Cronometro del passaggio in corso: si ridisegna 5 volte al secondo.
// inizio_ms è l'istante di inizio (ms epoch) preso dall'orologio dell'agente: se
// l'orologio è un po' avanti rispetto al browser la differenza sarebbe negativa,
// quindi la portiamo a 0.
function Cronometro({ inizioMs }: { inizioMs: number }) {
  const [adesso, setAdesso] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setAdesso(Date.now()), 200);
    return () => clearInterval(timer); // niente timer orfani quando il passaggio finisce
  }, []);
  return <small className="cronometro"> {formattaDurata(Math.max(0, adesso - inizioMs))}</small>;
}

// Lista dei passaggi (ADR-006): aperta durante la generazione e in caso di errore,
// chiusa (solo la riga riassuntiva) a risposta completata.
export function ListaPassaggi({ passaggi, inCorso, inErrore }: Props) {
  // Scelte dell'utente con un click; finché non clicca valgono i valori automatici.
  const [listaAperta, setListaAperta] = useState<boolean | null>(null);
  const [righe, setRighe] = useState<Record<string, boolean>>({});

  if (passaggi.length === 0) return null;
  const aperta = listaAperta ?? (inCorso || inErrore);

  return (
    <div className={`lista-passaggi${inCorso ? " in-corso" : ""}`}>
      {/* aria-expanded dice agli screen reader se l'elenco è aperto; l'icona a sinistra è solo
          decorativa e mostra lo stato a chi vede: rotellina mentre si genera, croce se è finita
          male, cerchio con la spunta solo a risposta completata. */}
      <button className="riassunto" aria-expanded={aperta} onClick={() => setListaAperta(!aperta)}>
        {inCorso ? (
          <span className="spinner" aria-hidden="true" />
        ) : inErrore ? (
          <span className="errore-riassunto">
            <Icona nome="croce" />
          </span>
        ) : (
          <span className="spunta">
            <Icona nome="spunta" />
          </span>
        )}
        <span>{rigaRiassunto(passaggi)}</span>
        <Icona nome={aperta ? "freccia-giu" : "freccia-destra"} />
      </button>
      {aperta && (
        <ul>
          {passaggi.map((p) => {
            const espansa = righe[p.id] ?? p.espanso;
            return (
              <li key={p.id} className={`passaggio passaggio-${p.stato}`}>
                <button onClick={() => setRighe({ ...righe, [p.id]: !espansa })}>
                  {p.stato === "in_corso" ? (
                    <span className="spinner" role="img" aria-label="in corso" />
                  ) : (
                    <Icona nome={p.stato === "ok" ? "spunta" : "croce"} />
                  )}
                  <span>{etichetta(p)}</span>
                  {p.stato === "in_corso" ? (
                    <Cronometro inizioMs={p.inizio_ms} />
                  ) : (
                    p.durata_ms !== null && <small> {formattaDurata(p.durata_ms)}</small>
                  )}
                </button>
                {espansa && <DettaglioPassaggio passaggio={p} />}
              </li>
            );
          })}
          {/* Solo da vedere (non fa parte dei passaggi, quindi non entra nei conteggi):
              "Scrittura risposta" è atteso, in grigio, finché non inizia. */}
          {inCorso && !passaggi.some((p) => p.tipo === "scrittura") && (
            <li className="passaggio passaggio-atteso">
              <Icona nome="cerchio" />
              <span>Scrittura risposta</span>
            </li>
          )}
        </ul>
      )}
    </div>
  );
}

function DettaglioPassaggio({ passaggio: p }: { passaggio: PassaggioVista }) {
  const riquadro = useRef<HTMLPreElement>(null);

  // Mentre il ragionamento arriva, il riquadro scorre in fondo per mostrare l'ultimo testo.
  useEffect(() => {
    if (riquadro.current) riquadro.current.scrollTop = riquadro.current.scrollHeight;
  }, [p.testo]);

  if (p.tipo === "strumento") {
    return (
      <div className="dettaglio">
        <strong>Argomenti</strong>
        <pre>{jsonLeggibile(p.argomenti_json)}</pre>
        <strong>Esito</strong>
        <pre>{p.esito_json === null ? "(nessun esito)" : jsonLeggibile(p.esito_json)}</pre>
        {p.durata_ms !== null && <small>Durata: {p.durata_ms} ms</small>}
      </div>
    );
  }
  return (
    <div className="dettaglio">
      <pre ref={riquadro} className="testo-ragionamento">
        {p.testo ?? ""}
      </pre>
    </div>
  );
}
