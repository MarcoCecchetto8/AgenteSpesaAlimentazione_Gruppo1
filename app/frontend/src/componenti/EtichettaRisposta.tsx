import { Fragment } from "react";
import type { MessaggioVista } from "../stato/messaggi";
import { descriviFonte, etichettaLivello, formattaDurata } from "../stato/formato";

// Come l'etichetta nutrizionale di una confezione: riunisce sotto la risposta
// tutto ciò che la riguarda (strumenti, fonti, modello, tempi) in righe fisse.
// Mostra solo le righe i cui dati esistono; senza nulla da dire non compare (UI-04, UI-05).
export function EtichettaRisposta({ messaggio: m }: { messaggio: MessaggioVista }) {
  const strumenti = m.passaggi.filter((p) => p.tipo === "strumento").length;
  if (m.fonti.length === 0 && m.modello_id === null && strumenti === 0) return null;

  // "Primo token · velocità": solo le parti disponibili.
  const velocita: string[] = [];
  if (m.ttft_ms !== null) velocita.push(formattaDurata(m.ttft_ms));
  if (m.token_al_secondo !== null) velocita.push(`${m.token_al_secondo.toFixed(1).replace(".", ",")} token/s`);

  return (
    // <section> senza nome: con aria-labelledby diventerebbe un landmark "region" (e un <aside>
    // un "complementary"). In una conversazione lunga avremmo decine di landmark identici, uno
    // per risposta, e la navigazione per landmark non servirebbe più. Basta il titolo <h3>:
    // chi usa lo screen reader trova l'etichetta saltando di titolo in titolo.
    <section className="etichetta">
      <h3>Etichetta della risposta</h3>
      {strumenti > 0 && (
        <div className="riga riga-principale">
          <span>Strumenti usati</span>
          <span>{strumenti}</span>
        </div>
      )}
      {m.fonti.length > 0 && (
        <>
          <div className="riga riga-principale">
            <span>Fonti</span>
            <span>{m.fonti.length}</span>
          </div>
          {m.fonti.map((f) => (
            <div className="riga riga-figlia" key={f.id}>
              <span>{descriviFonte(f)}</span>
              {f.url !== null && (
                <a href={f.url} target="_blank" rel="noopener noreferrer">
                  link
                </a>
              )}
            </div>
          ))}
        </>
      )}
      {m.modello_id !== null && (
        <div className="riga riga-principale">
          <span>Modello</span>
          <span>{m.modello_id}</span>
        </div>
      )}
      {m.livello_ragionamento !== null && (
        <div className="riga riga-figlia">
          <span>Ragionamento</span>
          <span>{etichettaLivello(m.livello_ragionamento)}</span>
        </div>
      )}
      {velocita.length > 0 && (
        <div className="riga riga-figlia">
          <span>Primo token · velocità</span>
          {/* Ogni valore con la sua unità in uno span che non va a capo ("5,7 s", "12,9 token/s"):
              su telefono si va a capo tra un valore e l'altro, mai tra il numero e l'unità. */}
          <span>
            {velocita.map((parte, i) => (
              <Fragment key={i}>
                {i > 0 && " · "}
                <span className="parte-valore">{parte}</span>
              </Fragment>
            ))}
          </span>
        </div>
      )}
      {m.durata_ms !== null && (
        <div className="riga riga-figlia">
          <span>Durata</span>
          <span>{formattaDurata(m.durata_ms)}</span>
        </div>
      )}
    </section>
  );
}
