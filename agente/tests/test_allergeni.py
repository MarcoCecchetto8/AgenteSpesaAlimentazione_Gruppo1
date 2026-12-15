"""Test di verifica_allergeni, passo 1 (C-T03, C-T03a, C-T03b)."""
from pathlib import Path

import pytest

from mcp_prodotti.allergeni import (
    LATTOSIO, MOTIVO_SENZA_LATTOSIO, PAROLE_DI_CONTROLLO, _CATEGORIE, _SPECIFICI, verifica_allergeni, verifica_su_prodotto)
from mcp_prodotti.testo import normalizza
from mcp_prodotti.catalogo import carica_catalogo
from mcp_prodotti.errori import ErroreStrumento

CATALOGO = Path(__file__).parent / "dati" / "catalogo_piccolo.json"


def record(allergens=None, traces=None, ing_it=None, ing=None, nome=None):
    """Record come quello della tabella `prodotti`: i tag sono testo JSON o None."""
    return {"allergens_tags": allergens, "traces_tags": traces,
            "ingredients_text_it": ing_it, "ingredients_text": ing, "nome": nome}


def una(rec, nome):
    return verifica_su_prodotto(rec, [nome])[0]


def test_regola1_non_riconosciuto():
    r = una(record('["en:milk"]'), "kiwi")
    assert r["esito"] == "non verificabile"
    assert "14 allergeni" in r["motivo"]
    assert r["tag"] is None and r["verificato_come"] is None and r["campo"] is None
    assert r["richiesto"] == "kiwi"


def test_regola2_presente():
    r = una(record('["en:milk"]'), "latte")
    assert r["esito"] == "presente" and r["campo"] == "allergens_tags"
    assert r["tag"] == "en:milk" and r["verificato_come"] == "latte"
    assert "motivo" not in r


def test_regola3_tracce():
    r = una(record('[]', '["en:nuts"]', ing_it="farina"), "frutta a guscio")
    assert r["esito"] == "tracce" and r["campo"] == "traces_tags"


def test_regola4_assente_con_dati():
    r = una(record('[]', None, ing_it="farina, zucchero"), "latte")
    assert r["esito"] == "assente" and r["campo"] == "allergens_tags"


def test_regola4_con_ingredienti_non_italiani():
    assert una(record('[]', ing="flour"), "latte")["esito"] == "assente"


def test_regola5_senza_dati():
    r = una(record(None, None, ing_it="farina"), "latte")
    assert r["esito"] == "non verificabile" and r["campo"] is None
    assert r["motivo"] == "dati sugli allergeni non disponibili"


def test_lista_vuota_senza_ingredienti_non_verificabile():
    assert una(record('[]'), "latte")["esito"] == "non verificabile"
    assert una(record('[]', ing_it="  ", ing=""), "latte")["esito"] == "non verificabile"


def test_sinonimi_stessa_categoria():
    for nome in ("noci", "nocciole", "frutta a guscio"):
        assert una(record('[]', ing_it="x"), nome)["tag"] == "en:nuts"


def test_verificato_come_per_nome_specifico():
    assert una(record('[]', ing_it="x"), "nocciole")["verificato_come"] == "frutta a guscio (categoria)"
    assert una(record('[]', ing_it="x"), "frutta a guscio")["verificato_come"] == "frutta a guscio"


def test_allergene_con_accenti_e_spazi():
    r = una(record('[]', ing_it="x"), " Frutta  a GUSCIO ")
    assert r["tag"] == "en:nuts" and r["richiesto"] == " Frutta  a GUSCIO "


def test_duplicati_una_volta_sola():
    voci = verifica_su_prodotto(record('["en:milk"]'), ["Latte", "latte", "kiwi"])
    assert [v["richiesto"] for v in voci] == ["Latte", "kiwi"]


@pytest.mark.parametrize("cattivo", [[""], ["  "], [5], [None]])
def test_elementi_non_validi(cattivo):
    with pytest.raises(ErroreStrumento) as e:
        verifica_allergeni(carica_catalogo(CATALOGO), "8000000000001", cattivo)
    assert e.value.codice == "parametri_non_validi"


def test_codice_inesistente():
    with pytest.raises(ErroreStrumento) as e:
        verifica_allergeni(carica_catalogo(CATALOGO), "0000", ["latte"])
    assert e.value.codice == "prodotto_non_trovato"


def test_elenco_vuoto():
    with pytest.raises(ErroreStrumento) as e:
        verifica_allergeni(carica_catalogo(CATALOGO), "8000000000001", [])
    assert e.value.codice == "parametri_non_validi"


def test_risultato_completo_sul_catalogo():
    res = verifica_allergeni(carica_catalogo(CATALOGO), "8000000000001", ["latte"])
    assert res["esito"] == "ok" and res["codice_a_barre"] == "8000000000001"
    assert set(res) == {"esito", "codice_a_barre", "nome", "marca", "allergeni"}
    assert res["allergeni"][0]["richiesto"] == "latte"
    assert res["allergeni"][0]["spiegazione"]


