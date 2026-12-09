"""Test sul catalogo vero versionato in data/off/catalogo.json (C-O01, C-O04, C-O06)."""
import json
from pathlib import Path

from mcp_prodotti.allergeni import verifica_allergeni
from mcp_prodotti.catalogo import carica_catalogo, carica_nomi_allergeni
from script.scarica_catalogo import ESCLUSI, PRODOTTI_PER_I_TEST, TAG_ALLERGENI_UE, USER_AGENT

PERCORSO = Path(__file__).resolve().parents[2] / "data" / "off" / "catalogo.json"
PERCORSO_DIZIONARIO = PERCORSO.parent / "allergeni_off.json"
CATALOGO = json.loads(PERCORSO.read_text(encoding="utf-8"))
CODICI = [p["code"] for p in CATALOGO["prodotti"]]


def test_almeno_50_prodotti():
    assert len(CATALOGO["prodotti"]) >= 50


def test_quattro_categorie():
    assert {p["categoria"] for p in CATALOGO["prodotti"]} == {"biscotti", "cereali", "yogurt", "bevande"}


def test_intestazione():
    assert CATALOGO["user_agent"] == USER_AGENT
    assert CATALOGO["licenza"].startswith("Open Database License")
    assert CATALOGO["fonte"].startswith("Open Food Facts")


def test_codici_unici():
    assert len(CODICI) == len(set(CODICI))


def test_casi_per_i_test_presenti():
    categoria_di = {p["code"]: p["categoria"] for p in CATALOGO["prodotti"]}
    for codice, categoria in PRODOTTI_PER_I_TEST:
        assert categoria_di.get(codice) == categoria, codice


def test_esclusi_assenti():
    for codice in ESCLUSI:
        assert codice not in CODICI


def test_dizionario_con_i_14_allergeni():
    dizionario = json.loads(PERCORSO_DIZIONARIO.read_text(encoding="utf-8"))
    assert set(dizionario["allergeni"]) == set(TAG_ALLERGENI_UE)
    assert dizionario["allergeni"]["en:nuts"]["fr"] == "fruits à coque"


def test_tag_non_standard_letto_col_dizionario():
    # Cruesli Chocolat noir: tracce solo in «en:Fruits à coque» (senza en:nuts), spec § 6.3
    conn = carica_catalogo(PERCORSO, carica_nomi_allergeni(PERCORSO_DIZIONARIO))
    voce = verifica_allergeni(conn, "3168930010906", ["frutta a guscio"])["allergeni"][0]
    assert voce["esito"] == "tracce" and voce["campo"] == "traces_tags"


def test_lattosio_sui_prodotti_senza_lattosio():
    # latte dichiarato senza lattosio (spec breve § 5.3): per il lattosio è incerto, per il latte no
    conn = carica_catalogo(PERCORSO, carica_nomi_allergeni(PERCORSO_DIZIONARIO))
    for codice, campo in (("8034066309120", "ingredients_text_it"), ("4056489258353", "ingredients_text")):
        lattosio, latte = verifica_allergeni(conn, codice, ["lattosio", "latte"])["allergeni"]
        assert lattosio["esito"] == "non verificabile" and lattosio["campo"] == campo, codice
        assert latte["esito"] == "presente", codice
