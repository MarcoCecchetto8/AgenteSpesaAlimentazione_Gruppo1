import { useEffect, useRef, useState, type ReactNode } from "react";
import type { ModelloAgente } from "../api/tipi";
import { copiaTesto } from "../stato/appunti";
import type { MessaggioVista } from "../stato/messaggi";
import { descriviFonte, etichettaLivello, formattaDurata } from "../stato/formato";
import { Icona } from "./Icona";

// Per quanto resta visibile l'esito della copia prima di tornare a «Copia».
const DURATA_ESITO_MS = 2000;

type EsitoCopia = "pronto" | "copiata" | "errore";

// Pulsante «Copia» (UI-04, spec esempi-cerca-copia §3.3): copia il testo della risposta
// così com'è salvato (Markdown), senza fonti né tempi; per 2 s dice com'è andata.
function PulsanteCopia({ testo }: { testo: string }) {
  const [esito, setEsito] = useState<EsitoCopia>("pronto");
  // Il timer sta in un ref: a un secondo click lo azzeriamo e ripartono i 2 s.
  const timer = useRef<number | undefined>(undefined);
  // Se il messaggio sparisce (cambio conversazione) prima dei 2 s, fermiamo il timer.
  useEffect(() => () => window.clearTimeout(timer.current), []);

  async function copia() {
    const riuscita = await copiaTesto(testo);
    setEsito(riuscita ? "copiata" : "errore");
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setEsito("pronto"), DURATA_ESITO_MS);
  }

  const scritta = esito === "copiata" ? "Copiata" : esito === "errore" ? "Copia non riuscita" : "Copia";
  const icona = esito === "copiata" ? "spunta" : esito === "errore" ? "croce" : "copia";
  return (
    <>
      {/* Niente aria-label: il nome del pulsante è la scritta visibile, che cambia con l'esito. */}
      <button type="button" className={esito === "copiata" ? "pulsante-copia fatto" : "pulsante-copia"} onClick={copia}>
        <Icona nome={icona} />
        <span>{scritta}</span>
      </button>
      {/* L'area aria-live resta sempre nella pagina: lo screen reader legge ciò che vi compare dentro.
          "polite" aspetta che abbia finito di parlare, senza interrompere. */}
      <span className="solo-lettore-schermo" aria-live="polite">
        {esito === "copiata" ? "Risposta copiata" : esito === "errore" ? "Copia non riuscita" : ""}
      </span>
    </>
  );
}

// Nella riga dei dettagli il livello accompagna la parola «pensiero» (maschile): «pensiero medio».
// Le etichette di etichettaLivello sono invece al femminile perché accompagnano «intensità»
// (menu e pillola: «media»). "on" viene dai messaggi salvati prima di ADR-010 e si legge «acceso».
// Un livello sconosciuto resta com'è scritto (lo fa etichettaLivello).
const LIVELLO_PENSIERO: Record<string, string> = { off: "spento", low: "basso", medium: "medio", high: "alto", on: "acceso" };
function nomeLivello(livello: string): string {
  return LIVELLO_PENSIERO[livello] ?? etichettaLivello(livello);
}

// Riga discreta sotto la risposta: fonti, modello, tempi e «Copia» (UI-04, UI-05, UI-06).
// Compare solo se c'è almeno un dato o il pulsante; il titolo lo legge solo lo screen reader.
export function DettagliRisposta({ messaggio: m, modelli }: { messaggio: MessaggioVista; modelli: ModelloAgente[] | null }) {
  // Ogni valore con la sua unità in uno span che non va a capo ("5,7 s", "12,9 token/s"):
  // su telefono si va a capo tra un valore e l'altro, mai tra il numero e l'unità.
  // Le due durate hanno un'etichetta («primo token», «totale»): senza, «59,6 s» non si capiva
  // e sembrava contraddire il tempo dei passaggi. La velocità si spiega già con l'unità.
  const valori: { etichetta: string | null; valore: string }[] = [];
  if (m.ttft_ms !== null) valori.push({ etichetta: "primo token", valore: formattaDurata(m.ttft_ms) });
  if (m.token_al_secondo !== null) valori.push({ etichetta: null, valore: `${m.token_al_secondo.toFixed(1).replace(".", ",")} token/s` });
  if (m.durata_ms !== null) valori.push({ etichetta: "totale", valore: formattaDurata(m.durata_ms) });

  // Nome leggibile del modello ("Gemma 4 E2B"), cercato nell'elenco come fa la barra laterale.
  // Ripiego sull'id se l'elenco non c'è (agente giù) o il modello non è più installato.
  // (Se modello_id è null, find non trova nulla e nomeModello resta null.)
  const trovato = modelli?.find((x) => x.id === m.modello_id);
  const nomeModello = trovato?.nome ?? m.modello_id;
  const modello = [nomeModello, m.livello_ragionamento !== null ? `pensiero ${nomeLivello(m.livello_ragionamento)}` : null]
    .filter((p): p is string => p !== null)
    .join(" · ");

  // «Copia» solo a risposta completata: durante lo streaming il testo è ancora a metà,
  // e una risposta in errore non è una risposta da incollare nel rapporto.
  const copiabile = m.stato === "completato" && m.contenuto.trim() !== "";

  // Strumenti usati CON SUCCESSO per questa risposta (UI-06), senza doppioni e nell'ordine di
  // chiamata: con le fonti sono la «prova» della risposta e compaiono come timbri (spec grafica
  // v3 §6). Una chiamata fallita non si timbra: resta barrata nella lista dei passaggi.
  const strumenti = [
    ...new Set(
      m.passaggi
        .filter((p) => p.tipo === "strumento" && p.stato === "ok" && p.strumento_nome !== null)
        .map((p) => p.strumento_nome as string),
    ),
  ];

  if (m.fonti.length === 0 && strumenti.length === 0 && modello === "" && valori.length === 0 && !copiabile) return null;

  const tempi: ReactNode[] = valori.map((v, i) => (
    <span key={i}>
      {i > 0 && " · "}
      {v.etichetta !== null && `${v.etichetta} `}
      <span className="parte-valore">{v.valore}</span>
    </span>
  ));

  return (
    // <section> senza nome: con aria-labelledby diventerebbe un landmark "region", e in una
    // conversazione lunga ce ne sarebbero decine di identici. Basta il titolo nascosto <h3>:
    // lo screen reader lo trova saltando di titolo in titolo.
    <section className="dettagli-risposta">
      <h3 className="solo-lettore-schermo">Dettagli della risposta</h3>
      {/* Timbri: solo ciò che è successo davvero (fonti citate, strumenti chiamati). */}
      {(m.fonti.length > 0 || strumenti.length > 0) && (
        <span className="timbri">
          {/* Solo l'etichetta («Fonte», «Strumento») ha la voce del timbro; il contenuto resta in
              minuscolo, leggibile anche quando è lungo, e i nomi degli strumenti come nella traccia. */}
          {m.fonti.map((f) => (
            <span key={f.id} className="timbro-etichetta timbro-fonte">
              <b className="timbro-voce">Fonte</b> {descriviFonte(f)}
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
          {strumenti.map((nome) => (
            <span key={nome} className="timbro-etichetta timbro-strumento">
              <b className="timbro-voce">Strumento</b> {nome}
            </span>
          ))}
        </span>
      )}
      {modello !== "" && <span>{modello}</span>}
      {tempi.length > 0 && (
        <span>
          {tempi}
        </span>
      )}
      {copiabile && <PulsanteCopia testo={m.contenuto} />}
    </section>
  );
}
