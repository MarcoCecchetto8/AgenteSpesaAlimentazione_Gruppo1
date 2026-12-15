"""Test del catalogo in SQLite e di cerca_prodotto (C-O04, C-O05, C-T02)."""
import json
from pathlib import Path

import pytest

from mcp_prodotti.allergeni import verifica_su_prodotto
from mcp_prodotti.catalogo import (
    CATEGORIE_AMMESSE, carica_catalogo, carica_nomi_allergeni, cerca_prodotto, come_risultato,
    prodotto, traduci_tag,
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


def test_categoria_filtra(tmp_path):
    c = _con_prodotti(tmp_path, [("1", "Fiocchi di avena", "A", "cereali"),
                                 ("2", "Fiocchi di latte", "B", "yogurt")])
    r = cerca_prodotto(c, "fiocchi", None, "cereali")
    assert [p["codice_a_barre"] for p in r["prodotti"]] == ["1"]
    assert "categoria_ignorata" not in r and "nota" not in r


def test_esattamente_uno_tra_nome_e_codice(conn):
    # Nome e codice insieme non vanno mai; senza nessuno dei due serve almeno la categoria.
    for nome, codice, categoria in (("oro", "8000000000001", None), ("oro", "8000000000001", "biscotti"),
                                    (None, None, None), ("  ", "", None), (None, None, "  ")):
        with pytest.raises(ErroreStrumento) as e:
            cerca_prodotto(conn, nome, codice, categoria)
        assert e.value.codice == "parametri_non_validi"


def test_solo_categoria_elenca_i_prodotti_della_categoria(conn):
    # 2026-12-15: i modelli piccoli chiamano lo strumento con la sola categoria
    # ({"categoria": "biscotti"}); invece di un errore si risponde con i prodotti di quella categoria.
    r = cerca_prodotto(conn, None, None, "Biscotti")
    assert r["esito"] in ("ok", "troppe_corrispondenze")
    if r["esito"] == "ok":
        assert r["prodotti"] and all(p["categoria"] == "biscotti" for p in r["prodotti"])
    else:
        assert r["numero"] > 5 and len(r["esempi"]) == 5


def test_solo_categoria_sconosciuta(conn):
    with pytest.raises(ErroreStrumento) as e:
        cerca_prodotto(conn, None, None, "pizze")
    assert e.value.codice == "parametri_non_validi"
    assert "biscotti" in e.value.messaggio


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


# --- Punteggiatura nella ricerca (difetto trovato nel caso TC-02 del Task 14) ---

def _con_prodotti(tmp_path, prodotti):
    """Catalogo di prova con soli i prodotti dati (codice, nome, marca, categoria)."""
    dati = {"prodotti": [{"code": c, "product_name": n, "brands": m, "categoria": cat}
                         for c, n, m, cat in prodotti]}
    f = tmp_path / "catalogo.json"
    f.write_text(json.dumps(dati, ensure_ascii=False), encoding="utf-8")
    return carica_catalogo(f)


def test_solo_categoria_vuota_non_ripete_su_tutte(tmp_path):
    # Con la sola categoria non c'è niente da cercare altrove: esito vuoto, nessuna query senza condizioni.
    conn = _con_prodotti(tmp_path, [("1", "Frollini", "Marca", "biscotti")])
    r = cerca_prodotto(conn, None, None, "yogurt")
    assert r["esito"] == "vuoto"
    assert "categoria_ignorata" not in r


def test_apostrofo_nella_marca_cercata(tmp_path):
    # come nel catalogo vero: \u00abKELLOGG S\u00bb con lo spazio e \u00abKelloggs\u00bb senza apostrofo
    c = _con_prodotti(tmp_path, [("1", "CORN FLAKES", "KELLOGG S PRODUITS", "cereali"),
                                 ("2", "Kelloggs corn flakes the original", "KELLOGG ESPA\u00d1A", "cereali")])
    r = cerca_prodotto(c, "Corn Flakes Kellogg's", None, None)
    assert r["esito"] == "ok" and {p["codice_a_barre"] for p in r["prodotti"]} == {"1", "2"}


def test_apostrofo_tipografico_e_dattilografico(tmp_path):
    c = _con_prodotti(tmp_path, [("1", "Fior d\u2019Avena", "Real Forno", "biscotti")])
    assert cerca_prodotto(c, "Fior d'Avena", None, None)["esito"] == "ok"        # ' della tastiera
    assert cerca_prodotto(c, "Fior d\u2019Avena", None, None)["esito"] == "ok"   # \u2019 tipografico


def test_trattino_e_varianti_senza_trattino(tmp_path):
    c = _con_prodotti(tmp_path, [("1", "Coca Cola Original Taste", "Coca-Cola", "bevande"),
                                 ("2", "CocaCola in lattina", "", "bevande")])
    r = cerca_prodotto(c, "Coca-Cola", None, None)
    assert r["esito"] == "ok" and len(r["prodotti"]) == 2


def test_solo_punteggiatura_non_valido(conn):
    with pytest.raises(ErroreStrumento) as e:
        cerca_prodotto(conn, "'-.", None, None)
    assert e.value.codice == "parametri_non_validi"


# --- Tag di allergeni non standard tradotti con il dizionario di OFF (C-T03b) ---

NOMI = {"frutta a guscio": "en:nuts", "fruits a coque": "en:nuts", "latte": "en:milk",
        "lait": "en:milk"}


def test_traduci_tag_non_standard():
    assert traduci_tag(["en:Fruits à coque"], NOMI) == ["en:Fruits à coque", "en:nuts"]


def test_traduci_tag_con_trattini():
    assert traduci_tag(["fr:fruits-a-coque"], NOMI) == ["fr:fruits-a-coque", "en:nuts"]


def test_traduci_tag_senza_prefisso_di_lingua():
    assert traduci_tag(["Frutta a guscio"], NOMI) == ["Frutta a guscio", "en:nuts"]


def test_traduci_tag_gia_presente_non_aggiunge_doppioni():
    assert traduci_tag(["en:milk", "en:Lait"], NOMI) == ["en:milk", "en:Lait"]


def test_traduci_tag_sconosciuti_invariati():
    assert traduci_tag(["en:orange", "fr:avoine"], NOMI) == ["en:orange", "fr:avoine"]


def test_traduci_tag_solo_corrispondenza_esatta():
    assert traduci_tag(["it:CRÈME DE LAIT"], NOMI) == ["it:CRÈME DE LAIT"]


def test_traduci_tag_elementi_non_testo_ignorati():
    assert traduci_tag([None, 5, "fr:lait"], NOMI) == [None, 5, "fr:lait", "en:milk"]


def test_carica_nomi_allergeni(tmp_path):
    f = tmp_path / "a.json"
    f.write_text(json.dumps({"allergeni": {"en:nuts": {"it": "Frutta a guscio", "fr": "fruits à coque"}}}),
                 encoding="utf-8")
    assert carica_nomi_allergeni(f) == {"frutta a guscio": "en:nuts", "fruits a coque": "en:nuts"}


def test_carica_nomi_allergeni_file_mancante_o_non_valido(tmp_path):
    assert carica_nomi_allergeni(tmp_path / "non_esiste.json") == {}
    assert carica_nomi_allergeni(None) == {}
    rotto = tmp_path / "rotto.json"
    rotto.write_text("{non json", encoding="utf-8")
    assert carica_nomi_allergeni(rotto) == {}
    forma_errata = tmp_path / "forma.json"
    forma_errata.write_text(json.dumps({"allergeni": ["en:nuts"]}), encoding="utf-8")
    assert carica_nomi_allergeni(forma_errata) == {}


def _catalogo_con_tracce_francesi(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"prodotti": [{
        "code": "1", "product_name": "Biscotto", "categoria": "biscotti",
        "allergens_tags": ["en:gluten"], "traces_tags": ["en:Fruits à coque"],
        "ingredients_text_it": "farina",
    }]}), encoding="utf-8")
    return f


