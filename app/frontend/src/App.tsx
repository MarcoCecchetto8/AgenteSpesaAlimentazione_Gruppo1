import { useEffect, useReducer, useRef, useState } from "react";
import {
  creaConversazione,
  eliminaConversazione,
  elencoConversazioni,
  elencoModelli,
  ErroreApi,
  interrompiGenerazione,
  inviaMessaggio,
  leggiConversazione,
  modificaConversazione,
  salute,
} from "./api/client";
import type { ConversazioneSintesi, Salute } from "./api/tipi";

// Titolo che il backend dà a una conversazione senza messaggi (TITOLO_PREDEFINITO in titolo.rs).
const TITOLO_PREDEFINITO = "Nuova conversazione";
import { AvvisoEmbedding } from "./componenti/AvvisoEmbedding";
import { BarraLaterale } from "./componenti/BarraLaterale";
import { Icona } from "./componenti/Icona";
import { Mascotte } from "./componenti/Mascotte";
import { Presentazione, versioneIniziale, type VersionePresentazione } from "./componenti/Presentazione";
import { VistaChat } from "./componenti/VistaChat";
import { riduci, statoIniziale } from "./stato/app";
import { livelloDaNormalizzare } from "./stato/formato";
import { leggiPreferenza, salvaPreferenza, temaIniziale, type Tema } from "./stato/preferenze";

// Ogni quanto si ricarica la conversazione mentre il backend lavora senza di noi (design §8.2).
const INTERVALLO_RICARICA_MS = 2000;
// Ogni quanto si ricontrolla il modello di embedding in LM Studio (adr-032): basso costo,
// e la fascia sparisce da sola poco dopo che l'utente ha caricato il modello.
const INTERVALLO_EMBEDDING_MS = 30000;

