"""Il ciclo dell'agente: grafo LangGraph e turno completo (COM-02, COM-05, COM-06).

Spec § 8.4 (sequenza degli eventi), § 10 (grafo), ADR-017. Il grafo ha tre nodi:

    START ─(tempo?)─> modello ─instrada─> strumenti ─(tempo?)─> modello ...
                         │       │
                         │       └──────> chiusura ──> END
                         └─ fine ──> END

- `modello`: una chiamata a LM Studio (testo e/o chiamate a strumenti);
- `strumenti`: esegue le chiamate in parallelo e conta un'iterazione;
- `chiusura`: ultima chiamata senza strumenti (`tool_choice="none"`) quando si
  raggiunge il massimo di iterazioni o di tempo.
La condizione di arresto e i limiti sono in `instrada`, che si legge da sola.
"""
import asyncio
import itertools
import json
import logging
import time
from typing import AsyncContextManager, Awaitable, Callable, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from agente.config import Config
from agente.cronologia import costruisci_messaggi, spazio_cronologia, stima_token, tronca
from agente.errori import MESSAGGI, ErroreAgente
from agente.fonti import scegli_fonti
from agente.lmstudio import (
    LMStudio,
    RispostaModello,
    formato_chiamata_testuale,
    leggi_stream,
    sembra_chiamata_testuale,
    traduci_livello,
)
from agente.metriche import Metriche
from agente.numeri import AVVISO_NUMERI, numeri_senza_fonte, testi_delle_fonti
from agente.prompt import CATEGORIE, prompt_sistema
from agente.strumenti import (ERRORE_CODICE, PROMEMORIA_LINGUA, PROMEMORIA_PATOLOGIA, Strumenti,
                              codice_non_ottenuto, codici_non_visti, codici_visti, con_promemoria,
                              nomina_patologia)

log = logging.getLogger(__name__)

Emetti = Callable[[str, dict], Awaitable[None]]

CHIUSURA = ("Hai raggiunto il limite di passaggi o di tempo: rispondi ora con quanto raccolto, "
            "dichiarando cosa manca.")
CORREZIONE_TESTUALE = ("La tua ultima risposta conteneva una chiamata a strumento scritta come testo: "
                       "usa il formato delle chiamate a strumento oppure rispondi in testo normale.")


class StatoTurno(TypedDict):
    messaggi: list[dict]               # messaggi per il modello (sistema, cronologia, strumenti del turno)
    iterazioni: int                    # giri di strumenti già eseguiti
    inizio: float                      # orologio all'inizio del turno (caricamento compreso)
    passaggi_linee_guida: list[dict]   # risultati di cerca_linee_guida del turno, per le fonti
    testo_finale: str                  # testo mandato all'utente come risposta
    ultima: RispostaModello | None     # ultima risposta del modello (None prima della prima chiamata)
    chiusura: bool                     # la risposta finale viene dalla chiamata di chiusura
    n_iniziali: int                    # quanti messaggi c'erano a inizio turno (sistema, cronologia, domanda)


# ---------------------------------------------------------------------------
# Instradamento (COM-02): funzioni pure di stato, configurazione e ora
# ---------------------------------------------------------------------------


def tempo_scaduto(stato: StatoTurno, config: Config, ora: float) -> bool:
    """Resta meno del margine per la chiusura?"""
    return ora - stato["inizio"] >= config.tempo_massimo_turno_s - config.margine_chiusura_s


def instrada(stato: StatoTurno, config: Config, ora: float) -> Literal["strumenti", "chiusura", "fine"]:
    """Dopo il nodo `modello`: le tre righe del § 10.2."""
    if not stato["ultima"].chiamate:
        return "fine"            # condizione di arresto: nessuna chiamata a strumenti
    if stato["iterazioni"] >= config.max_iterazioni or tempo_scaduto(stato, config, ora):
        return "chiusura"        # massimo di iterazioni o di tempo
    return "strumenti"


def prima_del_modello(stato: StatoTurno, config: Config, ora: float) -> Literal["modello", "chiusura"]:
    """Prima di ogni chiamata al modello: se il tempo sta finendo, direttamente la chiusura."""
    return "chiusura" if tempo_scaduto(stato, config, ora) else "modello"


# ---------------------------------------------------------------------------
# Piccoli aiuti
# ---------------------------------------------------------------------------


def _e_testuale(risposta: RispostaModello) -> bool:
    """Chiamata a strumento scritta come testo (non inviata all'utente) invece che in `tool_calls`."""
    return not risposta.chiamate and not risposta.testo_inviato and sembra_chiamata_testuale(risposta.testo)


