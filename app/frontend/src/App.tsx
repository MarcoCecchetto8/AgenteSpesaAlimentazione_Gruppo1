import { useEffect, useState } from "react";
import {
  creaConversazione,
  eliminaConversazione,
  elencoConversazioni,
  modificaConversazione,
} from "./api/client";
import type { ConversazioneSintesi } from "./api/tipi";
import { BarraLaterale } from "./componenti/BarraLaterale";

// Lo stato dell'applicazione vive qui; i componenti figli ricevono dati e funzioni.
export default function App() {
  const [conversazioni, setConversazioni] = useState<ConversazioneSintesi[]>([]);
  const [apertaId, setApertaId] = useState<string | null>(null);
  const [errore, setErrore] = useState<string | null>(null);

  // All'avvio carichiamo l'elenco (l'array vuoto [] = "una volta sola").
  useEffect(() => {
    elencoConversazioni()
      .then(setConversazioni)
      .catch((e: Error) => setErrore(e.message));
  }, []);

  async function nuova() {
    try {
      const c = await creaConversazione();
      // Messa in cima: è la più recente. Sintesi = solo i campi dell'elenco.
      setConversazioni([
        { id: c.id, titolo: c.titolo, aggiornata_il: c.aggiornata_il, modello_id: c.modello_id },
        ...conversazioni,
      ]);
      setApertaId(c.id);
    } catch (e) {
      setErrore((e as Error).message);
    }
  }

  // Se fallisce, l'errore sale fino alla voce (che lo mostra accanto al campo).
  async function rinomina(id: string, titolo: string) {
    const aggiornata = await modificaConversazione(id, { titolo });
    setConversazioni(conversazioni.map((c) => (c.id === id ? { ...c, titolo: aggiornata.titolo } : c)));
  }

  async function elimina(id: string) {
    try {
      await eliminaConversazione(id);
      setConversazioni(conversazioni.filter((c) => c.id !== id));
      // Se era quella aperta, l'area di destra torna vuota.
      if (apertaId === id) setApertaId(null);
    } catch (e) {
      setErrore((e as Error).message);
    }
  }

  return (
    <div className="layout">
      <BarraLaterale
        conversazioni={conversazioni}
        apertaId={apertaId}
        suNuova={() => void nuova()}
        suApri={setApertaId}
        suRinomina={rinomina}
        suElimina={(id) => void elimina(id)}
      />
      <main className="area-destra">
        {errore !== null && <p className="errore-globale">{errore}</p>}
        {/* Segnaposto: il Task 9 metterà qui la chat della conversazione aperta. */}
        {apertaId === null ? (
          <p className="vuoto">Scegli una conversazione o creane una nuova.</p>
        ) : (
          <p className="vuoto">Conversazione aperta (la chat arriva nel prossimo passo).</p>
        )}
      </main>
    </div>
  );
}
