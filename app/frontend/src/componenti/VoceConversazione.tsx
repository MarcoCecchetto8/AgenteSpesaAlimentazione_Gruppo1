import { useState } from "react";
import type { ConversazioneSintesi } from "../api/tipi";
import { oraBreve } from "../stato/formato";

interface Props {
  conversazione: ConversazioneSintesi;
  aperta: boolean;
  suApri: () => void;
  // Restituisce una promessa: se fallisce (es. 422) mostriamo il messaggio nella voce.
  suRinomina: (titolo: string) => Promise<void>;
  suElimina: () => void;
}

// Stesse regole del backend (design §7, PATCH): titolo non vuoto dopo il trim, al massimo 100 caratteri.
// Restituisce il messaggio d'errore, oppure null se il titolo va bene.
export function validaTitolo(titolo: string): string | null {
  const pulito = titolo.trim();
  if (pulito === "") return "Il titolo non può essere vuoto";
  if (pulito.length > 100) return "Il titolo può avere al massimo 100 caratteri";
  return null;
}

export function VoceConversazione({ conversazione, aperta, suApri, suRinomina, suElimina }: Props) {
  const [menuAperto, setMenuAperto] = useState(false);
  const [inRinomina, setInRinomina] = useState(false);
  const [bozza, setBozza] = useState(conversazione.titolo);
  const [errore, setErrore] = useState<string | null>(null);

  function iniziaRinomina() {
    setBozza(conversazione.titolo);
    setErrore(null);
    setMenuAperto(false);
    setInRinomina(true);
  }

  async function salva() {
    const problema = validaTitolo(bozza);
    if (problema !== null) {
      setErrore(problema);
      return; // restiamo in modifica
    }
    try {
      await suRinomina(bozza.trim());
      setInRinomina(false);
    } catch (e) {
      setErrore(e instanceof Error ? e.message : "Rinomina non riuscita");
    }
  }

  function suTasto(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter") void salva();
    if (e.key === "Escape") {
      // Annulla senza salvare. stopPropagation: su telefono il pannello ascolta Esc sulla
      // finestra; senza questo stop lo stesso Esc chiuderebbe anche il pannello.
      e.stopPropagation();
      setInRinomina(false);
    }
  }

  function conferma() {
    setMenuAperto(false);
    if (window.confirm(`Eliminare la conversazione "${conversazione.titolo}"?`)) suElimina();
  }

  if (inRinomina) {
    return (
      <li className="voce voce-rinomina">
        <input
          autoFocus
          value={bozza}
          aria-label="Nuovo titolo"
          onChange={(e) => setBozza(e.target.value)}
          onKeyDown={suTasto}
        />
        {errore !== null && <p className="errore-voce">{errore}</p>}
      </li>
    );
  }

  return (
    <li className={aperta ? "voce voce-aperta" : "voce"} aria-current={aperta ? "true" : undefined}>
      <button className="voce-titolo" onClick={suApri}>
        <span className="troncato">{conversazione.titolo}</span>
        <small className="troncato">
          {oraBreve(conversazione.aggiornata_il)}
          {conversazione.modello_id ? ` · ${conversazione.modello_id}` : ""}
        </small>
      </button>
      <button
        className="voce-menu-pulsante"
        aria-label="Menu conversazione"
        onClick={() => setMenuAperto(!menuAperto)}
      >
        ⋯
      </button>
      {menuAperto && (
        <div className="voce-menu">
          <button onClick={iniziaRinomina}>Rinomina</button>
          <button onClick={conferma}>Elimina</button>
        </div>
      )}
    </li>
  );
}