def _argomenti(argomenti_json: str) -> dict:
    """Argomenti per `tool_start`: l'oggetto JSON nell'ordine del modello, `{}` se non leggibile."""
    try:
        valore = json.loads(argomenti_json)
    except ValueError:
        return {}
    return valore if isinstance(valore, dict) else {}


def _accoda_testo(testo_finale: str, risposta: RispostaModello) -> str:
    """Il testo inviato all'utente in questa chiamata si aggiunge al testo finale (per le fonti)."""
    if not risposta.testo_inviato:
        return testo_finale
    return testo_finale + ("\n\n" if testo_finale else "") + risposta.testo


def _messaggio_chiamate(risposta: RispostaModello) -> dict:
    """La risposta del modello con le chiamate, come va rimandata a LM Studio."""
    return {
        "role": "assistant",
        "content": risposta.testo or None,
        "tool_calls": [
            {"id": c.id, "type": "function", "function": {"name": c.nome, "arguments": c.argomenti_json}}
            for c in risposta.chiamate
        ],
    }


# ---------------------------------------------------------------------------
# Il grafo
# ---------------------------------------------------------------------------


def costruisci_grafo(lm: LMStudio, strumenti: Strumenti, config: Config, emetti: Emetti,
                     metriche: Metriche, modello: str, reasoning_effort: str | None,
                     contesto: int | None = None):
    """Grafo compilato con i nodi `modello`, `strumenti` e `chiusura` per un turno.

    `contesto`: token del modello caricato (§ 11.4); None = `CONTESTO_PREDEFINITO_TOKEN`.
    L'orologio è quello delle metriche, così tempi del turno e TTFT usano lo stesso.
    """
    orologio = metriche.orologio
    contesto = contesto or config.contesto_predefinito_token
    numeri = itertools.count(1)   # invocazione_id: inv-1, inv-2, ... in tutto il turno (§ 22)

    async def chiama(messaggi: list[dict], inizio: float, prima: bool,
                     tool_choice: str | None = None) -> RispostaModello:
        """Una chiamata al modello: controllo del contesto, scadenza del turno, eventi e metriche."""
        # Anche alla prima chiamata: dopo `tronca` passa sempre (la riserva copre la differenza),
        # nelle successive ferma i risultati degli strumenti che non ci stanno più (§ 11.4).
        if stima_token(messaggi) + stima_token(strumenti.tools_openai) > contesto:
            raise ErroreAgente("contesto_superato")
        # Scadenza rigida: nessuna chiamata va oltre inizio + TEMPO_MASSIMO_TURNO_S.
        resto_s = inizio + config.tempo_massimo_turno_s - orologio()
        if resto_s <= 0:
            raise ErroreAgente("tempo_esaurito")
        if not prima:
            await emetti("fase", {"fase": "ragionamento"})   # una riga per chiamata (ADR-006)
        metriche.inizio_chiamata()
        try:
            # Allo scadere la chiamata viene annullata; `leggi_stream` chiude comunque lo stream.
            async with asyncio.timeout(resto_s):
                pezzi = await lm.avvia_chat(modello, messaggi, strumenti.tools_openai, reasoning_effort, tool_choice)
                risposta = await leggi_stream(pezzi, emetti, ragionamento_aperto=not prima, orologio=orologio)
        except TimeoutError as e:
            raise ErroreAgente("tempo_esaurito") from e
        metriche.registra(risposta)
        return risposta

    async def nodo_modello(stato: StatoTurno) -> dict:
        messaggi = stato["messaggi"]
        risposta = await chiama(messaggi, stato["inizio"], prima=stato["ultima"] is None)
        if _e_testuale(risposta):
            # Un solo nuovo tentativo con un'istruzione correttiva; non conta come iterazione.
            # Nel log solo formato e modello, mai il testo della conversazione.
            log.info("Chiamata a strumento scritta come testo (formato: %s, modello: %s): nuovo tentativo",
                     formato_chiamata_testuale(risposta.testo), modello)
            messaggi = messaggi + [{"role": "user", "content": CORREZIONE_TESTUALE}]
            risposta = await chiama(messaggi, stato["inizio"], prima=False)
            if _e_testuale(risposta):
                raise ErroreAgente("risposta_modello_non_valida")
        if not risposta.chiamate and not risposta.testo.strip():
            raise ErroreAgente("risposta_vuota")
        return {"messaggi": messaggi, "ultima": risposta,
                "testo_finale": _accoda_testo(stato["testo_finale"], risposta)}

    async def nodo_strumenti(stato: StatoTurno) -> dict:
        risposta = stato["ultima"]
        chiamate = risposta.chiamate
        ids = [f"inv-{next(numeri)}" for _ in chiamate]
        # Prima tutti i tool_start, poi l'esecuzione in parallelo (§ 10.1).
        for invocazione_id, c in zip(ids, chiamate):
            await emetti("tool_start", {"invocazione_id": invocazione_id, "nome": c.nome,
                                        "argomenti": _argomenti(c.argomenti_json)})

        visti = codici_visti(stato["messaggi"])
        patologia = nomina_patologia(stato["messaggi"])   # una volta per giro (spec § 5.12)

        async def esegui_una(invocazione_id, c):
            inventati = codici_non_visti(c.nome, _argomenti(c.argomenti_json), visti)
            if inventati:
                # Codice non ottenuto da cerca_prodotto né dall'utente: la chiamata non parte.
                log.info("%s: %s, chiamata non eseguita", c.nome, ERRORE_CODICE)
                esito = codice_non_ottenuto(inventati)
            else:
                esito = await strumenti.esegui(c.nome, c.argomenti_json)   # non solleva mai per errori dello strumento
            await emetti("tool_end", {"invocazione_id": invocazione_id, "nome": c.nome, "esito": esito.esito,
                                      "risultato_sintesi": esito.sintesi, "errore": esito.errore})
            # I promemoria sono solo per il modello: il tool_end per l'app resta com'è.
            esito = con_promemoria(esito, PROMEMORIA_LINGUA)   # sempre, prima della patologia
            return con_promemoria(esito, PROMEMORIA_PATOLOGIA) if patologia else esito

        # TaskGroup: se una chiamata solleva un'eccezione imprevista, le altre vengono annullate
        # (nessun tool_end dopo l'`error`); l'ExceptionGroup diventa `errore_interno_agente`.
        async with asyncio.TaskGroup() as gruppo:
            compiti = [gruppo.create_task(esegui_una(i, c)) for i, c in zip(ids, chiamate)]
        esiti = [compito.result() for compito in compiti]
        risultati = [{"role": "tool", "tool_call_id": c.id, "content": e.per_modello}
                     for c, e in zip(chiamate, esiti)]
        return {
            "messaggi": stato["messaggi"] + [_messaggio_chiamate(risposta)] + risultati,
            "iterazioni": stato["iterazioni"] + 1,
            "passaggi_linee_guida": stato["passaggi_linee_guida"] + [p for e in esiti for p in e.passaggi],
        }

    async def nodo_chiusura(stato: StatoTurno) -> dict:
        # Le ultime chiamate non eseguite non entrano: si riparte dai messaggi del giro precedente.
        # Il testo già mostrato all'utente in quella risposta (caso raro § 9.4) non torna al modello.
        messaggi = stato["messaggi"] + [{"role": "user", "content": CHIUSURA}]
        # Gli errori della chiamata (LM Studio, contesto, scadenza) escono col loro codice.
        risposta = await chiama(messaggi, stato["inizio"], prima=stato["ultima"] is None, tool_choice="none")
        if risposta.chiamate or not risposta.testo.strip() or _e_testuale(risposta):
            # Nessuna risposta utilizzabile: il codice dice quale limite è stato raggiunto.
            limite = stato["iterazioni"] >= config.max_iterazioni
            raise ErroreAgente("limite_iterazioni" if limite else "tempo_esaurito")
        return {"messaggi": messaggi, "ultima": risposta, "chiusura": True,
                "testo_finale": _accoda_testo(stato["testo_finale"], risposta)}

    def dopo_il_modello(stato: StatoTurno) -> str:
        return instrada(stato, config, orologio())

    def controlla_tempo(stato: StatoTurno) -> str:
        return prima_del_modello(stato, config, orologio())

    grafo = StateGraph(StatoTurno)
    grafo.add_node("modello", nodo_modello)
    grafo.add_node("strumenti", nodo_strumenti)
    grafo.add_node("chiusura", nodo_chiusura)
    grafo.add_conditional_edges(START, controlla_tempo, ["modello", "chiusura"])
    grafo.add_conditional_edges("modello", dopo_il_modello,
                                {"strumenti": "strumenti", "chiusura": "chiusura", "fine": END})
    grafo.add_conditional_edges("strumenti", controlla_tempo, ["modello", "chiusura"])
    grafo.add_edge("chiusura", END)
    return grafo.compile()


