"""Test del server MCP mcp-prodotti, chiamate in-process (COM-03, COM-06)."""
import asyncio
import json
from pathlib import Path

import pytest

from mcp_prodotti import server

CATALOGO = Path(__file__).parent / "dati" / "catalogo_piccolo.json"


@pytest.fixture(autouse=True)
def catalogo_caricato():
    server.carica(CATALOGO)
    yield
    server.carica(CATALOGO)


def chiama(nome, argomenti):
    return asyncio.run(server.mcp.call_tool(nome, argomenti))


def test_server_elenca_tre_strumenti():
    strumenti = asyncio.run(server.mcp.list_tools())
    assert sorted(t.name for t in strumenti) == [
        "cerca_prodotto", "confronta_prodotti", "verifica_allergeni"]
    cerca = next(t for t in strumenti if t.name == "cerca_prodotto")
    assert list(cerca.inputSchema["properties"])[0] == "nome"


def test_server_successo_e_json():
    r = chiama("cerca_prodotto", {"codice_a_barre": "8000000000001"})
    assert not r.isError
    assert json.loads(r.content[0].text)["esito"] == "ok"


def test_server_errore_e_json():
    r = chiama("cerca_prodotto", {"nome": "a", "codice_a_barre": "1"})
    assert r.isError
    assert json.loads(r.content[0].text)["codice"] == "parametri_non_validi"


def test_server_confronta_prodotti():
    r = chiama("confronta_prodotti", {"codici_a_barre": ["8000000000001", "8000000000003"]})
    assert json.loads(r.content[0].text)["confronto"]["zuccheri_g"]["differenza"] == 2.5


def test_server_senza_catalogo():
    server.carica(CATALOGO.parent / "non_esiste.json")
    for nome, args in [("cerca_prodotto", {"nome": "x"}),
                       ("verifica_allergeni", {"codice_a_barre": "1", "allergeni": ["latte"]}),
                       ("confronta_prodotti", {"codici_a_barre": ["1", "2"]})]:
        r = chiama(nome, args)
        assert r.isError
        assert json.loads(r.content[0].text)["codice"] == "catalogo_non_disponibile"


def test_server_errore_interno(monkeypatch):
    def guasto(*a, **k):
        raise RuntimeError("segreto")
    monkeypatch.setattr(server, "cerca_prodotto_catalogo", guasto)
    r = chiama("cerca_prodotto", {"nome": "x"})
    dati = json.loads(r.content[0].text)
    assert r.isError and dati["codice"] == "errore_interno_strumento"
    assert "segreto" not in r.content[0].text


def test_porta_predefinita_e_da_ambiente(monkeypatch):
    import importlib
    monkeypatch.delenv("MCP_PRODOTTI_PORTA", raising=False)
    assert importlib.reload(server).mcp.settings.port == 8001
    monkeypatch.setenv("MCP_PRODOTTI_PORTA", "9123")
    assert importlib.reload(server).mcp.settings.port == 9123
    monkeypatch.delenv("MCP_PRODOTTI_PORTA")
    importlib.reload(server)


def test_server_carica_il_dizionario_degli_allergeni(tmp_path):
    cat = tmp_path / "c.json"
    cat.write_text(json.dumps({"prodotti": [{
        "code": "1", "product_name": "Biscotto", "allergens_tags": ["en:gluten"],
        "traces_tags": ["en:Fruits à coque"], "ingredients_text_it": "farina"}]}), encoding="utf-8")
    diz = tmp_path / "a.json"
    diz.write_text(json.dumps({"allergeni": {"en:nuts": {"fr": "fruits à coque"}}}), encoding="utf-8")
    server.carica(cat, diz)
    r = chiama("verifica_allergeni", {"codice_a_barre": "1", "allergeni": ["frutta a guscio"]})
    assert json.loads(r.content[0].text)["allergeni"][0]["esito"] == "tracce"


def test_server_dizionario_mancante_avvisa_e_continua(tmp_path, caplog):
    with caplog.at_level("WARNING", logger="mcp-prodotti"):
        server.carica(CATALOGO, tmp_path / "non_esiste.json")
    assert "dizionario" in caplog.text.lower()
    assert server._stato["errore"] is None


def test_descrizione_allergeni_cita_la_spiegazione():
    assert "spiegazione" in server.DESCRIZIONE_ALLERGENI
    assert "presente o assente" in server.DESCRIZIONE_ALLERGENI


def test_descrizione_allergeni_nomi_dell_utente():
    """Fase 2, tc-05c: i modelli trasformavano «lattosio» in «latte» → «presente» invece di «non verificabile»."""
    assert "come li ha scritti l'utente" in server.DESCRIZIONE_ALLERGENI
    assert "«lattosio»" in server.DESCRIZIONE_ALLERGENI
    assert '["latte", "nocciole"]' not in server.DESCRIZIONE_ALLERGENI