def test_noci_e_noce_sono_tipi_specifici():
    for nome in ("noci", "noce"):
        assert una(record('[]', ing_it="x"), nome)["verificato_come"] == "frutta a guscio (categoria)"


@pytest.mark.parametrize("illeggibile", ['', 'null', '{rotto', '{"a": 1}'])
def test_tag_illeggibili_valgono_nessun_dato(illeggibile):
    r = una(record(illeggibile, ing_it="farina"), "latte")
    assert r["esito"] == "non verificabile" and r["campo"] is None


def test_tracce_illeggibili_non_rompono():
    r = una(record('[]', '{rotto', ing_it="farina"), "latte")
    assert r["esito"] == "assente"


def test_allergeni_non_lista():
    with pytest.raises(ErroreStrumento) as e:
        verifica_allergeni(carica_catalogo(CATALOGO), "8000000000001", "latte")
    assert e.value.codice == "parametri_non_validi"


# --- regola 4: controllo di coerenza tra tag e ingredienti (C-T03b) ---

def test_coerenza_tracce_nel_testo_ma_non_nei_tag():
    rec = record('[]', '[]', ing_it="acqua, soia. Può contenere tracce di soia, frutta a guscio (no arachidi).")
    r = una(rec, "soia")
    assert r["esito"] == "non verificabile" and r["campo"] == "ingredients_text_it"
    assert r["motivo"] == ("dati incoerenti, perché Open Food Facts non registra soia "
                           "ma gli ingredienti citano «soia»")
    assert una(rec, "frutta a guscio")["esito"] == "non verificabile"


def test_coerenza_testo_generico_in_inglese():
    rec = record('["en:gluten"]', None, ing="oats. Product may contain milk, peanuts and nuts.")
    r = una(rec, "latte")
    assert r["esito"] == "non verificabile" and r["campo"] == "ingredients_text"
    assert "«milk»" in r["motivo"]


def test_coerenza_precede_il_testo_italiano():
    rec = record('[]', '[]', ing_it="acqua, latte", ing="water, milk")
    assert una(rec, "latte")["campo"] == "ingredients_text_it"


def test_coerenza_prodotto_senza_allergeni_resta_assente():
    rec = record('[]', '[]', ing_it="acqua, zucchero, anidride carbonica, colorante: caramello")
    assert una(rec, "latte")["esito"] == "assente"


def test_coerenza_parole_intere():
    assert una(record('[]', '[]', ing="coconut"), "frutta a guscio")["esito"] == "assente"
    rec = record('[]', '[]', ing="peanuts")
    assert una(rec, "frutta a guscio")["esito"] == "assente"
    assert una(rec, "arachidi")["esito"] == "non verificabile"
    assert una(record('[]', '[]', ing="hazelnuts"), "frutta a guscio")["esito"] == "non verificabile"


def test_coerenza_senza_eccezioni_per_negazioni():
    rec = record('[]', '[]', ing_it="latte di cocco, noce moscata")
    assert una(rec, "latte")["esito"] == "non verificabile"
    assert una(rec, "frutta a guscio")["esito"] == "non verificabile"


def test_coerenza_maiuscole_e_accenti():
    r = una(record('[]', '[]', ing_it="Può contenere SOIA"), "soia")
    assert r["esito"] == "non verificabile"


def test_coerenza_regole_2_e_3_vincono_sul_testo():
    assert una(record('["en:milk"]', None, ing_it="latte"), "latte")["esito"] == "presente"
    assert una(record('[]', '["en:milk"]', ing_it="latte"), "latte")["esito"] == "tracce"


def test_parole_di_controllo_allineate_alla_tabella():
    assert set(PAROLE_DI_CONTROLLO) == set(_CATEGORIE) and len(PAROLE_DI_CONTROLLO) == 14
    for tag, (_, nomi) in _CATEGORIE.items():
        parole = [normalizza(p) for p in PAROLE_DI_CONTROLLO[tag]]
        for nome in nomi:
            assert normalizza(nome) in parole
    for nome, (tag, _) in _SPECIFICI.items():
        assert normalizza(nome) in [normalizza(p) for p in PAROLE_DI_CONTROLLO[tag]]
    assert normalizza(LATTOSIO) in [normalizza(p) for p in PAROLE_DI_CONTROLLO["en:milk"]]


# --- frase spiegazione, scritta dal codice (C-T03, COM-06) ---

@pytest.mark.parametrize("rec, nome, atteso", [
    (record('["en:milk"]'), "latte",
     "Dichiarato tra gli allergeni del prodotto: da evitare se è un tuo allergene "
     "o una tua intolleranza."),
    (record('[]', '["en:milk"]', ing_it="farina"), "latte",
     "Indicato come possibili tracce (può contenere): per chi è allergico è un rischio; "
     "se non sai se le tolleri, chiedi a un medico o a un esperto ed evitalo finché non lo sai."),
    (record('[]', '[]', ing_it="farina"), "latte",
     "Non risulta dai dati di Open Food Facts, inseriti da volontari: "
     "controlla l'etichetta prima di mangiarlo."),
])
def test_spiegazione_per_esito(rec, nome, atteso):
    assert una(rec, nome)["spiegazione"] == atteso