# ---------------------------------------------------------------------------
# Il turno completo (§ 8.4)
# ---------------------------------------------------------------------------


async def _prepara_ed_esegui(richiesta: dict, config: Config, lm: LMStudio,
                             apri: Callable[[Config], AsyncContextManager[Strumenti]],
                             emetti: Emetti, metriche: Metriche) -> StatoTurno:
    """Modello pronto, strumenti, cronologia e grafo; restituisce lo stato finale."""
    modello = richiesta["modello"]

    # 1. Il modello esiste ed è in memoria? (§ 9.2)
    stato_modello = await lm.stato(modello)
    if not stato_modello.esiste:
        raise ErroreAgente("modello_non_trovato")
    if not stato_modello.caricato:
        await emetti("fase", {"fase": "caricamento_modello"})
        await lm.carica(modello, config.contesto_caricamento_token)
        stato_modello = await lm.stato(modello)   # per leggere il contesto davvero caricato
    await emetti("fase", {"fase": "lettura_prompt"})
    contesto = stato_modello.contesto or config.contesto_predefinito_token

    # 2. Strumenti, prompt e cronologia troncata se serve (§ 10.1, § 11.4)
    async with apri(config) as strumenti:
        prompt = prompt_sistema(CATEGORIE, strumenti.non_disponibili)
        spazio = spazio_cronologia(contesto, [{"role": "system", "content": prompt}] + strumenti.tools_openai,
                                   config.riserva_turno_token)
        messaggi = tronca(costruisci_messaggi(prompt, richiesta["messaggi"]), spazio)

        # 3. Il ciclo modello <-> strumenti
        grafo = costruisci_grafo(lm, strumenti, config, emetti, metriche, modello,
                                 traduci_livello(richiesta.get("livello_ragionamento")), contesto)
        iniziale: StatoTurno = {
            "messaggi": messaggi, "iterazioni": 0, "inizio": metriche.t_turno,
            "passaggi_linee_guida": [], "testo_finale": "", "ultima": None, "chiusura": False,
            "n_iniziali": len(messaggi),
        }
        return await grafo.ainvoke(iniziale)


