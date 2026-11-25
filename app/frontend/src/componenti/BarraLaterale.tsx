import { useEffect, useRef } from "react";
import type { ConversazioneSintesi } from "../api/tipi";
import { NOME_PRODOTTO, SOTTOTITOLO } from "../marchio";
import { raggruppaPerGiorno } from "../stato/formato";
import { VoceConversazione } from "./VoceConversazione";

interface Props {
  conversazioni: ConversazioneSintesi[]; // già ordinate dalla più recente (lo fa il backend)
  apertaId: string | null;
  aperta: boolean; // solo su telefono: il pannello è fuori schermo finché non è aperto
  suChiudi: () => void;
  suNuova: () => void;
  suApri: (id: string) => void;
  suRinomina: (id: string, titolo: string) => Promise<void>;
  suElimina: (id: string) => void;
}

// Colonna di sinistra (UI-01, UI-02): non ha stato proprio sulla lista,
// mostra solo ciò che gli passa App. Su telefono diventa un pannello a scomparsa (UI-E02).
export function BarraLaterale({ conversazioni, apertaId, aperta, suChiudi, suNuova, suApri, suRinomina, suElimina }: Props) {
  // Esc chiude il pannello, ma l'ascolto esiste solo mentre è aperto:
  // il cleanup toglie il listener alla chiusura, così non resta attaccato alla finestra.
  useEffect(() => {
    if (!aperta) return;
    function suTasto(e: KeyboardEvent) {
      if (e.key === "Escape") suChiudi();
    }
    window.addEventListener("keydown", suTasto);
    return () => window.removeEventListener("keydown", suTasto);
  }, [aperta, suChiudi]);

  // All'apertura il focus entra nel pannello (sul primo controllo): chi usa la tastiera
  // o lo screen reader non resta sul pulsante menu, che ora è dietro il velo.
  const nuovaRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (aperta) nuovaRef.current?.focus();
  }, [aperta]);

  const gruppi = raggruppaPerGiorno(conversazioni, new Date());

  return (
    <>
      {/* Il velo sta fuori dall'aside: copre la pagina dietro il pannello e un tocco lo chiude. */}
      {aperta && <button className="velo" aria-label="Chiudi elenco conversazioni" onClick={suChiudi} />}
      <aside className={aperta ? "barra-laterale aperta" : "barra-laterale"}>
        <div className="marchio">
          {NOME_PRODOTTO !== null && <strong>{NOME_PRODOTTO}</strong>}
          <span>{SOTTOTITOLO}</span>
        </div>
        <button ref={nuovaRef} className="pulsante-nuova" onClick={suNuova}>
          <span aria-hidden="true">+</span> Nuova conversazione
        </button>
        <div className="gruppi">
          {gruppi.map((g) => (
            <section key={g.etichetta}>
              <h3>{g.etichetta}</h3>
              <ul className="elenco-conversazioni">
                {g.voci.map((c) => (
                  <VoceConversazione
                    key={c.id}
                    conversazione={c}
                    aperta={c.id === apertaId}
                    suApri={() => suApri(c.id)}
                    suRinomina={(titolo) => suRinomina(c.id, titolo)}
                    suElimina={() => suElimina(c.id)}
                  />
                ))}
              </ul>
            </section>
          ))}
        </div>
      </aside>
    </>
  );
}
