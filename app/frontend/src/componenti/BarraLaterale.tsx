import { useEffect, useRef } from "react";
import type { ConversazioneSintesi, ModelloAgente } from "../api/tipi";
import { NOME_PRODOTTO, SOTTOTITOLO } from "../marchio";
import type { Tema } from "../stato/preferenze";
import { raggruppaPerGiorno } from "../stato/formato";
import { Icona } from "./Icona";
import { SelettoreTema } from "./SelettoreTema";
import { VoceConversazione } from "./VoceConversazione";

interface Props {
  conversazioni: ConversazioneSintesi[]; // già ordinate dalla più recente (lo fa il backend)
  apertaId: string | null;
  modelli: ModelloAgente[] | null; // null = elenco non ottenuto: le voci mostrano l'id del modello
  aperta: boolean; // solo su telefono: il pannello è fuori schermo finché non è aperto
  suChiudi: () => void;
  suNuova: () => void;
  suApri: (id: string) => void;
  suRinomina: (id: string, titolo: string) => Promise<void>;
  suElimina: (id: string) => void;
  ridotta: boolean; // preferenza desktop: solo icone, 72px. Su telefono non conta (vedi `compatta`)
  suRiduci: () => void; // alterna espansa/ridotta
  suPresentazione: () => void; // il nome in alto è un pulsante: fa rivedere la presentazione
  tema: Tema;
  suCambiaTema: (t: Tema) => void;
}

// Colonna di sinistra (UI-01, UI-02): non ha stato proprio sulla lista,
// mostra solo ciò che gli passa App. Su telefono diventa un pannello a scomparsa (UI-E02).
export function BarraLaterale({
  conversazioni, apertaId, modelli, aperta, suChiudi, suNuova, suApri, suRinomina, suElimina, ridotta, suRiduci, suPresentazione, tema, suCambiaTema,
}: Props) {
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

  // Disposizione effettiva: il pannello a scomparsa del telefono (aperta) è sempre espanso,
  // qualunque sia la preferenza salvata. Su desktop `aperta` è sempre falso.
  const compatta = ridotta && !aperta;

  const gruppi = raggruppaPerGiorno(conversazioni, new Date());

  // Nome leggibile del modello, come nella pillola. Ripiego sull'id se l'elenco non c'è
  // (agente giù) o se il modello non è più installato: meglio l'id che niente.
  function nomeModello(id: string | null): string | null {
    if (id === null) return null;
    return modelli?.find((m) => m.id === id)?.nome ?? id;
  }

  return (
    <>
      {/* Il velo sta fuori dall'aside: copre la pagina dietro il pannello e un tocco lo chiude. */}
      {aperta && <button className="velo" aria-label="Chiudi elenco conversazioni" onClick={suChiudi} />}
      <aside className={aperta ? "barra-laterale aperta" : "barra-laterale"}>
        <div className="cima">
          <button
            className="pulsante-pannello"
            aria-label={compatta ? "Espandi la barra" : "Riduci la barra"}
            aria-expanded={!compatta}
            onClick={suRiduci}
          >
            <Icona nome="pannello" />
          </button>
          {/* Con il nome scelto, in testa alla barra compare solo il nome (spec §2). */}
          {!compatta && (
            <>
              {/* Il nome accessibile è il testo visibile; la descrizione nascosta sta accanto al
                  pulsante (non dentro, o entrerebbe nel nome) e spiega cosa succede al clic. */}
              <button type="button" className="marchio" aria-describedby="descr-presentazione" onClick={suPresentazione}>
                <strong>{NOME_PRODOTTO ?? SOTTOTITOLO}</strong>
              </button>
              <span id="descr-presentazione" className="solo-lettore-schermo">Rivedi la presentazione</span>
            </>
          )}
        </div>
        {/* Il nome accessibile sta in aria-label: la scritta è solo un'anteprima che compare
            dopo 1,5 s di mouse sopra (CSS), quindi è nascosta agli screen reader. */}
        <button ref={nuovaRef} className="pulsante-nuova" aria-label="Nuova conversazione" onClick={suNuova}>
          <Icona nome="piu" />
          <span className="scritta" aria-hidden="true">Nuova conversazione</span>
        </button>
        {/* Barra ridotta: l'elenco non c'è proprio (non solo nascosto), così Tab non entra in voci invisibili. */}
        {!compatta && <div className="gruppi">
          {gruppi.map((g) => (
            <section key={g.etichetta}>
              <h3>{g.etichetta}</h3>
              <ul className="elenco-conversazioni">
                {g.voci.map((c) => (
                  <VoceConversazione
                    key={c.id}
                    conversazione={c}
                    aperta={c.id === apertaId}
                    nomeModello={nomeModello(c.modello_id)}
                    suApri={() => suApri(c.id)}
                    suRinomina={(titolo) => suRinomina(c.id, titolo)}
                    suElimina={() => suElimina(c.id)}
                  />
                ))}
              </ul>
            </section>
          ))}
        </div>}
        <SelettoreTema tema={tema} onCambia={suCambiaTema} verticale={compatta} />
      </aside>
    </>
  );
}
