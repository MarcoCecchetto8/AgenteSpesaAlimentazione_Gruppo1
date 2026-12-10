"""Test del servizio HTTP (contratto app <-> agente, spec § 8): /health, /models, /chat in SSE.

Niente modello e niente rete: LM Studio e strumenti sono finti, le richieste
passano da `httpx.ASGITransport`.
"""
import asyncio
import json
import logging
from dataclasses import replace

import httpx
import pytest

from agente.config import Config
from agente.errori import ErroreAgente
from agente.server import crea_app, valida_richiesta
from tests.finti import Lento, LMStudioFinto, StrumentiFinti, apri_con, pezzi_testo

MODELLO = "modello-di-prova"


def configurazione(**modifiche) -> Config:
    return replace(Config.da_env({}), **modifiche)


def corpo(**modifiche) -> dict:
    dati = {
        "versione": "0.1",
        "modello": MODELLO,
        "livello_ragionamento": "off",
        "messaggi": [{"ruolo": "utente", "contenuto": "Ciao"}],
    }
    dati.update(modifiche)
    return dati


def client(lm, config=None, strumenti=None) -> httpx.AsyncClient:
    app = crea_app(config or configurazione(), lm, apri_con(strumenti or StrumentiFinti({})))
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://agente")


def eventi(testo: str) -> list[tuple[str, dict]]:
    risultato = []
    for blocco in testo.split("\n\n"):
        if not blocco.strip():
            continue
        righe = blocco.split("\n")
        dati = json.loads(righe[1].removeprefix("data: "))
        assert isinstance(dati["ts_ms"], int)
        risultato.append((righe[0].removeprefix("event: "), dati))
    return risultato


# ---------------------------------------------------------------------------
# /health e /models
# ---------------------------------------------------------------------------


async def test_health_senza_lm_studio():
    lm = LMStudioFinto([], errore_elenco=ErroreAgente("lm_studio_non_raggiungibile"))
    async with client(lm) as c:
        r = await c.get("/health")
    assert r.status_code == 200
    assert r.json() == {"stato": "ok"}


async def test_models_ok():
    elenco = {"models": [{"type": "llm", "key": "m1", "display_name": "M1", "loaded_instances": [],
                          "capabilities": {"trained_for_tool_use": True}}]}
    async with client(LMStudioFinto([], elenco=elenco)) as c:
        r = await c.get("/models")
    assert r.status_code == 200
    modelli = r.json()["modelli"]
    assert [m["id"] for m in modelli] == ["m1"]


async def test_models_lm_studio_spento_503():
    lm = LMStudioFinto([], errore_elenco=ErroreAgente("lm_studio_non_raggiungibile"))
    async with client(lm) as c:
        r = await c.get("/models")
    assert r.status_code == 503
    errore = r.json()["errore"]
    assert errore["codice"] == "lm_studio_non_raggiungibile"
    assert errore["messaggio"]


# ---------------------------------------------------------------------------
# valida_richiesta
# ---------------------------------------------------------------------------


def test_valida_richiesta_ok_e_chiavi_extra_ignorate():
    assert valida_richiesta(corpo(extra=1))["modello"] == MODELLO
    assert valida_richiesta(corpo(livello_ragionamento=None))["livello_ragionamento"] is None


@pytest.mark.parametrize("cattivo", [
    [], "x", None,
    corpo(versione="0.2"),
    corpo(modello=""),
    corpo(modello=3),
    corpo(livello_ragionamento="altissimo"),
    corpo(livello_ragionamento=[]),
    corpo(livello_ragionamento={}),
    corpo(livello_ragionamento=3),
    corpo(messaggi=[{"ruolo": [], "contenuto": "x"}]),
    corpo(messaggi=[{"ruolo": {}, "contenuto": "x"}]),
    corpo(versione=[]),
    corpo(modello=[]),
    corpo(messaggi=[]),
    corpo(messaggi="ciao"),
    corpo(messaggi=["ciao"]),
    corpo(messaggi=[{"ruolo": "sistema", "contenuto": "x"}]),
    corpo(messaggi=[{"ruolo": "utente", "contenuto": 3}]),
    corpo(messaggi=[{"ruolo": "utente", "contenuto": "a"}, {"ruolo": "assistente", "contenuto": "b"}]),
])
def test_valida_richiesta_non_valida(cattivo):
    with pytest.raises(ErroreAgente) as e:
        valida_richiesta(cattivo)
    assert e.value.codice == "richiesta_non_valida"


def test_valida_richiesta_senza_livello_non_valida():
    dati = corpo()
    del dati["livello_ragionamento"]
    with pytest.raises(ErroreAgente):
        valida_richiesta(dati)


# ---------------------------------------------------------------------------
# /chat: richieste non valide
# ---------------------------------------------------------------------------


async def chat(c, contenuto) -> httpx.Response:
    return await c.post("/chat", content=contenuto, headers={"Content-Type": "application/json"})


async def test_chat_json_rotto_200_con_error():
    async with client(LMStudioFinto([])) as c:
        r = await chat(c, "{")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    ev = eventi(r.text)
    assert len(ev) == 1 and ev[0][0] == "error"
    assert ev[0][1]["codice"] == "richiesta_non_valida"


async def test_chat_versione_sbagliata():
    async with client(LMStudioFinto([])) as c:
        r = await chat(c, json.dumps(corpo(versione="9")))
    assert r.status_code == 200
    assert [(t, d["codice"]) for t, d in eventi(r.text)] == [("error", "richiesta_non_valida")]


