import { useEffect, useId, useRef, useState } from "react";
import type { ModelloAgente } from "../api/tipi";
import { etichettaLivello, LIVELLI_PENSIERO, livelloValido, nomeBreve } from "../stato/formato";
import { Icona } from "./Icona";

const TESTO_SENZA_STRUMENTI =
  "Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida.";
// Frase lunga: solo accanto alla pillola chiusa (ADR-004). Nel menu bastano le etichette brevi.
const TESTO_NON_CARICATO = "non in memoria: la prima risposta sarà più lenta";

interface Props {
  modelli: ModelloAgente[] | null; // null = elenco non ottenuto (agente giù)
  selezionato: string | null; // modello della conversazione (null = nessuno scelto)
  agenteRaggiungibile: boolean;
  disabilitato?: boolean; // per esempio mentre la conversazione sta generando
  livello: string | null; // livello di pensiero salvato nella conversazione
  onCambia: (modelloId: string) => void;
  onCambiaLivello: (livello: string) => void;
}

// Pillola del modello accanto al pulsante di invio (spec §7, ADR-004, ADR-010).
// Mostra "Gemma 4 · media" e al click apre un menu SOPRA di sé (la pillola sta in fondo
// allo schermo) con due sezioni: l'elenco dei modelli e i quattro livelli di pensiero.
//
// Perché l'elenco non è un <select>: i modelli senza tool calling devono essere visibili
// ma non selezionabili, e al click/Invio/Spazio devono SPIEGARE perché. Un'<option>
// `disabled` non riceve né click né fuoco, quindi la spiegazione non potrebbe mai
// comparire. Usiamo una piccola lista fatta a mano con `aria-disabled="true"`:
// per gli screen reader l'opzione risulta disattivata, ma resta un elemento
// normale che prende il fuoco e i click, e noi decidiamo cosa farne.
export function SelettoreModello({
  modelli, selezionato, agenteRaggiungibile, disabilitato = false, livello, onCambia, onCambiaLivello,
}: Props) {
  const [aperto, setAperto] = useState(false);
  // Il motivo mostrato dopo un tentativo su un modello disattivato.
  const [motivo, setMotivo] = useState<string | null>(null);
  const contenitore = useRef<HTMLDivElement>(null); // per capire se un click è "fuori"
  const pillola = useRef<HTMLButtonElement>(null); // per riportarci il fuoco alla chiusura
  const elenco = useRef<HTMLUListElement>(null);
  // id unici per collegare i titoli delle sezioni ai controlli (aria-labelledby).
  const id = useId();

  // All'apertura il fuoco va sul modello scelto (o sul primo): da tastiera si parte da lì
  // con Tab e Invio, senza dover cercare il menu. Con tanti modelli l'elenco scorre:
  // scrollIntoView con "nearest" porta in vista il modello scelto spostando l'elenco il
  // minimo indispensabile. Il "?." serve perché jsdom (i test) non ha scrollIntoView.
  useEffect(() => {
    if (!aperto || elenco.current === null) return;
    const scelto = elenco.current.querySelector<HTMLElement>('[aria-selected="true"]');
    const bersaglio = scelto ?? elenco.current.querySelector<HTMLElement>('[role="option"]');
    bersaglio?.focus();
    bersaglio?.scrollIntoView?.({ block: "nearest" });
  }, [aperto]);

  // Click fuori dal selettore: il menu si chiude. L'ascoltatore sta sul documento solo
  // finché il menu è aperto, e la funzione restituita lo toglie (pulizia dell'effetto).
  // pointerdown vale per mouse, dito e penna. Il fuoco NON torna alla pillola: l'utente
  // ha cliccato altrove (per esempio nel campo di testo) e il fuoco deve restare lì.
  useEffect(() => {
    if (!aperto) return;
    function suPressione(e: PointerEvent) {
      if (contenitore.current !== null && !contenitore.current.contains(e.target as Node)) {
        chiudi(false);
      }
    }
    document.addEventListener("pointerdown", suPressione);
    return () => document.removeEventListener("pointerdown", suPressione);
  }, [aperto]);

  // Se la pillola si spegne (generazione iniziata) con il menu aperto, lo chiudiamo davvero:
  // altrimenti `aperto` resterebbe true e il menu ricomparirebbe a fine generazione.
  useEffect(() => {
    if (disabilitato) chiudi(false);
  }, [disabilitato]);

  function chiudi(riportaFuoco: boolean) {
    setAperto(false);
    setMotivo(null);
    if (riportaFuoco) pillola.current?.focus();
  }

  // Senza elenco non sappiamo quali modelli esistano: niente menu e pillola spenta.
  // Se l'agente è irraggiungibile lo diciamo; se l'elenco è solo in arrivo, no.
  if (!agenteRaggiungibile || modelli === null) {
    return (
      <div className="selettore-modello">
        {!agenteRaggiungibile && <span className="avviso">Agente non raggiungibile</span>}
        {/* Agente vivo ma elenco non ottenuto (tipicamente LM Studio spento): senza
            questa nota la pillola resterebbe spenta senza spiegazione. */}
        {agenteRaggiungibile && modelli === null && <span className="avviso">Elenco modelli non disponibile</span>}
        <button type="button" className="pillola" disabled>
          <span className="troncato">{selezionato ?? "Scegli un modello"}</span>
        </button>
      </div>
    );
  }

  const corrente = modelli.find((m) => m.id === selezionato);
  // "Non più disponibile" ha senso solo con l'elenco in mano e un modello scelto.
  const assente = selezionato !== null && corrente === undefined;
  const nome = corrente !== undefined ? nomeBreve(corrente.nome) : (selezionato ?? "Scegli un modello");
  // Il livello compare solo se il modello ragiona (ADR-004 punto 2). livelloValido
  // trasforma "on" e null delle conversazioni vecchie in "medium" (ADR-010).
  const ragiona = corrente !== undefined && corrente.ragionamento !== null;
  const livelloMostrato = livelloValido(livello);
  // Durante la generazione il menu non si mostra, anche se era rimasto aperto.
  const menuVisibile = aperto && !disabilitato;

  function scegli(modello: ModelloAgente) {
    if (!modello.supporta_strumenti) {
      setMotivo(TESTO_SENZA_STRUMENTI); // spiega, ma NON cambia la selezione
      return;
    }
    // Stesso modello: niente cambio (App azzererebbe il livello di pensiero), solo chiusura.
    if (modello.id !== selezionato) onCambia(modello.id);
    chiudi(true);
  }

  return (
    // Esc chiude il menu da qualunque elemento interno e riporta il fuoco sulla pillola,
    // così chi usa la tastiera non si ritrova "da nessuna parte".
    <div
      className="selettore-modello"
      ref={contenitore}
      onKeyDown={(e) => {
        if (e.key === "Escape" && aperto) chiudi(true);
      }}
    >
      {assente && <span className="avviso">modello non più disponibile</span>}
      {/* Con il menu chiuso la frase lunga sta accanto alla pillola; con il menu aperto
          ogni opzione ha invece l'etichetta breve «in memoria» / «da caricare». */}
      {!menuVisibile && corrente !== undefined && !corrente.caricato && (
        <span className="nota">{TESTO_NON_CARICATO}</span>
      )}
      {/* Il testo sta in uno span .troncato: il "…" taglia il nome lungo e la freccia resta
          visibile. Il nome accessibile è il testo stesso, es. "Gemma 4 · media".
          Schema "disclosure" (pulsante che mostra/nasconde un pannello): aria-expanded dice se
          è aperto, aria-controls quale pannello comanda. Niente aria-haspopup: "true" vuol dire
          "menu", e il pannello NON è un role="menu" (contiene un elenco e un gruppo di pulsanti). */}
      <button
        ref={pillola}
        type="button"
        className="pillola"
        aria-expanded={menuVisibile}
        aria-controls={menuVisibile ? `${id}-menu` : undefined}
        disabled={disabilitato}
        onClick={() => (aperto ? chiudi(false) : setAperto(true))}
      >
        <span className="troncato">
          {nome}
          {/* Lo spazio sta FUORI dallo span: il calcolo del nome accessibile toglie gli
              spazi all'inizio di ogni elemento, e leggerebbe "Gemma 4· media". */}
          {ragiona && (
            <>
              {" "}
              <span className="pillola-livello">· {etichettaLivello(livelloMostrato)}</span>
            </>
          )}
        </span>
        <Icona nome="freccia-giu" />
      </button>
      {menuVisibile && (
        <div className="menu-modello" id={`${id}-menu`}>
          <p className="menu-titolo" id={`${id}-modello`}>
            Modello
          </p>
          <ul role="listbox" aria-labelledby={`${id}-modello`} className="elenco-modelli" ref={elenco}>
            {modelli.map((m) => (
              <li
                key={m.id}
                role="option"
                tabIndex={0} // raggiungibile con Tab, a differenza di un elemento `disabled`
                aria-selected={m.id === selezionato}
                aria-disabled={!m.supporta_strumenti}
                className={m.supporta_strumenti ? "opzione" : "opzione opzione-disattivata"}
                onClick={() => scegli(m)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault(); // lo Spazio altrimenti farebbe scorrere la pagina
                    scegli(m);
                  }
                }}
              >
                {/* Il modello scelto ha spunta, grassetto e fondo tenue: si riconosce anche dal proiettore.
                    Lo spazio della spunta c'è sempre, così i nomi restano allineati. */}
                <span className="opzione-segno">{m.id === selezionato && <Icona nome="spunta" />}</span>
                <span className="opzione-nome">{m.nome}</span>
                {/* Etichetta breve a destra, sulla stessa riga: tiene bassa ogni riga (spec §7). */}
                <small>{m.caricato ? "in memoria" : "da caricare"}</small>
              </li>
            ))}
          </ul>
          {motivo !== null && (
            <p role="status" className="avviso">
              {motivo}
            </p>
          )}
          {ragiona && (
            <>
              <p className="menu-titolo" id={`${id}-pensiero`}>
                Intensità di pensiero
              </p>
              {/* Quattro pulsanti veri: aria-pressed dice allo screen reader quale è attivo.
                  Il menu resta aperto dopo la scelta, così si vede subito il livello premuto. */}
              <div className="livelli" role="group" aria-labelledby={`${id}-pensiero`}>
                {LIVELLI_PENSIERO.map((l) => (
                  <button
                    key={l.valore}
                    type="button"
                    aria-pressed={l.valore === livelloMostrato}
                    onClick={() => onCambiaLivello(l.valore)}
                  >
                    {l.etichetta}
                  </button>
                ))}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
