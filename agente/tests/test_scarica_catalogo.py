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


# --- Codici di riserva quando la ricerca non risponde ---

def test_codici_di_riserva_16_per_categoria():
    assert set(scarica_catalogo.CODICI_DI_RISERVA) == {"biscotti", "cereali", "yogurt", "bevande"}
    for codici in scarica_catalogo.CODICI_DI_RISERVA.values():
        assert len(codici) == 16 and len(set(codici)) == 16


def client_per_url(ricerca, prodotti: dict) -> tuple[httpx.Client, list]:
    """Client finto: `ricerca` e' la risposta alla ricerca; `prodotti` mappa codice -> risposta."""
    richieste = []

    def gestore(richiesta):
        richieste.append(str(richiesta.url))
        if richiesta.url.path.endswith("/search"):
            return ricerca
        codice = richiesta.url.path.rsplit("/", 1)[1]
        return prodotti.get(codice, httpx.Response(404))

    return httpx.Client(transport=httpx.MockTransport(gestore)), richieste


def prodotto_ok(codice: str) -> httpx.Response:
    return httpx.Response(200, json={"product": {"code": codice, "product_name": "P" + codice}})


def test_ricerca_fallita_usa_i_codici_di_riserva(attese, monkeypatch, tmp_path):
    monkeypatch.setattr(scarica_catalogo, "CARTELLA_CACHE", tmp_path)
    codici = scarica_catalogo.CODICI_DI_RISERVA["yogurt"]
    prodotti = {c: prodotto_ok(c) for c in codici if c != codici[1]}  # il secondo fallisce (404)
    client, richieste = client_per_url(httpx.Response(503), prodotti)
    gia_presi = {codici[0]}  # gia' preso: va saltato
    scelti = scarica_catalogo.prodotti_della_categoria(client, "yogurt", "en:yogurts", 5, gia_presi)
    assert [p["code"] for p in scelti] == codici[2:7]
    assert all(p["categoria"] == "yogurt" for p in scelti)
    assert not any(codici[0] in r for r in richieste)
    assert sum(1 for r in richieste if "/search" in r) == MAX_TENTATIVI
    assert any(codici[1] in r for r in richieste)  # provato, saltato


def test_ricerca_riuscita_non_usa_i_codici_di_riserva(attese, monkeypatch, tmp_path):
    monkeypatch.setattr(scarica_catalogo, "CARTELLA_CACHE", tmp_path)
    ricerca = httpx.Response(200, json={"products": grezzi()})
    client, richieste = client_per_url(ricerca, {})
    scelti = scarica_catalogo.prodotti_della_categoria(client, "biscotti", "en:biscuits", 10, set())
    assert [p["code"] for p in scelti] == ["1", "2", "3"]
    assert len(richieste) == 1 and "/search" in richieste[0]


def test_ricerca_fallita_senza_codici_di_riserva_solleva(attese, monkeypatch, tmp_path):
    monkeypatch.setattr(scarica_catalogo, "CARTELLA_CACHE", tmp_path)
    client, _ = client_per_url(httpx.Response(503), {})
    with pytest.raises(RuntimeError):
        scarica_catalogo.prodotti_della_categoria(client, "pasta", "en:pasta", 5, set())


# --- Esclusioni, controlli e ricerche mirate ---

def test_scegli_salta_i_codici_esclusi(monkeypatch):
    monkeypatch.setitem(scarica_catalogo.ESCLUSI, "2", "prova")
    codici = [p["code"] for p in scegli_prodotti(grezzi(), "biscotti", 5, set())]
    assert "2" not in codici and codici == ["1", "3"]


def test_esclusi_contiene_lo_yogurt_greco_rotto():
    assert "8017596079480" in scarica_catalogo.ESCLUSI
    assert scarica_catalogo.ESCLUSI["8017596079480"].strip()


def test_prodotto_singolo_gia_preso_o_escluso_non_chiama_la_rete(monkeypatch):
    def vietato(*args, **kwargs):
        raise AssertionError("nessuna chiamata attesa")

    monkeypatch.setattr(scarica_catalogo, "_con_cache", vietato)
    assert scarica_catalogo._prodotto_singolo(None, "111", "x", {"111"}) == []
    assert scarica_catalogo._prodotto_singolo(None, "8017596079480", "x", set()) == []


def test_scegli_con_controllo():
    solo_pari = lambda p: int(p["code"]) % 2 == 0
    scelti = scegli_prodotti(grezzi(), "biscotti", 5, set(), controllo=solo_pari)
    assert [p["code"] for p in scelti] == ["2"]
    # lo scartato dal controllo non va in gia_presi
    presi: set[str] = set()
    scegli_prodotti(grezzi(), "biscotti", 5, presi, controllo=solo_pari)
    assert presi == {"2"}


NUTRIMENTI_COMPLETI = {chiave: 1.5 for chiave in scarica_catalogo.CHIAVI_NUTRIMENTI}


def test_senza_ingredienti_con_valori_caso_vero():
    f = scarica_catalogo.senza_ingredienti_con_valori
    assert f({"nutriments": dict(NUTRIMENTI_COMPLETI)}) is True
    # testo fatto di soli spazi: conta come assente
    assert f({"nutriments": dict(NUTRIMENTI_COMPLETI), "ingredients_text_it": "  ", "ingredients_text": ""}) is True


