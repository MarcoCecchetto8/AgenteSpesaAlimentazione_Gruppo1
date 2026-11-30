"""Test del catalogo in SQLite e di cerca_prodotto (C-O04, C-O05, C-T02)."""
import json
from pathlib import Path

import pytest

from mcp_prodotti.catalogo import (
    CATEGORIE_AMMESSE, carica_catalogo, cerca_prodotto, come_risultato, prodotto,
)
from mcp_prodotti.errori import ErroreStrumento
from mcp_prodotti.testo import normalizza

CATALOGO = Path(__file__).parent / "dati" / "catalogo_piccolo.json"


@pytest.fixture
def conn():
    return carica_catalogo(CATALOGO)


def test_normalizza():
    assert normalizza("  ORÒ   Saìwa ") == "oro saiwa"


def test_categorie_ammesse():
    assert CATEGORIE_AMMESSE == ("biscotti", "cereali", "yogurt", "bevande")


def test_carica_converte_nutriscore_non_valido(conn):
    assert prodotto(conn, "8000000000004")["nutriscore"] is None
    assert prodotto(conn, "8000000000001")["nutriscore"] == "c"


def test_valore_assente_e_null(conn):
    r = come_risultato(prodotto(conn, "8000000000005"))
    assert r["valori_100g"]["sale_g"] is None
    assert r["valori_100g"]["zuccheri_g"] == 28


def test_tag_assente_resta_null(conn):
    assert prodotto(conn, "8000000000004")["allergens_tags"] is None
    assert prodotto(conn, "8000000000003")["allergens_tags"] == "[]"


def test_nome_e_marca(conn):
    p = prodotto(conn, "8000000000001")
    assert p["marca"] == "Saiwa"
    assert prodotto(conn, "8000000000004")["nome"] == "Pavesini Classici"
    assert prodotto(conn, "0") is None


def test_file_mancante_catalogo_non_disponibile(tmp_path):
    with pytest.raises(ErroreStrumento) as e:
        carica_catalogo(tmp_path / "non_esiste.json")
    assert e.value.codice == "catalogo_non_disponibile"


def test_json_non_valido_catalogo_non_disponibile(tmp_path):
    f = tmp_path / "rotto.json"
    f.write_text("{non json", encoding="utf-8")
    with pytest.raises(ErroreStrumento) as e:
        carica_catalogo(f)
    assert e.value.codice == "catalogo_non_disponibile"


def test_cerca_per_codice_esatto(conn):
    r = cerca_prodotto(conn, None, "8000000000002", None)
    assert r["esito"] == "ok"
    assert [p["nome"] for p in r["prodotti"]] == ["Oro Saiwa Cacao"]


def test_cerca_per_nome_tutte_le_parole(conn):
    assert len(cerca_prodotto(conn, "oro saiwa", None, None)["prodotti"]) == 2
    assert len(cerca_prodotto(conn, "oro saiwa cacao", None, None)["prodotti"]) == 1


def test_cerca_per_nome_ignora_accenti_e_maiuscole(conn):
    a = cerca_prodotto(conn, "ORÒ SAÌWA", None, None)
    b = cerca_prodotto(conn, "oro saiwa", None, None)
    assert a == b


def test_categoria_filtra(conn):
    assert cerca_prodotto(conn, "oro saiwa", None, "cereali")["esito"] == "vuoto"


def test_esattamente_uno_tra_nome_e_codice(conn):
    for nome, codice in (("oro", "8000000000001"), (None, None), ("  ", "")):
        with pytest.raises(ErroreStrumento) as e:
            cerca_prodotto(conn, nome, codice, None)
        assert e.value.codice == "parametri_non_validi"


def test_categoria_sconosciuta(conn):
    with pytest.raises(ErroreStrumento) as e:
        cerca_prodotto(conn, "oro", None, "pizze")
    assert e.value.codice == "parametri_non_validi"
    assert "biscotti" in e.value.messaggio


def test_nessun_risultato_vuoto(conn):
    r = cerca_prodotto(conn, "caviale", None, None)
    assert r["esito"] == "vuoto"
    assert r["motivo"]


def test_troppe_corrispondenze(conn):
    r = cerca_prodotto(conn, "biscotti", None, None)
    assert r["esito"] == "troppe_corrispondenze"
    assert r["numero"] > 5
    assert len(r["esempi"]) == 5
    assert r["esempi"][0] == "Frollini Semplici · Dolcezze"


def test_piu_risultati_ok(conn):
    r = cerca_prodotto(conn, "dolcezze", None, None)
    assert r["esito"] == "ok" and len(r["prodotti"]) == 2


def _catalogo_modificato(tmp_path, modifica):
    """Copia del catalogo di prova, con `modifica(prodotti)` applicata alla lista."""
    dati = json.loads(CATALOGO.read_text(encoding="utf-8"))
    modifica(dati["prodotti"])
    f = tmp_path / "catalogo.json"
    f.write_text(json.dumps(dati), encoding="utf-8")
    return carica_catalogo(f)


def test_confine_cinque_ok_sei_troppe(tmp_path):
    sei = carica_catalogo(CATALOGO)  # 6 biscotti
    assert cerca_prodotto(sei, "biscotti", None, None)["esito"] == "troppe_corrispondenze"
    cinque = _catalogo_modificato(tmp_path, lambda p: p.pop(5))  # toglie un biscotto
    r = cerca_prodotto(cinque, "biscotti", None, None)
    assert r["esito"] == "ok" and len(r["prodotti"]) == 5


def test_esempi_senza_marca_non_scrivono_none(tmp_path):
    def senza_marca(prodotti):
        del prodotti[0]["brands"]
    conn = _catalogo_modificato(tmp_path, senza_marca)
    r = cerca_prodotto(conn, "biscotti", None, None)
    assert r["esito"] == "troppe_corrispondenze"
    assert "Oro Saiwa" in r["esempi"]
    assert not any("None" in e for e in r["esempi"])


def test_categoria_normalizzata_e_vuota(conn):
    assert cerca_prodotto(conn, "oro saiwa", None, "Biscotti")["esito"] == "ok"
    assert cerca_prodotto(conn, "oro saiwa", None, "  ")["esito"] == "ok"  # "non data"
    assert cerca_prodotto(conn, "oro saiwa", None, "BISCOTTI ")["esito"] == "ok"


def test_nome_senza_parole_utili(conn):
    with pytest.raises(ErroreStrumento) as e:
        cerca_prodotto(conn, "\u0301", None, None)  # solo un accento combinato
    assert e.value.codice == "parametri_non_validi"
