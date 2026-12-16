import { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import type { Conversazione, ModelloAgente } from "../api/tipi";
import type { MessaggioVista } from "../stato/messaggi";
import { vicinoAlFondo } from "../stato/scorrimento";
import { Benvenuto } from "./Benvenuto";
import { CampoMessaggio } from "./CampoMessaggio";
import { DomandeEsempio } from "./DomandeEsempio";
import { Intestazione } from "./Intestazione";
import { MessaggioAssistente } from "./MessaggioAssistente";
import { MessaggioUtente } from "./MessaggioUtente";
import { SelettoreModello } from "./SelettoreModello";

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
  suFerma: () => void;
}

// La conversazione aperta: messaggi in alto, campo di inserimento in basso.
export function VistaChat({
  conversazioneId, titolo, conversazione, modelli, agenteRaggiungibile, onCambiaModello, onCambiaLivello,
  messaggi, generazioneAttiva, inStreaming, interrotta, suInvia, suFerma,
}: Props) {
  const fondo = useRef<HTMLDivElement>(null);
  // Il testo del campo sta qui e non dentro CampoMessaggio: così le domande di esempio,
  // che sono fuori dal campo, possono riempirlo.
  // Una bozza per conversazione (id → testo non inviato): cambiando chat ognuna ritrova la sua.
  // Vive solo in memoria: chiudendo o ricaricando la pagina le bozze si perdono (scelta dell'utente).
  const [bozze, setBozze] = useState<Record<string, string>>({});
  const testo = bozze[conversazioneId] ?? "";
  function setTesto(nuovo: string) {
    // Forma a funzione: parte sempre dalle bozze più recenti, anche con due aggiornamenti di fila.
    setBozze((prima) => ({ ...prima, [conversazioneId]: nuovo }));
  }
  const campo = useRef<HTMLTextAreaElement>(null);
  // Ricordiamo (senza ridisegnare) se l'utente è vicino al fondo: se ha scorso in
  // alto per rileggere, token e ricaricamenti non devono riportarlo giù.
  const vicinoFondo = useRef(true);
  // Cambiando conversazione si riparte dal fondo.
  useEffect(() => {
    vicinoFondo.current = true;
  }, [conversazioneId]);
  // Scorre in fondo a ogni cambiamento dei messaggi, ma solo se l'utente è in fondo
  // (scrollIntoView non esiste in jsdom).
  useEffect(() => {
    if (vicinoFondo.current) fondo.current?.scrollIntoView?.({ block: "end" });
  }, [messaggi]);

  // Quando l'utente invia, vuole vedere la propria domanda e la risposta: si torna in fondo.
  function invia(messaggio: string) {
    vicinoFondo.current = true;
    suInvia(messaggio);
  }

  // Click su una domanda di esempio: sostituisce il testo, non invia (si può ancora correggere).
  // flushSync scrive subito il nuovo testo nel <textarea>: solo dopo sappiamo la sua lunghezza
  // e possiamo mettere il cursore alla fine, pronto per Invio o per aggiungere parole.
  function scegliDomanda(domanda: string) {
    flushSync(() => setTesto(domanda));
    const c = campo.current;
    if (c === null) return;
    c.focus();
    c.setSelectionRange(c.value.length, c.value.length);
  }

  const altrove = generazioneAttiva !== null && generazioneAttiva !== conversazioneId;
  const qui = generazioneAttiva === conversazioneId;

  // L'invio si blocca SOLO se l'elenco è stato ottenuto e il modello della conversazione non c'è
  // più (design §9). Se l'agente è giù (modelli null) l'invio resta abilitato: l'eventuale
  // errore comparirà nella conversazione. Se la conversazione non ha nessun modello non si
  // blocca: ci pensa il backend con l'errore `nessun_modello`.
  const modelloId = conversazione?.modello_id ?? null;
  const modelloAssente = modelli !== null && modelloId !== null && !modelli.some((m) => m.id === modelloId);
  // Un nome solo per «campo spento»: lo usano il campo e le domande di esempio, che devono
  // spegnersi insieme (riempire un campo che non può inviare non servirebbe).
  const campoSpento = altrove || qui || modelloAssente;

  // Passaggi già conclusi della risposta in corso: ognuno mette un prodotto nel sacchetto
  // della mascotte d'attesa. La risposta in corso è l'ultimo messaggio, se è dell'assistente.
  const ultimo = messaggi.length > 0 ? messaggi[messaggi.length - 1] : undefined;
  const passiFatti = ultimo?.ruolo === "assistente" ? ultimo.passaggi.filter((p) => p.stato === "ok").length : 0;

  return (
    <section className="vista-chat">
      <Intestazione titolo={titolo} />
      <div className="messaggi" onScroll={(e) => (vicinoFondo.current = vicinoAlFondo(e.currentTarget))}>
        {/* Chat vuota: al posto dei messaggi, il saluto e le domande di esempio (spariscono al primo messaggio).
            Solo a conversazione caricata: prima, `messaggi` è vuoto anche per una chat con
            storia e il saluto lampeggerebbe. */}
        {conversazione !== null && messaggi.length === 0 && (
          <>
            <Benvenuto />
            <DomandeEsempio suScegli={scegliDomanda} disabilitato={campoSpento} />
          </>
        )}
        {messaggi.map((m, i) =>
          m.ruolo === "utente" ? (
            <MessaggioUtente key={m.id} messaggio={m} />
          ) : (
            <MessaggioAssistente
              key={m.id}
              messaggio={m}
              inStreaming={inStreaming}
              connessioneInterrotta={interrotta && i === messaggi.length - 1}
              modelli={modelli}
            />
          ),
        )}
        <div ref={fondo} />
      </div>
      <CampoMessaggio
        testo={testo}
        suCambiaTesto={setTesto}
        campoRef={campo}
        onInvia={invia}
        disabilitato={campoSpento}
        inAttesa={qui}
        passiFatti={passiFatti}
        onFerma={suFerma}
        strumenti={
          // Pillola del modello accanto all'invio (spec §7). Spenta durante una generazione in
          // questa conversazione: il cambio varrebbe solo dal messaggio successivo e confonderebbe.
          // Spenta anche finché la conversazione non è caricata (non sapremmo cosa modificare).
          <SelettoreModello
            modelli={modelli}
            selezionato={modelloId}
            agenteRaggiungibile={agenteRaggiungibile}
            disabilitato={qui || conversazione === null}
            livello={conversazione?.livello_ragionamento ?? null}
            onCambia={onCambiaModello}
            onCambiaLivello={onCambiaLivello}
          />
        }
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
