"""Test di confronta_prodotti (C-T04, COM-06)."""
from pathlib import Path

import pytest

from mcp_prodotti.catalogo import carica_catalogo
from mcp_prodotti.confronto import confronta_prodotti, confronta_su_prodotti
from mcp_prodotti.errori import ErroreStrumento

CATALOGO = Path(__file__).parent / "dati" / "catalogo_piccolo.json"


def rec(codice, zuccheri=None, sale=1.0, nutriscore=None):
    return {"codice_a_barre": codice, "nome": codice, "marca": None, "categoria": "biscotti",
            "nutriscore": nutriscore,
            "energia_kcal": 400.0, "grassi_g": 10.0, "zuccheri_g": zuccheri,
            "sale_g": sale, "proteine_g": 6.0}


def test_confronto_minimo_massimo_differenza():
    r = confronta_su_prodotti([rec("A", 20), rec("B", 25)])
    z = r["confronto"]["zuccheri_g"]
    assert z["minimo"] == {"codice_a_barre": "A", "valore": 20}
    assert z["massimo"] == {"codice_a_barre": "B", "valore": 25}
    assert z["differenza"] == 5
    assert z["esclusi"] == []
    assert r["esito"] == "ok"
    assert r["unita"] == "per 100 g (per 100 ml nelle bevande)"
    assert [p["codice_a_barre"] for p in r["prodotti"]] == ["A", "B"]


def test_valore_mancante_escluso():
    r = confronta_su_prodotti([rec("A", 1, sale=None), rec("B", 1, sale=0.5), rec("C", 1, sale=0.7)])
    s = r["confronto"]["sale_g"]
    assert s["esclusi"] == [{"codice_a_barre": "A", "motivo": "dato assente"}]
    assert s["minimo"]["codice_a_barre"] == "B"
    assert s["massimo"]["codice_a_barre"] == "C"


def test_meno_di_due_valori():
    r = confronta_su_prodotti([rec("A", None), rec("B", 3)])
    z = r["confronto"]["zuccheri_g"]
    assert z["minimo"] is None and z["massimo"] is None and z["differenza"] is None
    assert [e["codice_a_barre"] for e in z["esclusi"]] == ["A"]


def test_parita_vince_il_primo():
    z = confronta_su_prodotti([rec("A", 5), rec("B", 5)])["confronto"]["zuccheri_g"]
    assert z["minimo"]["codice_a_barre"] == "A" and z["massimo"]["codice_a_barre"] == "A"
    assert z["differenza"] == 0


def test_ordine_nutriscore():
    r = confronta_su_prodotti([rec("C", nutriscore="c"), rec("A", nutriscore="a"),
                               rec("E", nutriscore="e"), rec("N", nutriscore=None)])
    n = r["confronto"]["nutriscore"]
    assert n["ordine"] == ["A", "C", "E"]
    assert n["esclusi"] == [{"codice_a_barre": "N", "motivo": "dato assente"}]


@pytest.fixture
def conn():
    return carica_catalogo(CATALOGO)


def test_confronto_su_catalogo(conn):
    r = confronta_prodotti(conn, ["8000000000001", "8000000000003"])
    assert r["confronto"]["zuccheri_g"]["differenza"] == 2.5
    assert r["confronto"]["nutriscore"]["ordine"] == ["8000000000003", "8000000000001"]


@pytest.mark.parametrize("codici", [
    ["8000000000001"],
    [str(8000000000001 + i) for i in range(6)],
    ["8000000000001", " 8000000000001"],
    ["8000000000001", ""],
    ["8000000000001", 5],
    "8000000000001",
])
def test_numero_codici_non_valido(conn, codici):
    with pytest.raises(ErroreStrumento) as e:
        confronta_prodotti(conn, codici)
    assert e.value.codice == "parametri_non_validi"


def test_codici_inesistenti(conn):
    with pytest.raises(ErroreStrumento) as e:
        confronta_prodotti(conn, ["8000000000001", "1111", "2222"])
    assert e.value.codice == "prodotto_non_trovato"
    assert "1111" in e.value.messaggio and "2222" in e.value.messaggio
