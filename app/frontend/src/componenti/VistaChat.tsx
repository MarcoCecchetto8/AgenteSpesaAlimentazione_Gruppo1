import { useEffect, useRef } from "react";
import type { MessaggioVista } from "../stato/messaggi";
import { CampoMessaggio } from "./CampoMessaggio";
import { MessaggioAssistente } from "./MessaggioAssistente";
import { MessaggioUtente } from "./MessaggioUtente";

interface Props {
  conversazioneId: string;
  messaggi: MessaggioVista[];
  generazioneAttiva: string | null;
  inStreaming: boolean;
  interrotta: boolean;
  suInvia: (testo: string) => void;
}

// La conversazione aperta: messaggi in alto, campo di inserimento in basso.
export function VistaChat({ conversazioneId, messaggi, generazioneAttiva, inStreaming, interrotta, suInvia }: Props) {
  const fondo = useRef<HTMLDivElement>(null);
  // Scorre in fondo a ogni cambiamento dei messaggi (scrollIntoView non esiste in jsdom).
  useEffect(() => {
    fondo.current?.scrollIntoView?.({ block: "end" });
  }, [messaggi]);

  const altrove = generazioneAttiva !== null && generazioneAttiva !== conversazioneId;
  const qui = generazioneAttiva === conversazioneId;

  return (
    <section className="vista-chat">
      {/* Task 10: qui andrà l'intestazione con titolo e selettori. */}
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
        disabilitato={altrove || qui}
        inAttesa={qui}
        motivo={altrove ? "Risposta in corso in un'altra conversazione" : undefined}
      />
    </section>
  );
}
