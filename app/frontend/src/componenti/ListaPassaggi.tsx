import { useEffect, useRef, useState } from "react";
import { argomentoPrincipale, formattaDurata, jsonLeggibile, rigaRiassunto } from "../stato/formato";
import type { PassaggioVista } from "../stato/messaggi";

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

const SIMBOLO = { in_corso: "⏳", ok: "✓", errore: "✗" };

// Lista dei passaggi (ADR-006): aperta durante la generazione e in caso di errore,
// chiusa (solo la riga riassuntiva) a risposta completata.
export function ListaPassaggi({ passaggi, inCorso, inErrore }: Props) {
  // Scelte dell'utente con un click; finché non clicca valgono i valori automatici.
  const [listaAperta, setListaAperta] = useState<boolean | null>(null);
  const [righe, setRighe] = useState<Record<string, boolean>>({});

  if (passaggi.length === 0) return null;
  const aperta = listaAperta ?? (inCorso || inErrore);

  return (
    <div className="lista-passaggi">
      <button className="riassunto" onClick={() => setListaAperta(!aperta)}>
        {aperta ? "▾" : "▸"} <span>{rigaRiassunto(passaggi)}</span>
      </button>
      {aperta && (
        <ul>
          {passaggi.map((p) => {
            const espansa = righe[p.id] ?? p.espanso;
            return (
              <li key={p.id} className={`passaggio passaggio-${p.stato}`}>
                <button onClick={() => setRighe({ ...righe, [p.id]: !espansa })}>
                  <span>{SIMBOLO[p.stato]}</span> <span>{etichetta(p)}</span>
                  {p.durata_ms !== null && <small> {formattaDurata(p.durata_ms)}</small>}
                </button>
                {espansa && <DettaglioPassaggio passaggio={p} />}
              </li>
            );
          })}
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