def test_senza_ingredienti_con_valori_casi_falsi():
    f = scarica_catalogo.senza_ingredienti_con_valori
    manca = dict(NUTRIMENTI_COMPLETI)
    del manca["salt_100g"]
    assert f({"nutriments": manca}) is False
    con_bool = dict(NUTRIMENTI_COMPLETI, fat_100g=True)
    assert f({"nutriments": con_bool}) is False
    assert f({}) is False
    assert f({"nutriments": dict(NUTRIMENTI_COMPLETI), "ingredients_text_it": "latte"}) is False
    assert f({"nutriments": dict(NUTRIMENTI_COMPLETI), "ingredients_text": "milk"}) is False


def test_con_mandorle():
    f = scarica_catalogo.con_mandorle
    assert f({"ingredients_text_it": "farina, Mandorle 10%"}) is True
    assert f({"ingredients_text": "flour, almonds"}) is True
    assert f({"ingredients_text_it": "MANDORLE"}) is True
    assert f({"ingredients_text_it": "farina", "ingredients_text": "flour"}) is False
    assert f({}) is False


def test_ricerche_mirate_cinque_prodotti_e_cache_senza_collisioni():
    ricerche = scarica_catalogo.RICERCHE_MIRATE
    assert sum(r[4] for r in ricerche) == 5
    nomi = {"ricerca_" + r[0] for r in ricerche}
    assert len(nomi) == len(ricerche)
    assert not nomi & {"ricerca_" + tag for _, tag, _ in scarica_catalogo.CATEGORIE}


def prodotto_con_testo(codice: str, ingredienti: str) -> dict:
    return {"code": codice, "product_name": "P" + codice, "ingredients_text_it": ingredienti}


def test_prodotti_mirati_parametri_cache_e_controllo(attese, monkeypatch, tmp_path):
    monkeypatch.setattr(scarica_catalogo, "CARTELLA_CACHE", tmp_path)
    prodotti = [prodotto_con_testo("1", "farina"), prodotto_con_testo("2", "mandorle"), prodotto_con_testo("3", "Almond")]
    client, richieste = client_per_url(httpx.Response(200, json={"products": prodotti}), {})
    scelti = scarica_catalogo.prodotti_mirati(
        client, "mandorle_prova", "biscotti", "en:biscuits", {"ingredients_tags": "en:almond"},
        3, scarica_catalogo.con_mandorle, set(),
    )
    assert [p["code"] for p in scelti] == ["2", "3"]
    assert all(p["categoria"] == "biscotti" for p in scelti)
    url = httpx.URL(richieste[0])
    assert url.params["ingredients_tags"] == "en:almond"
    assert url.params["categories_tags"] == "en:biscuits"
    assert url.params["countries_tags"] == "en:italy"
    assert url.params["page_size"] == "20"
    assert (tmp_path / "ricerca_mandorle_prova.json").exists()


def test_prodotti_mirati_fallita_restituisce_lista_vuota(attese, monkeypatch, tmp_path):
    monkeypatch.setattr(scarica_catalogo, "CARTELLA_CACHE", tmp_path)
    client, _ = client_per_url(httpx.Response(503), {})
    scelti = scarica_catalogo.prodotti_mirati(
        client, "x", "biscotti", "en:biscuits", {}, 1, scarica_catalogo.con_mandorle, set()
    )
    assert scelti == []


# --- Dizionario degli allergeni di OFF (C-O04, C-T03b) ---

TASSONOMIA_PROVA = {
    "en:nuts": {"name": {"it": "frutta a guscio", "fr": "fruits à coque", "x": None},
                "wikidata": {"en": "Q1"}},
    "en:milk": {"name": {"it": "latte"}},
    "en:orange": {"name": {"it": "arancia"}},
}


def test_tag_allergeni_ue_uguali_alla_tabella_di_allergeni():
    from mcp_prodotti.allergeni import _CATEGORIE
    assert set(scarica_catalogo.TAG_ALLERGENI_UE) == set(_CATEGORIE)
    assert len(scarica_catalogo.TAG_ALLERGENI_UE) == 14


def test_riduci_tassonomia_tiene_solo_i_tag_ue_e_i_nomi():
    r = scarica_catalogo.riduci_tassonomia(TASSONOMIA_PROVA, "2026-12-01")
    assert r["allergeni"] == {
        "en:nuts": {"it": "frutta a guscio", "fr": "fruits à coque"},
        "en:milk": {"it": "latte"},
    }


def test_riduci_tassonomia_intestazione():
    r = scarica_catalogo.riduci_tassonomia(TASSONOMIA_PROVA, "2026-12-01")
    assert r["acquisito_il"] == "2026-12-01"
    assert scarica_catalogo.URL_TASSONOMIA in r["fonte"]
    assert r["script"] == "agente/script/scarica_catalogo.py"
    assert "ODbL" in r["licenza"] and "AGPL" in r["licenza"]


def test_scarica_tassonomia_scrive_il_file(monkeypatch, tmp_path):
    percorso = tmp_path / "allergeni_off.json"
    monkeypatch.setattr(scarica_catalogo, "PERCORSO_TASSONOMIA", percorso)
    chiamate = []

    def finta(client, nome_cache, url, parametri, chiave):
        chiamate.append((nome_cache, url, chiave))
        return TASSONOMIA_PROVA

    monkeypatch.setattr(scarica_catalogo, "_con_cache", finta)
    risultato = scarica_catalogo.scarica_tassonomia(None)
    assert chiamate == [("tassonomia_allergeni", scarica_catalogo.URL_TASSONOMIA, "en:nuts")]
    assert json.loads(percorso.read_text(encoding="utf-8")) == risultato
    assert "fruits à coque" in percorso.read_text(encoding="utf-8")  # niente \u escape
