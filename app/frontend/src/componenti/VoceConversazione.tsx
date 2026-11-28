import { useEffect, useId, useRef, useState } from "react";
import type { ConversazioneSintesi } from "../api/tipi";
import { oraBreve } from "../stato/formato";
import { Icona } from "./Icona";

interface Props {
  conversazione: ConversazioneSintesi;
  aperta: boolean;
  // Nome leggibile del modello (es. "Gemma 4 E2B"), o l'id se l'elenco modelli non lo conosce.
  nomeModello: string | null;
  suApri: () => void;
  // Restituisce una promessa: se fallisce (es. 422) mostriamo il messaggio nella voce.
  suRinomina: (titolo: string) => Promise<void>;
  suElimina: () => void;
  // Parte del titolo trovata dalla ricerca della barra (UI-02), da evidenziare con <mark>.
  // Assente o null = nessuna ricerca in corso: il titolo si mostra intero.
  evidenzia?: { inizio: number; fine: number } | null;
}

// Stesse regole del backend (design §7, PATCH): titolo non vuoto dopo il trim, al massimo 100 caratteri.
// Restituisce il messaggio d'errore, oppure null se il titolo va bene.
export function validaTitolo(titolo: string): string | null {
  const pulito = titolo.trim();
  if (pulito === "") return "Il titolo non può essere vuoto";
  if (pulito.length > 100) return "Il titolo può avere al massimo 100 caratteri";
  return null;
}

type Modo = "riposo" | "azioni" | "conferma" | "rinomina";

