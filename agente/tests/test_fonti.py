"""Test delle fonti ricavate dalle citazioni (COM-05, ADR-018)."""

from agente.fonti import etichetta, scegli_fonti, trova_citazioni


def risultato(chunk_id="c1", direttiva="6", pagina=92, url="http://x/6.pdf", **extra):
    base = {
        "chunk_id": chunk_id,
        "documento": "Linee guida CREA 2018",
        "direttiva": direttiva,
        "direttiva_titolo": "Frutta e verdura",
        "sezione": "Porzioni",
        "pagina": pagina,
        "punteggio": 0.8,
        "url": url,
        "testo": "...",
    }
    base.update(extra)
    return base


def test_etichetta():
    assert etichetta("6", 92) == "[direttiva 6, pag. 92]"


def test_citazioni_formati_tolleranti():
    for testo in ("[direttiva 6, pag. 92]", "(dir. 6, p. 92)", "Direttiva 6 pagina 92"):
        assert trova_citazioni(testo) == [("6", 92)]


def test_citazioni_ordine_senza_doppioni_e_zeri():
    testo = "[direttiva 9, pag. 120] poi [direttiva 06, pag. 92] e ancora [direttiva 9, pag. 120]"
    assert trova_citazioni(testo) == [("9", 120), ("6", 92)]


def test_citazioni_separatori_vari():
    assert trova_citazioni("direttiva 6 e pag. 92") == [("6", 92)]
    assert trova_citazioni("dir 6; pag 92") == [("6", 92)]


def test_fonte_solo_se_nei_risultati():
    testo = "[direttiva 6, pag. 92] e [direttiva 7, pag. 5]"
    fonti, non_valide = scegli_fonti(testo, [risultato()])
    assert [f["chunk_id"] for f in fonti] == ["c1"]
    assert non_valide == 1


def test_doppioni_per_chunk_id():
    risultati = [risultato("c1"), risultato("c1"), risultato("c2")]
    fonti, _ = scegli_fonti("[direttiva 6, pag. 92]", risultati)
    assert [f["chunk_id"] for f in fonti] == ["c1", "c2"]


def test_nessuna_citazione_nessuna_fonte():
    assert scegli_fonti("Nessun riferimento.", [risultato()]) == ([], 0)


def test_url_vuoto_diventa_null():
    fonti, _ = scegli_fonti("[direttiva 6, pag. 92]", [risultato(url="")])
    assert fonti[0]["url"] is None


def test_pagina_intera_e_direttiva_stringa():
    fonti, _ = scegli_fonti("[direttiva 6, pag. 92]", [risultato(direttiva=6, pagina="92")])
    assert fonti[0]["pagina"] == 92 and isinstance(fonti[0]["pagina"], int)
    assert fonti[0]["direttiva"] == "6"
    assert set(fonti[0]) == {"documento", "direttiva", "sezione", "pagina", "url", "chunk_id"}


def test_risultato_senza_documento_saltato():
    fonti, _ = scegli_fonti("[direttiva 6, pag. 92]", [risultato(documento=None)])
    assert fonti == []


def test_direttiva_zero_introduzione():
    fonti, non_valide = scegli_fonti("[direttiva 0, pag. 5]", [risultato(direttiva="0", pagina=5)])
    assert len(fonti) == 1 and fonti[0]["direttiva"] == "0" and non_valide == 0


def test_pagina_con_zeri_e_decimale_nei_risultati():
    for pagina in ("092", 92.0):
        fonti, _ = scegli_fonti("[direttiva 6, pag. 92]", [risultato(pagina=pagina)])
        assert len(fonti) == 1 and fonti[0]["pagina"] == 92


def test_citazione_tonda_con_zeri():
    assert trova_citazioni("(dir. 06, p. 92)") == [("6", 92)]
    fonti, _ = scegli_fonti("(dir. 06, p. 92)", [risultato()])
    assert len(fonti) == 1


def test_numeri_isolati_non_sono_citazioni():
    assert trova_citazioni("Nel 2018 a pagina 92 e 92 volte") == []