def test_spiegazione_non_verificabile_riporta_il_motivo():
    voce = una(record(None, None, ing_it="farina"), "latte")
    assert voce["spiegazione"] == (
        "Non è possibile verificarlo: dati sugli allergeni non disponibili. "
        "Consideralo incerto: controlla l'etichetta e, nel dubbio, evitalo.")


def test_spiegazione_leggibile_con_ogni_motivo():
    incoerente = record('[]', '[]', ing_it="acqua, soia. Può contenere tracce di soia.")
    for voce in (una(record('[]', ing_it="x"), "kiwi"),
                 una(incoerente, "soia"),
                 una(record(None, None, ing_it="farina"), "latte"),
                 una(record('["en:milk"]', ing_it=SENZA_LATTOSIO_IT), "lattosio")):
        assert voce["motivo"] in voce["spiegazione"]
        assert voce["spiegazione"].count(":") == 2


# --- «lattosio» separato dal latte, «solfito» (spec breve § 5.3; C-T03, C-T03b) ---

SENZA_LATTOSIO_IT = "Latte senza lattosio, proteine del latte"


def test_lattosio_presente_senza_frase():
    voce = una(record('["en:milk"]', ing_it="latte intero"), "lattosio")
    assert voce["esito"] == "presente"
    assert voce["tag"] == "en:milk"
    assert voce["verificato_come"] == "latte (il lattosio viene dal latte)"


def test_lattosio_senza_lattosio_negli_ingredienti():
    voce = una(record('["en:milk"]', ing_it=SENZA_LATTOSIO_IT), "lattosio")
    assert voce["esito"] == "non verificabile"
    assert voce["campo"] == "ingredients_text_it"
    assert voce["motivo"] == MOTIVO_SENZA_LATTOSIO
    assert voce["spiegazione"].startswith(
        "Non è possibile verificarlo: il latte è indicato come senza lattosio")


def test_lattosio_frase_nel_nome():
    voce = una(record('["en:milk"]', ing_it="latte", nome="Yogurt senza lattosio"), "lattosio")
    assert voce["esito"] == "non verificabile"
    assert voce["campo"] == "nome"


@pytest.mark.parametrize("frase", ["Privo di lattosio", "priva di lattosio", "lactose-free***",
                                   "Lactose free", "sans lactose"])
def test_lattosio_varianti(frase):
    voce = una(record('["en:milk"]', ing_it=f"latte {frase}"), "lattosio")
    assert voce["esito"] == "non verificabile"


def test_lattosio_delattosato_resta_presente():
    voce = una(record('["en:milk"]', ing_it="latte delattosato"), "lattosio")
    assert voce["esito"] == "presente"


def test_lattosio_tracce():
    assert una(record('[]', '["en:milk"]', ing_it="farina"), "lattosio")["esito"] == "tracce"


def test_lattosio_assente():
    assert una(record('[]', '[]', ing_it="farina, zucchero"), "lattosio")["esito"] == "assente"


def test_lattosio_dati_incoerenti_come_il_latte():
    voce = una(record('[]', '[]', ing_it="farina, latte"), "lattosio")
    assert voce["esito"] == "non verificabile"


def test_lattosio_senza_dati():
    voce = una(record(None, ing_it="farina"), "lattosio")
    assert voce["esito"] == "non verificabile"
    assert voce["motivo"] == "dati sugli allergeni non disponibili"


def test_latte_non_cambia_con_senza_lattosio():
    assert una(record('["en:milk"]', ing_it=SENZA_LATTOSIO_IT), "latte")["esito"] == "presente"


def test_latte_e_lattosio_nella_stessa_richiesta():
    voci = verifica_su_prodotto(record('["en:milk"]', ing_it=SENZA_LATTOSIO_IT), ["latte", "lattosio"])
    assert [v["esito"] for v in voci] == ["presente", "non verificabile"]


def test_lattosio_maiuscole_e_spazi():
    rec = record('["en:milk"]', ing_it="latte intero")
    base = una(rec, "lattosio")
    for scritto in (" Lattosio ", "LATTOSIO"):
        voce = una(rec, scritto)
        assert voce["esito"] == base["esito"]
        assert voce["verificato_come"] == base["verificato_come"]


def test_latticini_resta_latte():
    assert una(record('["en:milk"]', ing_it="latte"), "latticini")["verificato_come"] == "latte"


def test_solfito_singolare_riconosciuto():
    voce = una(record('["en:sulphur-dioxide-and-sulphites"]'), "solfito")
    assert voce["esito"] == "presente"


def test_senza_lattosio_con_tag_vuoti_resta_non_verificabile():
    rec = record('[]', '[]', ing_it="yogurt intero senza lattosio, fermenti lattici vivi")
    for nome in ("latte", "lattosio"):
        assert una(rec, nome)["esito"] == "non verificabile"
