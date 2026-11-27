import type { ReactNode } from "react";
import type { ModelloAgente } from "../api/tipi";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { MessaggioVista } from "../stato/messaggi";
import { DettagliRisposta } from "./DettagliRisposta";
import { ListaPassaggi } from "./ListaPassaggi";

interface Props {
  messaggio: MessaggioVista;
  inStreaming?: boolean; // questo browser sta leggendo lo stream di questo messaggio
  connessioneInterrotta?: boolean;
  // Elenco dei modelli, solo per mostrare nei dettagli il nome leggibile (null = non ottenuto).
  modelli?: ModelloAgente[] | null;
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
  // Su telefono una tabella larga farebbe scorrere tutta la pagina: la mettiamo
  // in un contenitore che scorre da solo in orizzontale.
  table: ({ children }: { children?: ReactNode }) => (
    <div className="tabella-scorrevole">
      <table>{children}</table>
    </div>
  ),
};

// Messaggio dell'assistente, dall'alto: passaggi, testo, dettagli, errore.
export function MessaggioAssistente({ messaggio, inStreaming = false, connessioneInterrotta = false, modelli = null }: Props) {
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
      <DettagliRisposta messaggio={messaggio} modelli={modelli} />
      {connessioneInterrotta && <p className="nota-stato">Connessione interrotta</p>}
      {inCorso && !inStreaming && <p className="nota-stato">Risposta in corso…</p>}
      {messaggio.stato === "errore" && messaggio.errore_messaggio !== null && (
        <p className="riquadro-errore">{messaggio.errore_messaggio}</p>
      )}
    </div>
  );
}
