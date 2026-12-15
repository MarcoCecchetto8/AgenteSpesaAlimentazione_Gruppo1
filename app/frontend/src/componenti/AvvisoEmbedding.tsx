import type { StatoEmbedding } from "../api/tipi";

interface Props {
  stato: StatoEmbedding;
  modello: string; // nome del modello di embedding atteso, es. "text-embedding-bge-m3"
}

// Fascia gialla in alto quando il modello di embedding del RAG non è pronto in LM Studio
// (adr-032-avviso-modello-embedding). Non si chiude a mano: sparisce da sola quando il
// controllo periodico trova il modello caricato. Con "ok" o "sconosciuto" (LM Studio
// spento: lo dicono già gli altri avvisi) non mostra nulla.
export function AvvisoEmbedding({ stato, modello }: Props) {
  if (stato !== "mancante" && stato !== "non_caricato") return null;
  const problema =
    stato === "mancante"
      ? <>in LM Studio manca il modello di embedding <code>{modello}</code>. Scaricalo e caricalo,</>
      : <>il modello di embedding <code>{modello}</code> è scaricato ma non caricato in LM Studio. Caricalo,</>;
  return (
    // role="status": lo screen reader lo annuncia senza interrompere quello che sta leggendo.
    <p className="avviso-globale" role="status">
      <strong>Ricerca nelle linee guida non disponibile:</strong> {problema} poi riavvia con <code>avvia.bat</code>{" "}
      per indicizzare le linee guida. Le domande sui prodotti funzionano lo stesso.
    </p>
  );
}
