"""Test del prompt di sistema (§ 14)."""

from agente.prompt import CATEGORIE, prompt_sistema


def test_prompt_contiene_regole():
    p = prompt_sistema(["biscotti", "yogurt"], [])
    for parte in ("verificare l'etichetta", "medico", "confronta_prodotti",
                  "verifica_allergeni", "[direttiva", "risposta omessa",
                  "cerca_linee_guida", "biscotti", "yogurt"):
        assert parte in p


def test_prompt_strumento_mancante():
    p = prompt_sistema(["biscotti"], ["cerca_linee_guida"])
    assert "Lo strumento cerca_linee_guida non è disponibile in questo momento" in p
    assert "non è disponibile" not in prompt_sistema(["biscotti"], [])


def test_prompt_breve():
    assert len(prompt_sistema(["a", "b", "c", "d"], [])) < 2500


def test_prompt_marcatore_omesso_e_regole():
    from agente.cronologia import OMESSA
    p = prompt_sistema(["biscotti"], [])
    assert OMESSA in p
    assert "Fuori ambito" in p
    assert "verifica_allergeni" in p
    assert "porzioni" not in p  # l'esempio non deve contenere fatti inventati


def test_categorie_uguali_a_quelle_del_catalogo():
    """L'agente non importa `mcp_prodotti`: la copia locale deve restare allineata."""
    from mcp_prodotti.catalogo import CATEGORIE_AMMESSE
    assert tuple(CATEGORIE) == tuple(CATEGORIE_AMMESSE)
