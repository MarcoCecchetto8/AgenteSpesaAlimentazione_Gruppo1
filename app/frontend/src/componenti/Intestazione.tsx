import type { Conversazione, ModelloAgente } from "../api/tipi";
import { SelettoreModello } from "./SelettoreModello";
import { SelettoreRagionamento } from "./SelettoreRagionamento";

interface Props {
  titolo: string; // viene dall'elenco: si aggiorna con la rinomina e con il titolo automatico
  conversazione: Conversazione | null; // null finché non è stata caricata
  modelli: ModelloAgente[] | null;
  agenteRaggiungibile: boolean;
  // Durante una generazione i selettori sono spenti: cambiare modello a metà
  // turno non avrebbe effetto sul turno in corso e confonderebbe (vale dal messaggio successivo).
  generando: boolean;
  onCambiaModello: (modelloId: string) => void;
  onCambiaLivello: (livello: string) => void;
}

// Barra sopra i messaggi: titolo e selettori.
export function Intestazione({
  titolo, conversazione, modelli, agenteRaggiungibile, generando, onCambiaModello, onCambiaLivello,
}: Props) {
  const modelloId = conversazione?.modello_id ?? null;
  const modello = modelli?.find((m) => m.id === modelloId);
  return (
    <header className="intestazione">
      <h2>{titolo}</h2>
      <SelettoreModello
        modelli={modelli}
        selezionato={modelloId}
        agenteRaggiungibile={agenteRaggiungibile}
        disabilitato={generando || conversazione === null}
        onCambia={onCambiaModello}
      />
      <SelettoreRagionamento
        ragionamento={modello?.ragionamento ?? null}
        valore={conversazione?.livello_ragionamento ?? null}
        disabilitato={generando || !agenteRaggiungibile}
        onCambia={onCambiaLivello}
      />
    </header>
  );
}
