"""Test delle funzioni pure dello script del catalogo (senza rete)."""
import json
from pathlib import Path

from script.scarica_catalogo import (
    CAMPI_OFF,
    USER_AGENT,
    componi_catalogo,
    riduci_prodotto,
    scegli_prodotti,
)

FILE = Path(__file__).parent / "dati" / "off_ricerca_biscotti.json"


def grezzi() -> list[dict]:
    return json.loads(FILE.read_text(encoding="utf-8"))["products"]


def test_riduci_tiene_solo_i_campi_e_aggiunge_categoria():
    r = riduci_prodotto(grezzi()[0], "biscotti")
    assert set(r) <= set(CAMPI_OFF + ["categoria"])
    assert "images" not in r
    assert r["categoria"] == "biscotti"


def test_campo_assente_resta_assente():
    r = riduci_prodotto(grezzi()[2], "biscotti")
    assert "allergens_tags" not in r
    assert "traces_tags" not in r


def test_nutrimenti_ridotti_alle_cinque_chiavi():
    r = riduci_prodotto(grezzi()[0], "biscotti")
    assert "energy_100g" not in r["nutriments"]
    assert "proteins_100g" not in r["nutriments"]
    assert r["nutriments"]["fat_100g"] == 22


def test_scarta_senza_codice_o_nome():
    assert riduci_prodotto({"code": "", "product_name": "X"}, "biscotti") is None
    assert riduci_prodotto({"product_name": "X"}, "biscotti") is None
    assert riduci_prodotto(grezzi()[3], "biscotti") is None
    assert riduci_prodotto({"code": "9", "product_name": "", "product_name_it": ""}, "x") is None


def test_scegli_salta_doppioni_e_rispetta_quanti():
    scelti = scegli_prodotti(grezzi(), "biscotti", 5, {"1"})
    codici = [p["code"] for p in scelti]
    assert "1" not in codici
    assert codici == ["2", "3"]
    assert len(scegli_prodotti(grezzi(), "biscotti", 1, set())) == 1


def test_componi_catalogo_intestazione():
    c = componi_catalogo([{"code": "1"}], "2026-12-01")
    assert c["user_agent"] == USER_AGENT
    assert c["licenza"].startswith("Open Database License")
    assert c["acquisito_il"] == "2026-12-01"
    assert c["script"] == "agente/script/scarica_catalogo.py"
    assert c["prodotti"] == [{"code": "1"}]
    assert "fonte" in c
