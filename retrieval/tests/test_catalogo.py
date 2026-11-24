"""Test della normalizzazione dei prodotti Open Food Facts e del catalogo salvato."""

import json
import sqlite3

import pytest

from retrieval.catalog.fetch_off import PERCORSO_DB, normalizza


def test_prodotto_completo():
    grezzo = {"code": "123", "product_name_it": "Biscotti", "brands": "Marca A, Marca B",
              "nutriscore_grade": "D", "nutriments": {"energy-kcal_100g": "480", "sugars_100g": 22.456},
              "allergens_tags": ["en:gluten"], "traces_tags": [], "ingredients_text_it": "farina"}
    p = normalizza(grezzo, "biscotti")
    assert p["marca"] == "Marca A" and p["nutriscore"] == "d"
    assert p["energia_kcal"] == 480.0 and p["zuccheri"] == 22.46 and p["sale"] is None
    assert json.loads(p["allergeni"]) == ["en:gluten"] and json.loads(p["tracce"]) == []


def test_allergeni_senza_ingredienti_non_verificabili():
    # lista vuota ma nessun ingrediente: non sappiamo nulla -> NULL, mai "assente"
    p = normalizza({"code": "1", "product_name": "X", "allergens_tags": []}, "yogurt")
    assert p["allergeni"] is None and p["tracce"] is None


def test_prodotto_senza_nome_scartato():
    assert normalizza({"code": "1"}, "yogurt") is None


@pytest.mark.skipif(not PERCORSO_DB.exists(), reason="catalogo non ancora creato")
def test_catalogo_salvato():
    with sqlite3.connect(PERCORSO_DB) as conn:
        assert conn.execute("SELECT COUNT(*) FROM prodotti").fetchone()[0] >= 50
        categorie = {r[0] for r in conn.execute("SELECT DISTINCT categoria FROM prodotti")}
    assert 3 <= len(categorie) <= 4