// Lo stato dell'applicazione vive nel reducer (src/stato/app.ts); qui ci sono
// solo gli effetti (chiamate al backend) che mandano azioni al reducer.
export default function App() {
  const [stato, dispatch] = useReducer(riduci, statoIniziale);
  const { apertaId, generazioneAttiva, inStreaming } = stato;
  // Il controllore per interrompere la lettura dello stream in corso.
  const controllore = useRef<AbortController | null>(null);
  // Tema chiaro/scuro: parte da quello salvato o da quello del sistema (UI-01, UI-02).
  const [tema, setTema] = useState<Tema>(() =>
    temaIniziale(leggiPreferenza("tema"), window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false),
  );
  // Il tema è solo un attributo su <html>: i colori cambiano via CSS, senza toccare lo stato della chat.
  // L'effetto NON salva: al primo avvio il tema viene dal sistema (impostazione predefinita) e,
  // se lo salvassimo, dalla visita dopo l'app non seguirebbe più il sistema. Si salva solo
  // una preferenza SCELTA dall'utente, cioè al clic su sole/luna (scegliTema).
  useEffect(() => {
    document.documentElement.dataset.tema = tema;
  }, [tema]);
  function scegliTema(t: Tema) {
    setTema(t);
    salvaPreferenza("tema", t);
  }
  // Barra ridotta (solo icone, desktop): stessa regola del tema, si salva solo quando
  // l'utente usa il pulsante pannello, non all'avvio.
  const [barraRidotta, setBarraRidotta] = useState(() => leggiPreferenza("barra-ridotta") === "1");
  function alternaBarra() {
    const ridotta = !barraRidotta;
    setBarraRidotta(ridotta);
    salvaPreferenza("barra-ridotta", ridotta ? "1" : "0");
  }
  // Presentazione d'apertura: lunga la prima volta, breve dopo (UI-01). Null = non si mostra.
  // La `chiave` cambia a ogni «Rivedi»: con la stessa key React non rimonterebbe il componente
  // e l'animazione, già in corso o finita, non ripartirebbe da zero.
  const [presentazione, setPresentazione] = useState<{ versione: VersionePresentazione; chiave: number } | null>(() => ({
    versione: versioneIniziale(leggiPreferenza("presentazione-vista")),
    chiave: 0,
  }));
  // Letto una volta sola: chi ha il movimento ridotto lo ha anche durante la sessione.
  const [movimentoRidotto] = useState(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false);
  // Si salva all'AVVIO della lunga, non alla fine: chi ricarica la pagina a metà (o ha il
  // movimento ridotto, dove dura poco) non deve rivederla lunga la volta dopo.
  useEffect(() => {
    if (presentazione?.versione === "lunga") salvaPreferenza("presentazione-vista", "1");
  }, [presentazione]);
  function rivediPresentazione() {
    setPresentazione((precedente) => ({ versione: "lunga", chiave: (precedente?.chiave ?? 0) + 1 }));
  }
  // Pannello delle conversazioni aperto (conta solo su telefono, dove la barra è a scomparsa).
  const [barraAperta, setBarraAperta] = useState(false);
  const pulsanteMenu = useRef<HTMLButtonElement>(null);
  const eraAperta = useRef(false);
  // Alla chiusura (Esc, velo, scelta di una conversazione) il focus torna al pulsante menu:
  // il velo sparisce e il pannello esce di scena, altrimenti il focus andrebbe perso.
  useEffect(() => {
    if (eraAperta.current && !barraAperta) pulsanteMenu.current?.focus();
    eraAperta.current = barraAperta;
  }, [barraAperta]);

  // Modello di embedding del RAG: si chiede subito e poi ogni 30 s. Vive fuori dal reducer
  // perché non tocca la chat: serve solo alla fascia di avviso. Se la chiamata fallisce si
  // tiene l'ultimo valore (nessuna fascia finché non sappiamo nulla).
  const [embedding, setEmbedding] = useState<Pick<Salute, "embedding" | "modello_embedding"> | null>(null);
  useEffect(() => {
    let attivo = true;
    async function controlla() {
      try {
        const s = await salute();
        if (attivo) setEmbedding({ embedding: s.embedding, modello_embedding: s.modello_embedding });
      } catch {
        // Backend irraggiungibile per un attimo: si riprova al prossimo giro.
      }
    }
    void controlla();
    const timer = setInterval(() => void controlla(), INTERVALLO_EMBEDDING_MS);
    return () => {
      attivo = false;
      clearInterval(timer);
    };
  }, []);

  // All'avvio: elenco e stato del backend (c'è una generazione attiva?).
  // Le due chiamate sono indipendenti: se una fallisce l'altra conta lo stesso.
  // Il ref evita che in sviluppo (StrictMode esegue gli effetti due volte) si creino due chat nuove.
  const avvioFatto = useRef(false);
  useEffect(() => {
    if (avvioFatto.current) return;
    avvioFatto.current = true;
    elencoConversazioni()
      .then((conversazioni) => {
        dispatch({ tipo: "elenco_caricato", conversazioni });
        void apriChatNuova(conversazioni);
      })
      .catch((e: Error) => dispatch({ tipo: "errore", messaggio: e.message }));
    salute()
      .then((s) =>
        dispatch({ tipo: "salute", generazioneAttiva: s.generazione_attiva, agenteRaggiungibile: s.agente === "ok" }),
      )
      .catch(() => {});
  }, []);

  // Elenco modelli: all'avvio (apertaId è null) e a ogni cambio di conversazione, così
  // se in LM Studio è cambiato qualcosa lo vediamo (design §9). Se fallisce (502, rete)
  // l'agente è giù: selettori spenti, ma la chat resta usabile.
  useEffect(() => {
    let ancoraAperta = true;
    elencoModelli()
      .then((modelli) => ancoraAperta && dispatch({ tipo: "modelli", modelli }))
      .catch(() => ancoraAperta && dispatch({ tipo: "modelli_non_ottenuti" }));
    return () => {
      ancoraAperta = false;
    };
  }, [apertaId]);

  // Quando cambia la conversazione aperta: si legge il suo contenuto e si
  // interrompe l'eventuale stream della precedente (il backend prosegue e salva).
  useEffect(() => {
    if (apertaId === null) return;
    let ancoraAperta = true;
    leggiConversazione(apertaId)
      .then((conversazione) => {
        if (ancoraAperta) dispatch({ tipo: "caricata", conversazione });
      })
      .catch((e: Error) => dispatch({ tipo: "errore", messaggio: e.message }));
    return () => {
      ancoraAperta = false;
      controllore.current?.abort();
    };
  }, [apertaId]);

  // Il backend sta generando ma noi non leggiamo lo stream (pagina riaperta,
  // conversazione cambiata, connessione caduta): ogni 2 s chiediamo se ha finito
  // e, se la conversazione aperta è quella che genera, la ricarichiamo. Si ferma da solo quando
  // generazioneAttiva torna null; il cleanup spegne il timer a ogni cambio.
  useEffect(() => {
    if (generazioneAttiva === null || inStreaming) return;
    let attivo = true;
    const timer = setInterval(async () => {
      try {
        // Prima la salute, poi la conversazione: se la salute dice "finito", la
        // lettura successiva contiene già il testo definitivo.
        const s = await salute();
        // La conversazione si ricarica solo se è proprio quella che sta generando:
        // chi legge un'altra conversazione non deve vedersi la vista saltare in fondo.
        const conversazione = apertaId !== null && apertaId === generazioneAttiva ? await leggiConversazione(apertaId) : null;
        if (!attivo) return;
        if (conversazione !== null) dispatch({ tipo: "caricata", conversazione });
        dispatch({ tipo: "salute", generazioneAttiva: s.generazione_attiva, agenteRaggiungibile: s.agente === "ok" });
      } catch {
        // Rete assente per un attimo: si riprova al prossimo giro.
      }
    }, INTERVALLO_RICARICA_MS);
    return () => {
      attivo = false;
      clearInterval(timer);
    };
  }, [generazioneAttiva, inStreaming, apertaId]);

  // ADR-010: le conversazioni salvate prima dei quattro livelli possono avere "on" (o null)
  // con un modello che ragiona. La pillola le mostra come «media», quindi le salviamo come
  // "medium": così dal messaggio successivo l'agente riceve proprio il livello mostrato.
  // Niente ciclo: dopo il PATCH il livello è "medium" e la condizione diventa falsa; se il
  // PATCH fallisce le dipendenze non cambiano e l'effetto non riparte da solo. Si aspetta
  // la fine di ogni generazione e l'elenco modelli (senza, non sappiamo se il modello ragiona).
  const conversazioneAperta = stato.conversazioneAperta;
  useEffect(() => {
    if (generazioneAttiva !== null || conversazioneAperta === null || conversazioneAperta.id !== apertaId) return;
    if (livelloDaNormalizzare(conversazioneAperta, stato.modelli)) void cambiaLivello("medium");
    // Dipendenze scelte a mano: id, modello e livello della conversazione, non l'oggetto intero.
  }, [apertaId, conversazioneAperta?.id, conversazioneAperta?.modello_id, conversazioneAperta?.livello_ragionamento, stato.modelli, generazioneAttiva]);

  // All'avvio l'app si apre su una chat nuova (spec grafica v3 §6). Per non accumulare
  // conversazioni vuote a ogni apertura, se la più recente ha ancora il titolo predefinito e
  // nessun messaggio si riapre quella invece di crearne un'altra.
  async function apriChatNuova(conversazioni: ConversazioneSintesi[]) {
    const recente = conversazioni[0];
    if (recente !== undefined && recente.titolo === TITOLO_PREDEFINITO) {
      try {
        const c = await leggiConversazione(recente.id);
        if (c.messaggi.length === 0) {
          dispatch({ tipo: "aperta", id: recente.id });
          return;
        }
      } catch {
        // Lettura fallita: si crea una chat nuova, come se la recente non fosse vuota.
      }
    }
    await nuova();
  }

  async function nuova() {
    try {
      dispatch({ tipo: "creata", conversazione: await creaConversazione() });
      setBarraAperta(false);
    } catch (e) {
      dispatch({ tipo: "errore", messaggio: (e as Error).message });
    }
  }

  // Se fallisce, l'errore sale fino alla voce (che lo mostra accanto al campo).
  async function rinomina(id: string, titolo: string) {
    const aggiornata = await modificaConversazione(id, { titolo });
    dispatch({ tipo: "rinominata", id, titolo: aggiornata.titolo });
  }

  // Cambio di modello: PATCH immediato (vale dal messaggio successivo). Si imposta anche il
  // livello: "medium" se il nuovo modello ragiona (predefinito di ADR-010, uguale per tutti
  // i modelli), null se non ragiona. Lo stato si aggiorna con la risposta del server,
  // non con un valore calcolato prima dell'await.
  async function cambiaModello(modelloId: string) {
    if (apertaId === null) return;
    const nuovo = stato.modelli?.find((m) => m.id === modelloId);
    try {
      const c = await modificaConversazione(apertaId, {
        modello_id: modelloId,
        livello_ragionamento: nuovo?.ragionamento ? "medium" : null,
      });
      dispatch({ tipo: "conversazione_modificata", conversazione: c });
    } catch (e) {
      dispatch({ tipo: "errore", messaggio: (e as Error).message });
    }
  }

  async function cambiaLivello(livello: string) {
    if (apertaId === null) return;
    try {
      const c = await modificaConversazione(apertaId, { livello_ragionamento: livello });
      dispatch({ tipo: "conversazione_modificata", conversazione: c });
    } catch (e) {
      dispatch({ tipo: "errore", messaggio: (e as Error).message });
    }
  }

  async function elimina(id: string) {
    try {
      await eliminaConversazione(id);
      dispatch({ tipo: "eliminata", id });
    } catch (e) {
      dispatch({ tipo: "errore", messaggio: (e as Error).message });
    }
  }

  // Dopo la fine di una risposta: i dati definitivi vengono dal server
  // (ids veri, fonti con id, ordine dell'elenco aggiornato).
  async function ricarica(id: string) {
    try {
      dispatch({ tipo: "elenco_caricato", conversazioni: await elencoConversazioni() });
      dispatch({ tipo: "caricata", conversazione: await leggiConversazione(id) });
    } catch {
      // Non è grave: i dati già mostrati sono corretti, il prossimo caricamento li allinea.
    }
  }

  async function invia(testo: string) {
    if (apertaId === null) return;
    const id = apertaId;
    const mio = new AbortController();
    controllore.current = mio;
    dispatch({ tipo: "invio_iniziato", conversazioneId: id, testo });

    let fineRicevuta = false;
    try {
      await inviaMessaggio(
        id,
        testo,
        (evento) => {
          if (evento.tipo === "fine") fineRicevuta = true;
          dispatch({ tipo: "evento", conversazioneId: id, evento });
        },
        mio.signal,
      );
    } catch (e) {
      if (mio.signal.aborted) {
        // Cambio conversazione voluto dall'utente: non è un errore.
        dispatch({ tipo: "stream_abbandonato" });
      } else if (e instanceof ErroreApi) {
        // Rifiutato dal server prima dello stream (409, 422, ...).
        dispatch({ tipo: "invio_fallito" });
        dispatch({ tipo: "errore", messaggio: e.message });
        void ricarica(id);
        salute().then((s) => dispatch({ tipo: "salute", generazioneAttiva: s.generazione_attiva, agenteRaggiungibile: s.agente === "ok" })).catch(() => {});
      } else {
        dispatch({ tipo: "connessione_interrotta" }); // errore di rete a metà stream
      }
      return;
    }
    if (fineRicevuta) {
      dispatch({ tipo: "invio_terminato" });
      void ricarica(id);
    } else {
      // Il server ha chiuso senza `fine`: il backend sta forse ancora lavorando.
      dispatch({ tipo: "connessione_interrotta" });
    }
  }

  // Pulsante «Ferma». Non tocchiamo lo stato qui: la chiusura arriva come sempre dal
  // backend (nello stream, oppure col controllo periodico se non lo stiamo leggendo).
  // Un 409 vuol dire che la risposta è finita da sola nel frattempo: niente da segnalare.
  async function ferma() {
    if (apertaId === null) return;
    try {
      await interrompiGenerazione(apertaId);
    } catch (e) {
      if (!(e instanceof ErroreApi && e.stato === 409)) dispatch({ tipo: "errore", messaggio: (e as Error).message });
    }
  }

  return (
    <div className={barraRidotta ? "layout ridotta" : "layout"}>
      <BarraLaterale
        conversazioni={stato.conversazioni}
        apertaId={apertaId}
        modelli={stato.modelli}
        aperta={barraAperta}
        suChiudi={() => setBarraAperta(false)}
        suNuova={() => void nuova()}
        suApri={(id) => {
          dispatch({ tipo: "aperta", id });
          setBarraAperta(false);
        }}
        suRinomina={rinomina}
        suElimina={(id) => void elimina(id)}
        ridotta={barraRidotta}
        suRiduci={alternaBarra}
        suPresentazione={rivediPresentazione}
        tema={tema}
        suCambiaTema={scegliTema}
      />
      <main className="area-destra">
        <button
          ref={pulsanteMenu}
          className="pulsante-menu"
          aria-label="Apri elenco conversazioni"
          aria-expanded={barraAperta}
          onClick={() => setBarraAperta(true)}
        >
          <Icona nome="menu" />
        </button>
        {stato.errore !== null && (
          // Si chiude con la "x": è la soluzione più semplice e l'utente decide quando.
          <p className="errore-globale">
            <span>{stato.errore}</span>
            <button aria-label="Chiudi errore" onClick={() => dispatch({ tipo: "errore", messaggio: null })}>
              <Icona nome="croce" />
            </button>
          </p>
        )}
        {embedding !== null && <AvvisoEmbedding stato={embedding.embedding} modello={embedding.modello_embedding} />}
        {apertaId === null ? (
          <div className="vuoto">
            <Mascotte stato="ferma" />
            <p>Scegli una conversazione o creane una nuova.</p>
          </div>
        ) : (
          <VistaChat
            conversazioneId={apertaId}
            titolo={stato.conversazioni.find((c) => c.id === apertaId)?.titolo ?? ""}
            conversazione={stato.conversazioneAperta}
            modelli={stato.modelli}
            agenteRaggiungibile={stato.agenteRaggiungibile}
            onCambiaModello={(id) => void cambiaModello(id)}
            onCambiaLivello={(livello) => void cambiaLivello(livello)}
            messaggi={stato.messaggi}
            generazioneAttiva={generazioneAttiva}
            inStreaming={inStreaming}
            interrotta={stato.interrotta}
            suInvia={(testo) => void invia(testo)}
            suFerma={() => void ferma()}
          />
        )}
      </main>
      {presentazione !== null && (
        <Presentazione
          key={presentazione.chiave}
          versione={presentazione.versione}
          movimentoRidotto={movimentoRidotto}
          suFine={() => setPresentazione(null)}
        />
      )}
    </div>
  );
}
