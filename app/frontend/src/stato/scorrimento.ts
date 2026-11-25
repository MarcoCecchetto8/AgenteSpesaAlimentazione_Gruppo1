// Funzione pura per l'autoscroll della chat (jsdom non ha layout, quindi la
// logica sta qui e si prova con numeri).

// Distanza (px) dal fondo entro cui consideriamo l'utente "in fondo".
const SOGLIA_PX = 80;

// Vero se l'utente sta guardando il fondo della lista. Se ha scorso in alto per
// rileggere, la risposta in arrivo NON deve riportarlo giù a forza.
export function vicinoAlFondo(
  contenitore: { scrollHeight: number; scrollTop: number; clientHeight: number },
  soglia: number = SOGLIA_PX,
): boolean {
  return contenitore.scrollHeight - contenitore.scrollTop - contenitore.clientHeight <= soglia;
}
