interface Props {
  titolo: string; // viene dall'elenco: si aggiorna con la rinomina e con il titolo automatico
}

// Barra sopra i messaggi: solo il titolo della conversazione (spec §6).
// Modello e intensità di pensiero stanno nel campo messaggio, accanto all'invio (spec §7).
export function Intestazione({ titolo }: Props) {
  return (
    <header className="intestazione">
      <h2>{titolo}</h2>
    </header>
  );
}
