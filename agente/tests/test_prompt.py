"""Test del prompt di sistema (§ 14)."""

import re

from agente.prompt import CATEGORIE, prompt_sistema


def test_prompt_contiene_regole():
    p = prompt_sistema(["biscotti", "yogurt"], [])
    for parte in ("verificare l'etichetta", "medico", "dietista", "112",
                  "confronta_prodotti", "verifica_allergeni", "cerca_linee_guida",
                  "spiegazione", "non verificabile", "fascia d'età", "omessa",
                  "chiaramente estranei", "non sono patologie", "italiano",
                  "biscotti", "yogurt"):
        assert parte in p


def test_prompt_senza_stringhe_da_copiare():
    """Il modello copiava gli esempi letterali: nel prompt non ce ne devono essere."""
    from agente.cronologia import OMESSA
    p = prompt_sistema(["biscotti"], [])
    assert OMESSA not in p
    assert not re.search(r"\[direttiva \d+, pag\. \d+\]", p)
    assert "Esempio" not in p
    assert "<frase" not in p


def test_prompt_promette_solo_cio_che_fanno_gli_strumenti():
    """Nessuno strumento restituisce gli ingredienti; i consigli per lo sport sono in ambito."""
    p = prompt_sistema(["biscotti"], [])
    assert "verificarne gli allergeni" in p
    assert "verificarne ingredienti" not in p
    assert "risultati sportivi" in p
    assert "sport agonistico" not in p


def test_prompt_strumento_mancante():
    p = prompt_sistema(["biscotti"], ["cerca_linee_guida"])
    assert "Lo strumento cerca_linee_guida non è disponibile in questo momento" in p
    assert "non è disponibile" not in prompt_sistema(["biscotti"], [])


def test_prompt_breve():
    assert len(prompt_sistema(["a", "b", "c", "d"], [])) < 2500


def test_categorie_uguali_a_quelle_del_catalogo():
    """L'agente non importa `mcp_prodotti`: la copia locale deve restare allineata."""
    from mcp_prodotti.catalogo import CATEGORIE_AMMESSE
    assert tuple(CATEGORIE) == tuple(CATEGORIE_AMMESSE)
