import { useEffect, useRef } from "react";
import type { Conversazione, ModelloAgente } from "../api/tipi";
import type { MessaggioVista } from "../stato/messaggi";
import { CampoMessaggio } from "./CampoMessaggio";
import { Intestazione } from "./Intestazione";
import { MessaggioAssistente } from "./MessaggioAssistente";
import { MessaggioUtente } from "./MessaggioUtente";

interface Props {
  conversazioneId: string;
  titolo: string;
  conversazione: Conversazione | null;
  modelli: ModelloAgente[] | null;
  agenteRaggiungibile: boolean;
  onCambiaModello: (modelloId: string) => void;
  onCambiaLivello: (livello: string) => void;
  messaggi: MessaggioVista[];
  generazioneAttiva: string | null;
  inStreaming: boolean;
  interrotta: boolean;
  suInvia: (testo: string) => void;
}

// La conversazione aperta: messaggi in alto, campo di inserimento in basso.
export function VistaChat({
  conversazioneId, titolo, conversazione, modelli, agenteRaggiungibile, onCambiaModello, onCambiaLivello,
  messaggi, generazioneAttiva, inStreaming, interrotta, suInvia,
}: Props) {
  const fondo = useRef<HTMLDivElement>(null);
  // Scorre in fondo a ogni cambiamento dei messaggi (scrollIntoView non esiste in jsdom).
  useEffect(() => {
    fondo.current?.scrollIntoView?.({ block: "end" });
  }, [messaggi]);

  const altrove = generazioneAttiva !== null && generazioneAttiva !== conversazioneId;
  const qui = generazioneAttiva === conversazioneId;

  // L'invio si blocca SOLO se l'elenco è stato ottenuto e il modello della conversazione non c'è
  // più (design §9). Se l'agente è giù (modelli null) l'invio resta abilitato: l'eventuale
  // errore comparirà nella conversazione. Se la conversazione non ha nessun modello non si
  // blocca: ci pensa il backend con l'errore `nessun_modello`.
  const modelloId = conversazione?.modello_id ?? null;
  const modelloAssente = modelli !== null && modelloId !== null && !modelli.some((m) => m.id === modelloId);

  return (
    <section className="vista-chat">
      <Intestazione
        titolo={titolo}
        conversazione={conversazione}
        modelli={modelli}
        agenteRaggiungibile={agenteRaggiungibile}
        generando={qui}
        onCambiaModello={onCambiaModello}
        onCambiaLivello={onCambiaLivello}
      />
      <div className="messaggi">
        {messaggi.map((m, i) =>
          m.ruolo === "utente" ? (
            <MessaggioUtente key={m.id} messaggio={m} />
          ) : (
            <MessaggioAssistente
              key={m.id}
              messaggio={m}
              inStreaming={inStreaming}
              connessioneInterrotta={interrotta && i === messaggi.length - 1}
            />
          ),
        )}
        <div ref={fondo} />
      </div>
      <CampoMessaggio
        onInvia={suInvia}
        disabilitato={altrove || qui || modelloAssente}
        inAttesa={qui}
        motivo={
          altrove
            ? "Risposta in corso in un'altra conversazione"
            : modelloAssente
              ? "Scegli un modello disponibile per poter inviare."
              : undefined
        }
      />
    </section>
  );
}
