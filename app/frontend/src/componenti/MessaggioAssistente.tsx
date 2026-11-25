import type { ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { MessaggioVista } from "../stato/messaggi";
import { Fonti } from "./Fonti";
import { ListaPassaggi } from "./ListaPassaggi";
import { Metriche } from "./Metriche";

interface Props {
  messaggio: MessaggioVista;
  inStreaming?: boolean; // questo browser sta leggendo lo stream di questo messaggio
  connessioneInterrotta?: boolean;
}

// Sicurezza: react-markdown NON interpreta l'HTML grezzo (lo mostra come testo),
// quindi un <script> scritto dal modello non può eseguire nulla. Per questo
// non aggiungiamo mai il plugin rehype-raw. I link si aprono in una nuova scheda;
// `noopener noreferrer` impedisce alla pagina aperta di controllare la nostra.
const componenti = {
  a: ({ href, children }: { href?: string; children?: ReactNode }) => (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  ),
};

// Messaggio dell'assistente, dall'alto: passaggi, testo, fonti, metriche, errore.
export function MessaggioAssistente({ messaggio, inStreaming = false, connessioneInterrotta = false }: Props) {
  const inCorso = messaggio.stato === "in_corso";
  return (
    <div className="messaggio messaggio-assistente">
      <ListaPassaggi passaggi={messaggio.passaggi} inCorso={inCorso} inErrore={messaggio.stato === "errore"} />
      {messaggio.contenuto !== "" && (
        <div className="markdown">
          <ReactMarkdown remarkPlugins={[remarkGfm]} components={componenti}>
            {messaggio.contenuto}
          </ReactMarkdown>
        </div>
      )}
      <Fonti fonti={messaggio.fonti} />
      <Metriche messaggio={messaggio} />
      {connessioneInterrotta && <p className="nota-stato">Connessione interrotta</p>}
      {inCorso && !inStreaming && <p className="nota-stato">Risposta in corso…</p>}
      {messaggio.stato === "errore" && messaggio.errore_messaggio !== null && (
        <p className="riquadro-errore">{messaggio.errore_messaggio}</p>
      )}
    </div>
  );
}
