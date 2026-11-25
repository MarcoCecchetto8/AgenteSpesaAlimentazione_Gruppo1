import type { MessaggioVista } from "../stato/messaggi";

// Messaggio dell'utente: a destra e di colore diverso (UI-03).
// Testo semplice (non Markdown): è ciò che l'utente ha digitato.
export function MessaggioUtente({ messaggio }: { messaggio: MessaggioVista }) {
  return (
    <div className="messaggio messaggio-utente">
      <p>{messaggio.contenuto}</p>
    </div>
  );
}
