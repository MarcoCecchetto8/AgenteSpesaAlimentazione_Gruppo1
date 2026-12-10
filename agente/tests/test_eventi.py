"""Test del formato degli eventi SSE e del ping (contratto app-agente)."""
import asyncio
import json
import time

from agente.errori import MESSAGGI
from agente.eventi import flusso_con_ping, formatta_evento

CODICI = {
    "richiesta_non_valida", "lm_studio_non_raggiungibile", "modello_non_trovato",
    "caricamento_modello_fallito", "contesto_superato", "lm_studio_errore",
    "lm_studio_interrotto", "risposta_vuota", "risposta_modello_non_valida",
    "limite_iterazioni", "tempo_esaurito", "errore_interno_agente",
}


def test_formato_evento():
    testo = formatta_evento("fase", {"nome": "è"}, ts_ms=5)
    assert testo.startswith("event: fase\ndata: ")
    assert testo.endswith("\n\n")
    righe = testo.split("\n")
    assert righe[1].startswith("data: ")
    dati = json.loads(righe[1][len("data: "):])
    assert dati == {"nome": "è", "ts_ms": 5}
    assert isinstance(dati["ts_ms"], int)


def test_ts_ms_sempre_intero(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: 1234.5678)
    dati_in = {"a": 1}
    dati = json.loads(formatta_evento("x", dati_in).split("\n")[1][6:])
    assert dati["ts_ms"] == 1234567 and isinstance(dati["ts_ms"], int)
    dati = json.loads(formatta_evento("x", dati_in, ts_ms=7.9).split("\n")[1][6:])
    assert dati["ts_ms"] == 7 and isinstance(dati["ts_ms"], int)
    assert dati_in == {"a": 1}


async def test_ping_dopo_silenzio():
    coda = asyncio.Queue()
    primo = await anext(flusso_con_ping(coda, 0.05))
    assert "event: ping" in primo


async def test_fine_coda_chiude_flusso():
    coda = asyncio.Queue()
    await coda.put(("fase", {"n": 1}))
    await coda.put(None)
    uscita = [e async for e in flusso_con_ping(coda, 1)]
    assert len(uscita) == 1 and uscita[0].startswith("event: fase\n")


def test_messaggi_dodici_codici():
    assert set(MESSAGGI) == CODICI
