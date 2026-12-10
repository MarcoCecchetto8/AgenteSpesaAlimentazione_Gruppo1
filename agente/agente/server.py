"""Servizio HTTP dell'agente: /health, /models, /chat in SSE (contratto app-agente, spec § 8)."""
import asyncio
import contextlib
import json
import logging
from contextlib import asynccontextmanager
from typing import AsyncContextManager, Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from agente.config import Config
from agente.errori import ErroreAgente
from agente.eventi import flusso_con_ping, formatta_evento
from agente.grafo import esegui_turno
from agente.lmstudio import LMStudio, converti_modelli
from agente.strumenti import Strumenti, apri_strumenti

log = logging.getLogger(__name__)

LIVELLI = {"off", "low", "medium", "high", "on"}
INTESTAZIONI_SSE = {"Cache-Control": "no-cache"}


def valida_richiesta(corpo: object) -> dict:
    """Controlla il corpo di /chat (contratto). Le chiavi in più si ignorano."""
    def non_valida() -> ErroreAgente:
        return ErroreAgente("richiesta_non_valida")

    if not isinstance(corpo, dict):
        raise non_valida()
    if corpo.get("versione") != "0.1":
        raise non_valida()
    modello = corpo.get("modello")
    if not isinstance(modello, str) or not modello:
        raise non_valida()
    livello = corpo.get("livello_ragionamento", "assente")
    if not (livello is None or (isinstance(livello, str) and livello in LIVELLI)):
        raise non_valida()
    messaggi = corpo.get("messaggi")
    if not isinstance(messaggi, list) or not messaggi:
        raise non_valida()
    for m in messaggi:
        if not isinstance(m, dict) or m.get("ruolo") not in ("utente", "assistente"):
            raise non_valida()
        if not isinstance(m.get("contenuto"), str):
            raise non_valida()
    if messaggi[-1]["ruolo"] != "utente":
        raise non_valida()
    return corpo


def _risposta_sse(flusso) -> StreamingResponse:
    return StreamingResponse(flusso, media_type="text/event-stream", headers=INTESTAZIONI_SSE)


async def _solo_errore(codice: str):
    yield formatta_evento("error", {"codice": codice, "messaggio": ErroreAgente(codice).messaggio})


def crea_app(config: Config, lm: LMStudio,
             apri: Callable[[Config], AsyncContextManager[Strumenti]]) -> FastAPI:
    @asynccontextmanager
    async def vita(_app: FastAPI):
        yield
        await lm.aclose()

    app = FastAPI(lifespan=vita)

    @app.get("/health")
    async def health():
        return {"stato": "ok"}

    @app.get("/models")
    async def models():
        try:
            return {"modelli": converti_modelli(await lm.elenco_grezzo())}
        except ErroreAgente as e:
            return JSONResponse({"errore": {"codice": e.codice, "messaggio": e.messaggio}}, status_code=503)

    @app.post("/chat")
    async def chat(request: Request):
        # Sempre 200 in SSE, anche con corpo non valido: l'app legge l'esito dagli eventi.
        try:
            richiesta = valida_richiesta(json.loads(await request.body()))
        except (ValueError, RecursionError, ErroreAgente):  # JSON rotto o troppo annidato, corpo non valido
            return _risposta_sse(_solo_errore("richiesta_non_valida"))

        coda: asyncio.Queue = asyncio.Queue()

        async def emetti(tipo: str, dati: dict) -> None:
            await coda.put((tipo, dati))

        async def turno() -> None:
            try:
                await esegui_turno(richiesta, config, lm, apri, emetti)
            except Exception as e:  # rete di sicurezza: il flusso deve chiudersi con `error`
                # Il messaggio dell'eccezione puo contenere testo della conversazione: solo il tipo a ERROR.
                log.error("Errore imprevisto nel turno: %s", type(e).__name__)
                log.debug("Dettaglio", exc_info=True)
                await emetti("error", {"codice": "errore_interno_agente",
                                       "messaggio": ErroreAgente("errore_interno_agente").messaggio})
            finally:
                await coda.put(None)

        async def flusso():
            # Il task nasce qui: se il client cade prima che il flusso parta, non nasce affatto.
            task = asyncio.create_task(turno())
            try:
                async for evento in flusso_con_ping(coda, config.intervallo_ping_s):
                    yield evento
            finally:
                # Client caduto (CancelledError) o flusso finito: il turno non deve restare vivo.
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

        return _risposta_sse(flusso())

    return app


# Per uvicorn: `uvicorn agente.server:app`. Nessuna chiamata di rete all'importazione.
_config = Config.da_env()
logging.basicConfig(level=_config.livello_log)
app = crea_app(_config, LMStudio(_config.lm_studio_url, temperatura=_config.temperatura), apri_strumenti)