def test_carica_catalogo_con_dizionario_vede_le_tracce(tmp_path):
    conn = carica_catalogo(_catalogo_con_tracce_francesi(tmp_path), NOMI)
    voce = verifica_su_prodotto(prodotto(conn, "1"), ["frutta a guscio"])[0]
    assert voce["esito"] == "tracce"


def test_carica_catalogo_senza_dizionario_comportamento_precedente(tmp_path):
    conn = carica_catalogo(_catalogo_con_tracce_francesi(tmp_path))
    voce = verifica_su_prodotto(prodotto(conn, "1"), ["frutta a guscio"])[0]
    assert voce["esito"] == "assente"


# --- Categoria sbagliata: ricerca ripetuta su tutte le categorie (fase 2, tc-05c) ---

def test_categoria_sbagliata_ripete_su_tutte(tmp_path):
    """Due modelli su tre cercavano i «Fiocchi di Latte» tra i cereali: falso «non è nel catalogo»."""
    c = _con_prodotti(tmp_path, [("1", "Fiocchi di Latte Milk Pro", "milk PRO", "yogurt")])
    r = cerca_prodotto(c, "Fiocchi di Latte Milk Pro", None, "cereali")
    assert r["esito"] == "ok"
    assert [p["codice_a_barre"] for p in r["prodotti"]] == ["1"]
    assert r["categoria_ignorata"] == "cereali"
    assert r["nota"] == "Nessun prodotto nella categoria «cereali»: ricerca ripetuta su tutte le categorie."


def test_categoria_sbagliata_e_nessun_prodotto(tmp_path):
    c = _con_prodotti(tmp_path, [("1", "Oro Saiwa", "Saiwa", "biscotti")])
    r = cerca_prodotto(c, "kinder bueno", None, "biscotti")
    assert r["esito"] == "vuoto"
    assert r["categoria_ignorata"] == "biscotti"
    assert "in nessuna categoria" in r["motivo"]


def test_categoria_sbagliata_e_troppe_corrispondenze(tmp_path):
    prodotti = [(str(i), f"Biscotto {i}", "M", "biscotti") for i in range(7)]
    r = cerca_prodotto(_con_prodotti(tmp_path, prodotti), "biscotto", None, "yogurt")
    assert r["esito"] == "troppe_corrispondenze"
    assert r["categoria_ignorata"] == "yogurt"


def test_categoria_sbagliata_con_il_codice(tmp_path):
    c = _con_prodotti(tmp_path, [("8034066309120", "Fiocchi di Latte Milk Pro", "milk PRO", "yogurt")])
    r = cerca_prodotto(c, None, "8034066309120", "cereali")
    assert r["esito"] == "ok" and r["categoria_ignorata"] == "cereali"


def test_senza_categoria_nessuna_nota(conn):
    r = cerca_prodotto(conn, "kinder bueno", None, None)
    assert r["esito"] == "vuoto" and "categoria_ignorata" not in r
