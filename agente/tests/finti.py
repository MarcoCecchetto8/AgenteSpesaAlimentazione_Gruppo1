"""Doppioni per i test: strumenti finti e LM Studio finto (niente rete, niente modello)."""
import asyncio
import json
from contextlib import asynccontextmanager

from openai.types.chat import ChatCompletionChunk

from agente.lmstudio import StatoModello
from agente.strumenti import EsitoStrumento, Strumenti


class StrumentiFinti(Strumenti):
    """Risposte programmabili per nome: un EsitoStrumento oppure una funzione (argomenti_json -> EsitoStrumento)."""

    def __init__(self, risposte: dict, tools_openai: list[dict] | None = None,
                 non_disponibili: list[str] | None = None):
        super().__init__(tools_openai or [], non_disponibili or [])
        self.risposte = risposte
        self.chiamate: list[tuple[str, str]] = []  # (nome, argomenti_json)
        self.aperti = 0   # quante volte `apri_con` li ha aperti
        self.chiusi = 0   # e quante volte li ha chiusi

    async def esegui(self, nome: str, argomenti_json: str) -> EsitoStrumento:
        self.chiamate.append((nome, argomenti_json))
        risposta = self.risposte.get(nome)
        if risposta is None:
            return await super().esegui(nome, argomenti_json)
        return risposta(argomenti_json) if callable(risposta) else risposta


def apri_con(strumenti: StrumentiFinti):
    """Al posto di `apri_strumenti`: restituisce sempre gli stessi strumenti finti e conta aperture e chiusure."""
    @asynccontextmanager
    async def apri(config):
        strumenti.aperti += 1
        try:
            yield strumenti
        finally:
            strumenti.chiusi += 1
    return apri


# ---------------------------------------------------------------------------
# Pezzi dello stream di LM Studio, già pronti per `leggi_stream`
# ---------------------------------------------------------------------------


def pezzo(delta: dict | None = None, usage: dict | None = None) -> ChatCompletionChunk:
    """Un pezzo dello stream; senza delta ha `choices` vuoto (come l'ultimo con usage)."""
    dati = {"id": "c1", "object": "chat.completion.chunk", "created": 0, "model": "m", "choices": []}
    if delta is not None:
        dati["choices"] = [{"index": 0, "delta": delta, "finish_reason": None}]
    if usage is not None:
        dati["usage"] = usage
    return ChatCompletionChunk.model_validate(dati)


def pezzi_testo(testo: str, pensiero: str | None = None, token: int = 5) -> list:
    """Una risposta finale: pensiero facoltativo, testo, ultimo pezzo con i token."""
    pezzi = []
    if pensiero:
        pezzi.append(pezzo({"reasoning_content": pensiero}))
    if testo:
        pezzi.append(pezzo({"content": testo}))
    pezzi.append(pezzo(usage={"completion_tokens": token, "prompt_tokens": 1, "total_tokens": token + 1}))
    return pezzi


def pezzi_chiamate(chiamate: list[tuple[str, object]], testo: str | None = None, token: int = 5) -> list:
    """Una risposta con chiamate a strumento: [(nome, argomenti)], argomenti dict o stringa già pronta."""
    pezzi = []
    if testo:
        pezzi.append(pezzo({"content": testo}))
    for indice, (nome, argomenti) in enumerate(chiamate):
        if not isinstance(argomenti, str):
            argomenti = json.dumps(argomenti, ensure_ascii=False)
        pezzi.append(pezzo({"tool_calls": [{
            "index": indice, "id": f"call_{indice}", "type": "function",
            "function": {"name": nome, "arguments": argomenti},
        }]}))
    pezzi.append(pezzo(usage={"completion_tokens": token, "prompt_tokens": 1, "total_tokens": token + 1}))
    return pezzi


class Lento:
    """Una risposta di `LMStudioFinto` che attende `attesa_s` secondi (tempo vero) prima di ogni pezzo."""

    def __init__(self, pezzi: list, attesa_s: float):
        self.pezzi = pezzi
        self.attesa_s = attesa_s


class FlussoFinto:
    """Lo stream di una chiamata: restituisce i pezzi e registra la chiusura su LM Studio finto."""

    def __init__(self, pezzi: list, lm: "LMStudioFinto", attesa_s: float = 0):
        self.pezzi = list(pezzi)
        self.lm = lm
        self.attesa_s = attesa_s

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.attesa_s:
            await asyncio.sleep(self.attesa_s)
        if not self.pezzi:
            raise StopAsyncIteration
        return self.pezzi.pop(0)

    async def aclose(self) -> None:
        self.lm.flussi_chiusi += 1


class LMStudioFinto:
    """LM Studio programmabile: stato del modello e risposte scritte a mano, una per chiamata.

    Ogni elemento di `risposte` è una lista di pezzi (vedi `pezzi_testo`,
    `pezzi_chiamate`), una risposta `Lento` oppure un'eccezione da sollevare in `avvia_chat`.
    """

    def __init__(self, risposte: list, stato: StatoModello | None = None,
                 errore_stato: Exception | None = None, prima_della_chiamata=None,
                 elenco: dict | None = None, errore_elenco: Exception | None = None):
        self.risposte = list(risposte)
        self._stato = stato or StatoModello(esiste=True, caricato=True, contesto=16384)
        self.errore_stato = errore_stato
        self.prima_della_chiamata = prima_della_chiamata  # funzione senza argomenti (es. far avanzare l'orologio)
        self.chiamate: list[dict] = []          # argomenti di ogni avvia_chat
        self.caricamenti: list[tuple[str, int]] = []
        self.flussi_aperti = 0
        self.flussi_chiusi = 0
        self.chiuso = False
        self.elenco = elenco if elenco is not None else {"models": []}
        self.errore_elenco = errore_elenco

    async def elenco_grezzo(self) -> dict:
        if self.errore_elenco is not None:
            raise self.errore_elenco
        return self.elenco

    async def stato(self, modello: str) -> StatoModello:
        if self.errore_stato is not None:
            raise self.errore_stato
        return self._stato

    async def carica(self, modello: str, contesto: int) -> None:
        self.caricamenti.append((modello, contesto))
        self._stato = StatoModello(esiste=True, caricato=True, contesto=contesto)

    async def avvia_chat(self, modello, messaggi, strumenti, reasoning_effort, tool_choice):
        self.chiamate.append({
            "modello": modello,
            "messaggi": [dict(m) for m in messaggi],
            "strumenti": strumenti,
            "reasoning_effort": reasoning_effort,
            "tool_choice": tool_choice,
        })
        if self.prima_della_chiamata is not None:
            self.prima_della_chiamata()
        if not self.risposte:
            raise AssertionError("LMStudioFinto: nessuna risposta programmata per questa chiamata")
        risposta = self.risposte.pop(0)
        if isinstance(risposta, Exception):
            raise risposta
        self.flussi_aperti += 1
        if isinstance(risposta, Lento):
            return FlussoFinto(risposta.pezzi, self, risposta.attesa_s)
        return FlussoFinto(risposta, self)

    async def aclose(self) -> None:
        self.chiuso = True
