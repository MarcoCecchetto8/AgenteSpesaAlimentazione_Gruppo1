"""Prova con un vero server mcp-prodotti avviato in un sottoprocesso (marcata `integrazione`)."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from agente.config import Config
from agente.strumenti import apri_strumenti

pytestmark = pytest.mark.integrazione

RADICE = Path(__file__).resolve().parent.parent
CATALOGO = RADICE / "tests" / "dati" / "catalogo_piccolo.json"


def porta_libera() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def porta_server():
    porta = porta_libera()
    env = {**os.environ, "CATALOGO_PATH": str(CATALOGO), "MCP_PRODOTTI_PORTA": str(porta)}
    processo = subprocess.Popen([sys.executable, "-m", "mcp_prodotti.server"], cwd=RADICE, env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        fine = time.time() + 15
        while time.time() < fine:
            try:
                with socket.create_connection(("127.0.0.1", porta), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.2)
        else:
            pytest.fail("il server mcp-prodotti non è partito in 15 secondi")
        yield porta
    finally:
        processo.terminate()
        try:
            processo.wait(timeout=5)
        except subprocess.TimeoutExpired:
            processo.kill()


async def test_integrazione_mcp_prodotti(porta_server):
    config = Config.da_env({"MCP_PRODOTTI_URL": f"http://127.0.0.1:{porta_server}/mcp",
                            "MCP_LINEE_GUIDA_URL": "http://127.0.0.1:1/mcp"})
    async with apri_strumenti(config) as strumenti:
        nomi = [t["function"]["name"] for t in strumenti.tools_openai]
        assert sorted(nomi) == ["cerca_prodotto", "confronta_prodotti", "verifica_allergeni"]
        assert strumenti.non_disponibili == ["cerca_linee_guida"]
        esito = await strumenti.esegui("cerca_prodotto", '{"nome": "oro saiwa"}')
        assert esito.esito == "ok"
        assert "Oro Saiwa" in esito.sintesi
        errore = await strumenti.esegui(
            "verifica_allergeni", '{"codice_a_barre": "0000000000000", "allergeni": ["latte"]}')
        assert errore.esito == "errore" and errore.sintesi is None and errore.errore
        # errore di validazione dell'SDK (testo libero): arriva comunque come esito "errore"
        sdk = await strumenti.esegui("verifica_allergeni", '{"codice_a_barre": 5}')
        assert sdk.esito == "errore" and sdk.errore