async def test_chat_ultimo_non_utente():
    messaggi = [{"ruolo": "utente", "contenuto": "a"}, {"ruolo": "assistente", "contenuto": "b"}]
    async with client(LMStudioFinto([])) as c:
        r = await chat(c, json.dumps(corpo(messaggi=messaggi)))
    assert r.status_code == 200
    assert [(t, d["codice"]) for t, d in eventi(r.text)] == [("error", "richiesta_non_valida")]


# ---------------------------------------------------------------------------
# /chat: turno
# ---------------------------------------------------------------------------


async def test_chat_flusso_completo():
    lm = LMStudioFinto([pezzi_testo("Buongiorno.")])
    async with client(lm) as c:
        r = await chat(c, json.dumps(corpo()))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["cache-control"] == "no-cache"
    tipi = [t for t, _ in eventi(r.text)]
    assert tipi[-1] == "done"
    assert "text_delta" in tipi and "error" not in tipi
    assert tipi.index("text_delta") < tipi.index("done")


async def test_chat_ping_durante_attesa():
    lm = LMStudioFinto([Lento(pezzi_testo("Ciao."), attesa_s=0.3)])
    async with client(lm, configurazione(intervallo_ping_s=0.05)) as c:
        r = await chat(c, json.dumps(corpo()))
    tipi = [t for t, _ in eventi(r.text)]
    assert "ping" in tipi
    assert tipi.index("ping") < tipi.index("text_delta")


async def test_chat_annullata_chiude_il_turno():
    """Il client cade a meta turno: il task del turno viene cancellato e lo stream di LM Studio chiuso."""
    lm = LMStudioFinto([Lento(pezzi_testo("Ciao."), attesa_s=30)])
    app = crea_app(configurazione(intervallo_ping_s=0.05), lm, apri_con(StrumentiFinti({})))
    risposta = None

    async def invia(messaggio):
        nonlocal risposta
        if messaggio["type"] == "http.response.start":
            risposta = messaggio

    corpo_json = json.dumps(corpo()).encode()
    ricevuto = False

    async def ricevi():
        nonlocal ricevuto
        if not ricevuto:
            ricevuto = True
            return {"type": "http.request", "body": corpo_json, "more_body": False}
        await asyncio.sleep(0.3)  # poi il client cade
        return {"type": "http.disconnect"}

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST",
             "path": "/chat", "raw_path": b"/chat", "query_string": b"", "scheme": "http",
             "headers": [(b"content-type", b"application/json")], "server": ("agente", 80),
             "client": ("test", 1), "root_path": ""}
    await asyncio.wait_for(app(scope, ricevi, invia), 5)
    assert risposta is not None and risposta["status"] == 200
    for _ in range(50):  # il task cancellato chiude lo stream
        if lm.flussi_chiusi:
            break
        await asyncio.sleep(0.05)
    assert lm.flussi_aperti == 1
    assert lm.flussi_chiusi == 1


async def test_lifespan_chiude_lm_studio():
    lm = LMStudioFinto([])
    app = crea_app(configurazione(), lm, apri_con(StrumentiFinti({})))
    async with app.router.lifespan_context(app):
        assert not lm.chiuso
    assert lm.chiuso


CORPI_ANOMALI = [
    "[]", "null", "3", '"x"', "{}", "ÿþ",
    json.dumps(corpo(livello_ragionamento=[])),
    json.dumps(corpo(livello_ragionamento={})),
    json.dumps(corpo(messaggi=[{"ruolo": [], "contenuto": "x"}])),
    json.dumps(corpo(messaggi=[None])),
    "[" * 100000,
]


@pytest.mark.parametrize("anomalo", CORPI_ANOMALI)
async def test_chat_corpi_anomali_sempre_200(anomalo):
    async with client(LMStudioFinto([])) as c:
        r = await chat(c, anomalo.encode("latin-1"))
    assert r.status_code == 200
    assert [(t, d["codice"]) for t, d in eventi(r.text)] == [("error", "richiesta_non_valida")]


async def test_chat_turno_che_solleva_chiude_con_error(monkeypatch, caplog):
    async def guasto(*args, **kwargs):
        raise RuntimeError("segreto della conversazione")

    monkeypatch.setattr("agente.server.esegui_turno", guasto)
    caplog.set_level(logging.INFO)
    async with client(LMStudioFinto([])) as c:
        r = await chat(c, json.dumps(corpo()))
    assert r.status_code == 200
    ev = eventi(r.text)
    assert [(t, d["codice"]) for t, d in ev] == [("error", "errore_interno_agente")]
    assert "segreto" not in r.text
    assert "RuntimeError" in caplog.text
    assert "segreto della conversazione" not in caplog.text


async def test_chat_disconnessione_prima_del_primo_evento():
    """Il client cade subito: nessun turno resta vivo e ogni stream aperto su LM Studio e chiuso."""
    lm = LMStudioFinto([Lento(pezzi_testo("Ciao."), attesa_s=30)])
    app = crea_app(configurazione(), lm, apri_con(StrumentiFinti({})))
    corpo_json = json.dumps(corpo()).encode()
    passi = 0

    async def ricevi():
        nonlocal passi
        passi += 1
        if passi == 1:
            return {"type": "http.request", "body": corpo_json, "more_body": False}
        return {"type": "http.disconnect"}

    async def invia(messaggio):
        pass

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST",
             "path": "/chat", "raw_path": b"/chat", "query_string": b"", "scheme": "http",
             "headers": [(b"content-type", b"application/json")], "server": ("agente", 80),
             "client": ("test", 1), "root_path": ""}
    await asyncio.wait_for(app(scope, ricevi, invia), 5)
    await asyncio.sleep(0.2)
    assert lm.flussi_aperti == lm.flussi_chiusi
    assert not [t for t in asyncio.all_tasks() if "turno" in repr(t.get_coro())]