async def esegui_turno(richiesta: dict, config: Config, lm: LMStudio,
                       apri: Callable[[Config], AsyncContextManager[Strumenti]],
                       emetti: Emetti, orologio: Callable[[], float] = time.monotonic) -> None:
    """Un turno completo: termina sempre con `done` oppure con `error` (mai entrambi).

    `emetti(tipo, dati)` manda un evento all'app (il `ts_ms` lo aggiunge il server).
    `orologio` serve ai test; la cancellazione (app che chiude la connessione) non si cattura.
    """
    metriche = Metriche(orologio)
    metriche.inizio_turno()
    try:
        finale = await _prepara_ed_esegui(richiesta, config, lm, apri, emetti, metriche)
        # 4. Fonti citate (§ 12), metriche (§ 13), fine. Nei log solo conteggi, mai testi.
        log.info("Turno concluso: iterazioni %d, chiusura %s", finale["iterazioni"], finale["chiusura"])
        # Numeri della risposta non presenti in prompt, messaggi dell'utente, risultati degli strumenti
        # e risposte dei turni precedenti senza avviso (§ 5.12, § 5.13).
        if finale["testo_finale"]:
            senza_fonte = numeri_senza_fonte(finale["testo_finale"], testi_delle_fonti(finale["messaggi"], finale["n_iniziali"]))
            if senza_fonte:
                log.info("Numeri senza fonte nella risposta: %d", len(senza_fonte))
                await emetti("text_delta", {"testo": AVVISO_NUMERI})
        fonti, non_valide = scegli_fonti(finale["testo_finale"], finale["passaggi_linee_guida"])
        log.info("Fonti: passaggi ricevuti %d, citati %d, citazioni non valide %d",
                 len(finale["passaggi_linee_guida"]), len(fonti), non_valide)
        if fonti:
            await emetti("sources", {"fonti": fonti})
        await emetti("metrics", metriche.risultato())
        await emetti("done", {})
    except ErroreAgente as e:
        log.info("Turno concluso con errore %s", e.codice)
        await emetti("error", {"codice": e.codice, "messaggio": e.messaggio})
    except Exception as e:
        # Il messaggio dell'eccezione puo contenere testo della conversazione: solo il tipo a ERROR.
        while isinstance(e, BaseExceptionGroup) and e.exceptions:  # i task paralleli raggruppano gli errori
            e = e.exceptions[0]
        log.error("Errore interno dell'agente durante il turno: %s", type(e).__name__)
        log.debug("Dettaglio", exc_info=True)
        await emetti("error", {"codice": "errore_interno_agente", "messaggio": MESSAGGI["errore_interno_agente"]})
