import type { ReactNode } from "react";
import type { ModelloAgente } from "../api/tipi";
import type { MessaggioVista } from "../stato/messaggi";
import { descriviFonte, etichettaLivello, formattaDurata } from "../stato/formato";

// Livello salvato da messaggi vecchi (prima di ADR-010): "on" si legge "acceso".
// Resta qui perché serve solo a questa riga; etichettaLivello lascia gli sconosciuti grezzi.
function nomeLivello(livello: string): string {
  return livello === "on" ? "acceso" : etichettaLivello(livello);
}

// Riga discreta sotto la risposta: fonti, modello e tempi (UI-04, UI-05, UI-06).
// Compare solo se c'è almeno un dato; il titolo lo legge solo lo screen reader.
export function DettagliRisposta({ messaggio: m, modelli }: { messaggio: MessaggioVista; modelli: ModelloAgente[] | null }) {
  // Ogni valore con la sua unità in uno span che non va a capo ("5,7 s", "12,9 token/s"):
  // su telefono si va a capo tra un valore e l'altro, mai tra il numero e l'unità.
  const valori: string[] = [];
  if (m.ttft_ms !== null) valori.push(formattaDurata(m.ttft_ms));
  if (m.token_al_secondo !== null) valori.push(`${m.token_al_secondo.toFixed(1).replace(".", ",")} token/s`);
  if (m.durata_ms !== null) valori.push(formattaDurata(m.durata_ms));

  // Nome leggibile del modello ("Gemma 4 E2B"), cercato nell'elenco come fa la barra laterale.
  // Ripiego sull'id se l'elenco non c'è (agente giù) o il modello non è più installato.
  // (Se modello_id è null, find non trova nulla e nomeModello resta null.)
  const trovato = modelli?.find((x) => x.id === m.modello_id);
  const nomeModello = trovato?.nome ?? m.modello_id;
  const modello = [nomeModello, m.livello_ragionamento !== null ? `pensiero ${nomeLivello(m.livello_ragionamento)}` : null]
    .filter((p): p is string => p !== null)
    .join(" · ");

  if (m.fonti.length === 0 && modello === "" && valori.length === 0) return null;

  const tempi: ReactNode[] = valori.map((v, i) => (
    <span key={i}>
      {i > 0 && " · "}
      <span className="parte-valore">{v}</span>
    </span>
  ));

  return (
    // <section> senza nome: con aria-labelledby diventerebbe un landmark "region", e in una
    // conversazione lunga ce ne sarebbero decine di identici. Basta il titolo nascosto <h3>:
    // lo screen reader lo trova saltando di titolo in titolo.
    <section className="dettagli-risposta">
      <h3 className="solo-lettore-schermo">Dettagli della risposta</h3>
      {m.fonti.map((f) => (
        <span key={f.id}>
          Fonte: {descriviFonte(f)}
          {f.url !== null && (
            <>
              {" "}
              <a href={f.url} target="_blank" rel="noopener noreferrer">
                link
              </a>
            </>
          )}
        </span>
      ))}
      {modello !== "" && <span>{modello}</span>}
      {tempi.length > 0 && (
        <span>
          {m.ttft_ms !== null && "primo token "}
          {tempi}
        </span>
      )}
    </section>
  );
}