export function VoceConversazione({ conversazione, aperta, nomeModello, suApri, suRinomina, suElimina, evidenzia }: Props) {
  // La voce è sempre la stessa <li>: cambia solo il contenuto, secondo il modo.
  // Tutto resta nel flusso normale della pagina (niente menu fluttuanti che escono dalla vista).
  const [modo, setModo] = useState<Modo>("riposo");
  const [bozza, setBozza] = useState(conversazione.titolo);
  const [errore, setErrore] = useState<string | null>(null);

  const voceRef = useRef<HTMLLIElement>(null);
  const puntiniRef = useRef<HTMLButtonElement>(null);
  const titoloRef = useRef<HTMLButtonElement>(null);
  const rinominaRef = useRef<HTMLButtonElement>(null);
  const annullaRef = useRef<HTMLButtonElement>(null);
  const campoRef = useRef<HTMLInputElement>(null);
  const idSuggerimento = useId();
  // Dopo il primo click su «Elimina» il pulsante si spegne: un doppio click manderebbe due DELETE.
  const [eliminando, setEliminando] = useState(false);
  // Modo attualmente mostrato (si aggiorna dopo ogni cambio, nell'effetto sotto): serve a capire
  // se un cambio è reale e, in salva(), se la rinomina è ancora aperta.
  // focusAlRiposo: dove rimettere il focus tornando a riposo (dopo un salvataggio: sul titolo).
  const modoMostrato = useRef<Modo>("riposo");
  const focusAlRiposo = useRef<"puntini" | "titolo" | "nessuno">("puntini");

  // Il focus segue il modo, così chi usa la tastiera non si ritrova perso.
  // Al primo disegno (riposo -> riposo) non tocchiamo il focus.
  useEffect(() => {
    if (modo === modoMostrato.current) return;
    modoMostrato.current = modo;
    if (modo === "azioni") rinominaRef.current?.focus();
    if (modo === "conferma") annullaRef.current?.focus();
    if (modo === "rinomina") {
      campoRef.current?.focus();
      campoRef.current?.select();
      // Sotto il campo c'è la riga dei tasti: sull'ultima voce non deve restare fuori vista.
      voceRef.current?.scrollIntoView?.({ block: "nearest" });
    }
    if (modo === "riposo") {
      // "nessuno" = click fuori: il focus resta dove l'utente ha cliccato.
      if (focusAlRiposo.current === "titolo") titoloRef.current?.focus();
      if (focusAlRiposo.current === "puntini") puntiniRef.current?.focus();
      focusAlRiposo.current = "puntini";
    }
  }, [modo]);

  // Click o fuoco fuori dalla voce = annulla (una sola voce trasformata alla volta). Ascoltiamo
  // solo quando la voce è trasformata. pointerdown (non click) così aprire «•••» su un'altra voce
  // chiude questa subito; focusin copre la tastiera (Tab verso un'altra voce). Non usiamo onBlur:
  // Safari non dà il focus ai pulsanti col click, e «✓» chiuderebbe la riga prima di salvare.
  useEffect(() => {
    if (modo === "riposo") return;
    function suFuori(e: Event) {
      if (voceRef.current?.contains(e.target as Node)) return;
      focusAlRiposo.current = "nessuno";
      setModo("riposo");
    }
    document.addEventListener("pointerdown", suFuori);
    document.addEventListener("focusin", suFuori);
    return () => {
      document.removeEventListener("pointerdown", suFuori);
      document.removeEventListener("focusin", suFuori);
    };
  }, [modo]);

  function iniziaRinomina() {
    setBozza(conversazione.titolo);
    setErrore(null);
    setModo("rinomina");
  }

  async function salva() {
    const problema = validaTitolo(bozza);
    if (problema !== null) {
      setErrore(problema);
      return; // restiamo in modifica
    }
    try {
      await suRinomina(bozza.trim());
      // Se nel frattempo un click fuori ha chiuso la rinomina, non c'è nulla da rifocalizzare
      // (e il ref non deve restare "titolo" per la prossima chiusura).
      if (modoMostrato.current !== "rinomina") return;
      focusAlRiposo.current = "titolo";
      setModo("riposo");
    } catch (e) {
      setErrore(e instanceof Error ? e.message : "Rinomina non riuscita");
    }
  }

  // Esc annulla in ogni modo. stopPropagation: su telefono il pannello ascolta Esc sulla
  // finestra; senza questo stop lo stesso Esc chiuderebbe anche il pannello.
  function suTasto(e: React.KeyboardEvent<HTMLLIElement>) {
    if (e.key === "Escape" && modo !== "riposo") {
      e.stopPropagation();
      setModo("riposo");
    }
  }

  function suTastoCampo(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter") void salva();
  }

  // Titolo in tre pezzi: prima, parte trovata (dentro <mark>), dopo. React mette il testo
  // così com'è (niente HTML costruito a mano), quindi un titolo con "<" non rompe nulla.
  const titolo = conversazione.titolo;
  const titoloMostrato = evidenzia ? (
    <>
      {titolo.slice(0, evidenzia.inizio)}
      <mark>{titolo.slice(evidenzia.inizio, evidenzia.fine)}</mark>
      {titolo.slice(evidenzia.fine)}
    </>
  ) : (
    titolo
  );

  return (
    <li
      ref={voceRef}
      className={aperta ? "voce voce-aperta" : "voce"}
      aria-current={aperta ? "true" : undefined}
      onKeyDown={suTasto}
    >
      {modo === "riposo" && (
        <>
          <button ref={titoloRef} className="voce-titolo" onClick={suApri}>
            <span className="troncato">{titoloMostrato}</span>
            <small className="troncato">
              {oraBreve(conversazione.aggiornata_il)}
              {nomeModello ? ` · ${nomeModello}` : ""}
            </small>
          </button>
          <button
            ref={puntiniRef}
            className="voce-menu-pulsante"
            aria-label="Menu conversazione"
            onClick={() => setModo("azioni")}
          >
            <Icona nome="puntini" />
          </button>
        </>
      )}

      {modo === "azioni" && (
        <div className="voce-azioni">
          <span className="troncato">{conversazione.titolo}</span>
          <button ref={rinominaRef} className="pulsante-icona" aria-label="Rinomina" onClick={iniziaRinomina}>
            <Icona nome="matita" />
          </button>
          <button
            className="pulsante-icona pericolo"
            aria-label="Elimina"
            onClick={() => {
              setEliminando(false);
              setModo("conferma");
            }}
          >
            <Icona nome="cestino" />
          </button>
          <button className="pulsante-icona" aria-label="Chiudi" onClick={() => setModo("riposo")}>
            <Icona nome="croce" />
          </button>
        </div>
      )}

      {modo === "conferma" && (
        <div className="voce-conferma" role="group" aria-label={`Eliminare la conversazione «${conversazione.titolo}»?`}>
          <span className="troncato">Eliminare?</span>
          <button ref={annullaRef} className="pulsante-testo" onClick={() => setModo("riposo")}>Annulla</button>
          <button
            className="pulsante-testo rosso"
            disabled={eliminando}
            onClick={() => {
              setEliminando(true);
              suElimina();
            }}
          >
            Elimina
          </button>
        </div>
      )}

      {modo === "rinomina" && (
        <>
          <div className="voce-rinomina">
            <input
              ref={campoRef}
              value={bozza}
              aria-label="Nuovo titolo"
              aria-describedby={idSuggerimento}
              onChange={(e) => setBozza(e.target.value)}
              onKeyDown={suTastoCampo}
            />
            <button className="pulsante-icona conferma-ok" aria-label="Salva" onClick={() => void salva()}>
              <Icona nome="spunta" />
            </button>
            <button className="pulsante-icona" aria-label="Annulla" onClick={() => setModo("riposo")}>
              <Icona nome="croce" />
            </button>
          </div>
          {errore !== null ? (
            <p id={idSuggerimento} className="suggerimento-voce errore-voce" role="alert">{errore}</p>
          ) : (
            <p id={idSuggerimento} className="suggerimento-voce">Invio per salvare · Esc per annullare</p>
          )}
        </>
      )}
    </li>
  );
}
