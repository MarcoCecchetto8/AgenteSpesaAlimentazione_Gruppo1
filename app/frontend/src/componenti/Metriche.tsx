import type { MessaggioVista } from "../stato/messaggi";
import { formattaDurata } from "../stato/formato";

// Riga delle metriche: modello, livello, primo token, token/s, durata.
// Mostra solo i valori disponibili (il modello può non ragionare, ecc.).
export function Metriche({ messaggio: m }: { messaggio: MessaggioVista }) {
  if (m.modello_id === null) return null;
  const parti = [m.modello_id];
  if (m.livello_ragionamento !== null) parti.push(`ragionamento: ${m.livello_ragionamento}`);
  if (m.ttft_ms !== null) parti.push(`primo token: ${formattaDurata(m.ttft_ms)}`);
  if (m.token_al_secondo !== null) parti.push(`${m.token_al_secondo.toFixed(1).replace(".", ",")} token/s`);
  if (m.durata_ms !== null) parti.push(`durata: ${formattaDurata(m.durata_ms)}`);
  return <p className="metriche">{parti.join(" · ")}</p>;
}
