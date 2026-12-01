"""Test delle funzioni pure dello script del catalogo (senza rete)."""
import json
from pathlib import Path

import httpx
import pytest

from script import scarica_catalogo
from script.scarica_catalogo import (
    CAMPI_OFF,
    MAX_TENTATIVI,
    USER_AGENT,
    ErroreNonRiprovabile,
    _richiedi,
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
    assert {"code", "categoria", "nutriments"} <= set(r)
    assert "images" not in r
    assert r["categoria"] == "biscotti"


def test_campo_assente_resta_assente():
    r = riduci_prodotto(grezzi()[2], "biscotti")
    assert "allergens_tags" not in r
    assert "traces_tags" not in r


def test_nutrimenti_ridotti_alle_cinque_chiavi():
    r = riduci_prodotto(grezzi()[0], "biscotti")
    assert "energy_100g" not in r["nutriments"]  # chiave extra tolta
    assert r["nutriments"]["fat_100g"] == 22  # chiave voluta tenuta
    assert "proteins_100g" not in r["nutriments"]  # mancante resta mancante
    r2 = riduci_prodotto(grezzi()[1], "biscotti")
    assert r2["nutriments"] == {"energy-kcal_100g": 500, "proteins_100g": 6}
    r3 = riduci_prodotto(
        {"code": "7", "product_name": "X", "nutriments": {"carbohydrates_100g": 1, "salt_100g": 0.1}}, "x"
    )
    assert r3["nutriments"] == {"salt_100g": 0.1}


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


def test_codice_numerico_diventa_testo_senza_spazi():
    assert riduci_prodotto({"code": 123, "product_name": "X"}, "x")["code"] == "123"
    assert riduci_prodotto({"code": " 456 ", "product_name": "X"}, "x")["code"] == "456"


# --- _richiedi: decisioni sui tentativi, con risposte finte (senza rete) ---

@pytest.fixture
def attese(monkeypatch):
    """Sostituisce time.sleep e ne registra le attese."""
    lista = []
    monkeypatch.setattr(scarica_catalogo.time, "sleep", lista.append)
    return lista


def client_finto(risposte: list) -> tuple[httpx.Client, list]:
    """Client che restituisce in ordine le risposte (o solleva le eccezioni) date;
    finite le risposte, ripete l'ultima."""
    chiamate = []

    def gestore(richiesta):
        chiamate.append(richiesta)
        r = risposte[min(len(chiamate), len(risposte)) - 1]
        if isinstance(r, Exception):
            raise r
        return r

    return httpx.Client(transport=httpx.MockTransport(gestore)), chiamate


def test_richiedi_ritenta_su_429_e_poi_riesce(attese):
    client, chiamate = client_finto([httpx.Response(429), httpx.Response(200, json={"products": []})])
    assert _richiedi(client, "http://x", {}, "products") == {"products": []}
    assert len(chiamate) == 2 and len(attese) == 1


def test_richiedi_ritenta_su_errore_di_rete(attese):
    client, chiamate = client_finto([httpx.ConnectError("giu"), httpx.Response(200, json={"products": []})])
    _richiedi(client, "http://x", {}, "products")
    assert len(chiamate) == 2


def test_richiedi_404_si_ferma_subito(attese):
    client, chiamate = client_finto([httpx.Response(404)])
    with pytest.raises(ErroreNonRiprovabile):
        _richiedi(client, "http://x", {}, "product")
    assert len(chiamate) == 1 and attese == []


def test_richiedi_200_non_json_e_ritentato(attese):
    client, chiamate = client_finto([httpx.Response(200, text="<html>"), httpx.Response(200, json={"product": {}})])
    assert _richiedi(client, "http://x", {}, "product") == {"product": {}}
    assert len(chiamate) == 2


def test_richiedi_risposta_senza_la_chiave_attesa(attese):
    client, chiamate = client_finto([httpx.Response(200, json={"altro": 1})])
    with pytest.raises(ErroreNonRiprovabile):
        _richiedi(client, "http://x", {}, "products")
    assert len(chiamate) == 1


def test_richiedi_dopo_i_tentativi_solleva_e_non_dorme_in_fondo(attese):
    client, chiamate = client_finto([httpx.Response(503)])
    with pytest.raises(RuntimeError):
        _richiedi(client, "http://x", {}, "products")
    assert len(chiamate) == MAX_TENTATIVI
    assert len(attese) == MAX_TENTATIVI - 1


def test_richiedi_valore_null_conta_come_chiave_mancante(attese):
    client, chiamate = client_finto([httpx.Response(200, json={"products": None})])
    with pytest.raises(ErroreNonRiprovabile):
        _richiedi(client, "http://x", {}, "products")
    assert len(chiamate) == 1


def test_pausa_anche_dopo_una_richiesta_fallita(attese, monkeypatch, tmp_path):
    monkeypatch.setattr(scarica_catalogo, "CARTELLA_CACHE", tmp_path)
    client, chiamate = client_finto([httpx.Response(404), httpx.Response(200, json={"product": {"code": "2"}})])
    with pytest.raises(ErroreNonRiprovabile):
        scarica_catalogo._con_cache(client, "prodotto_1", "http://x", {}, "product")
    assert attese == [scarica_catalogo.PAUSA_SECONDI]  # pausa dopo il 404
    scarica_catalogo._con_cache(client, "prodotto_2", "http://x", {}, "product")
    assert attese == [scarica_catalogo.PAUSA_SECONDI] * 2
    assert not (tmp_path / "prodotto_1.json").exists()  # la risposta fallita non va in cache
    # dalla cache: nessuna richiesta e nessuna pausa
    scarica_catalogo._con_cache(client, "prodotto_2", "http://x", {}, "product")
    assert len(chiamate) == 2 and len(attese) == 2
