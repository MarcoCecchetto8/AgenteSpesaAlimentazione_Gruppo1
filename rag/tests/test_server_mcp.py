"""Test d'integrazione del server MCP con un vero client MCP (Streamable HTTP).

Richiede l'indice di produzione e LM Studio con il modello di embedding: senza, il test viene saltato.
Avvia `python -m rag.server_mcp` (porta 8002) in un processo separato.
"""

import asyncio
import json
import socket
import subprocess
import sys
import time

import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from rag import config, vettori

URL = "http://127.0.0.1:8002/mcp"


def _servizi_pronti() -> bool:
    try:
        vettori.embedding_query("prova")
        return vettori.collezione().count() > 0
    except Exception:
        return False


@pytest.fixture(scope="module")
def server():
    if not _servizi_pronti():
        pytest.skip("LM Studio o indice di produzione non disponibili")
    processo = subprocess.Popen([sys.executable, "-m", "rag.server_mcp"], cwd=config.CARTELLA_RAG.parent,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):  # attesa della porta, al massimo ~10 s
        try:
            socket.create_connection(("127.0.0.1", 8002), timeout=0.1).close()
            break
        except OSError:
            time.sleep(0.1)
    yield
    processo.terminate()
    processo.wait(timeout=10)


def _chiama(argomenti: dict):
    async def chiamata():
        async with streamable_http_client(URL) as (lettura, scrittura, _):
            async with ClientSession(lettura, scrittura) as sessione:
                await sessione.initialize()
                strumenti = (await sessione.list_tools()).tools
                assert [s.name for s in strumenti] == ["cerca_linee_guida"]
                assert '"13"' in strumenti[0].description  # la descrizione elenca le direttive ammesse
                return await sessione.call_tool("cerca_linee_guida", argomenti)
    risultato = asyncio.run(chiamata())
    return risultato.isError, json.loads(risultato.content[0].text)


def test_chiamata_ok(server):
    errore, dati = _chiama({"query": "Con quale frequenza è opportuno consumare dolci?"})
    assert not errore and dati["esito"] == "ok" and dati["direttiva"] is None
    assert 1 <= len(dati["risultati"]) <= 4
    primo = dati["risultati"][0]
    assert primo["documento"] == "Linee guida per una sana alimentazione (CREA 2018)"
    assert primo["chunk_id"].startswith("crea2018-d") and primo["url"].endswith(f"#page={primo['pagina']}")


def test_filtro_numero_convertito(server):
    errore, dati = _chiama({"query": "Quanto sale al massimo si dovrebbe consumare al giorno?", "direttiva": 7})
    assert not errore and dati["esito"] == "ok" and dati["direttiva"] == "7"
    assert {r["direttiva"] for r in dati["risultati"]} == {"7"}


def test_direttiva_inesistente(server):
    errore, dati = _chiama({"query": "Quanto sale al giorno?", "direttiva": "20"})
    assert errore and dati["codice"] == "direttiva_inesistente" and '"13"' in dati["messaggio"]


def test_fuori_tema_vuoto(server):
    errore, dati = _chiama({"query": "Qual è la ricetta della carbonara?"})
    assert not errore and dati["esito"] == "vuoto" and dati["risultati"] == [] and dati["motivo"]
