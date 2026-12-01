"""Test del client MCP, degli esiti e delle sintesi (COM-03, COM-06)."""
import json

from agente.config import Config
from agente.strumenti import (EsitoStrumento, Strumenti, apri_strumenti, interpreta,
                              per_modello, schema_openai, sintesi)
from tests.finti import StrumentiFinti


def j(dati) -> str:
    return json.dumps(dati, ensure_ascii=False)


PRODOTTI = {"esito": "ok", "prodotti": [
    {"codice_a_barre": "8001234567890", "nome": "Oro Saiwa", "marca": "Saiwa"},
    {"codice_a_barre": "8001234567891", "nome": "Pavesini", "marca": "Pavesi"}]}

LINEE_GUIDA = {"esito": "ok", "query": "q", "direttiva": None, "risultati": [
    {"chunk_id": "a", "direttiva": "6", "pagina": 92, "sezione": "Come comportarsi",
     "testo": "Mangia frutta.", "punteggio": 0.6, "url": None},
    {"chunk_id": "b", "direttiva": "6", "pagina": 93, "sezione": "Altro",
     "testo": "Verdura.", "punteggio": 0.5, "url": None},
    {"chunk_id": "c", "direttiva": "9", "pagina": 120, "sezione": "Sale",
     "testo": "Poco sale.", "punteggio": 0.4, "url": None}]}


def test_schema_openai_forma():
    s = schema_openai("cerca_prodotto", "Cerca", {"type": "object"})
    assert s == {"type": "function", "function": {
        "name": "cerca_prodotto", "description": "Cerca", "parameters": {"type": "object"}}}


def test_interpreta_ok_vuoto_troppe_errore():
    assert interpreta("cerca_prodotto", j(PRODOTTI), False).esito == "ok"
    assert interpreta("cerca_prodotto", j({"esito": "vuoto", "motivo": "x"}), False).esito == "vuoto"
    troppe = {"esito": "troppe_corrispondenze", "numero": 14, "esempi": [], "motivo": "x"}
    assert interpreta("cerca_prodotto", j(troppe), False).esito == "vuoto"
    e = interpreta("cerca_prodotto", j({"codice": "parametri_non_validi", "messaggio": "Indica nome"}), True)
    assert (e.esito, e.errore, e.sintesi) == ("errore", "Indica nome", None)


def test_errore_testo_libero_sdk():
    e = interpreta("cerca_prodotto", "Error executing tool: validation error " + "x" * 400, True)
    assert e.esito == "errore"
    assert e.errore.startswith("Error executing tool") and len(e.errore) == 300


def test_testo_non_json_senza_errore():
    e = interpreta("cerca_prodotto", "boh", False)
    assert (e.esito, e.errore) == ("errore", "risposta dello strumento non leggibile")


def test_passaggi_solo_per_linee_guida():
    e = interpreta("cerca_linee_guida", j(LINEE_GUIDA), False)
    assert e.passaggi == LINEE_GUIDA["risultati"]
    assert interpreta("cerca_prodotto", j(PRODOTTI), False).passaggi == []


def test_sintesi_cerca_prodotto():
    assert sintesi("cerca_prodotto", PRODOTTI) == (
        "2 prodotti: Oro Saiwa · Saiwa · 8001234567890; Pavesini · Pavesi · 8001234567891")
    senza_marca = {"esito": "ok", "prodotti": [{"codice_a_barre": "1", "nome": "X", "marca": None}]}
    assert sintesi("cerca_prodotto", senza_marca) == "1 prodotti: X · 1"
    assert sintesi("cerca_prodotto", {"esito": "vuoto"}, {"nome": "biscotti al farro"}) == \
        "nessun prodotto per «biscotti al farro»"
    assert sintesi("cerca_prodotto", {"esito": "troppe_corrispondenze", "numero": 14},
                   {"nome": "biscotti"}) == "14 corrispondenze per «biscotti»: serve precisare"


def test_sintesi_verifica_allergeni():
    dati = {"esito": "ok", "codice_a_barre": "8001234567890", "nome": "Oro Saiwa", "marca": "Saiwa",
            "allergeni": [{"richiesto": "frutta a guscio", "esito": "tracce"},
                          {"richiesto": "latte", "esito": "presente"}]}
    assert sintesi("verifica_allergeni", dati) == \
        "Oro Saiwa · 8001234567890: frutta a guscio → tracce; latte → presente"


def test_sintesi_confronta_prodotti():
    assert sintesi("confronta_prodotti", PRODOTTI) == \
        "confronto di 2 prodotti: Oro Saiwa · 8001234567890; Pavesini · 8001234567891"


def test_sintesi_linee_guida():
    assert sintesi("cerca_linee_guida", LINEE_GUIDA) == "3 passaggi: dir. 6 p. 92, dir. 6 p. 93, dir. 9 p. 120"
    assert sintesi("cerca_linee_guida", {"esito": "vuoto"}) == "nessun passaggio pertinente"


def test_sintesi_massimo_300():
    molti = {"esito": "ok", "prodotti": [
        {"codice_a_barre": str(i), "nome": "Nome molto lungo " * 3, "marca": "M"} for i in range(20)]}
    testo = sintesi("cerca_prodotto", molti)
    assert len(testo) == 300 and testo.endswith("…")


def test_per_modello_linee_guida_ha_etichette():
    righe = per_modello("cerca_linee_guida", LINEE_GUIDA).splitlines()
    assert righe[0] == "[direttiva 6, pag. 92] Come comportarsi — Mangia frutta."
    assert len(righe) == 3
    assert "punteggio" not in per_modello("cerca_linee_guida", LINEE_GUIDA)
    assert per_modello("cerca_linee_guida", {"esito": "vuoto", "motivo": "Nessun passaggio"}) == "Nessun passaggio"
    assert per_modello("cerca_prodotto", {"esito": "ok", "a": "è"}) == '{"esito":"ok","a":"è"}'


def test_interpreta_per_modello_errore():
    e = interpreta("cerca_prodotto", j({"codice": "prodotto_non_trovato", "messaggio": "Nessun prodotto"}), True)
    assert json.loads(e.per_modello) == {"errore": "prodotto_non_trovato", "messaggio": "Nessun prodotto"}


async def test_esegui_argomenti_non_validi():
    s = Strumenti([], [])
    for argomenti in ("non json", "[1, 2]"):
        e = await s.esegui("cerca_prodotto", argomenti)
        assert e == EsitoStrumento(
            "errore",
            '{"errore": "argomenti_non_validi", "messaggio": "Argomenti non validi: devono essere un oggetto JSON."}',
            None, "argomenti non validi", [])


async def test_esegui_strumento_sconosciuto():
    e = await Strumenti([], []).esegui("inventato", "{}")
    assert (e.esito, e.errore, e.sintesi) == ("errore", "strumento non disponibile", None)
    assert json.loads(e.per_modello)["errore"] == "strumento_non_disponibile"


async def test_strumenti_finti_registra_le_chiamate():
    ok = EsitoStrumento("ok", "x", "s", None, [])
    finti = StrumentiFinti({"a": ok, "b": lambda arg: EsitoStrumento("vuoto", arg, None, None, [])})
    assert await finti.esegui("a", "{}") is ok
    assert (await finti.esegui("b", '{"k":1}')).per_modello == '{"k":1}'
    assert finti.chiamate == [("a", "{}"), ("b", '{"k":1}')]


async def test_server_spento_strumenti_non_disponibili():
    config = Config.da_env({"MCP_PRODOTTI_URL": "http://127.0.0.1:1/mcp",
                            "MCP_LINEE_GUIDA_URL": "http://127.0.0.1:1/mcp"})
    async with apri_strumenti(config) as strumenti:
        assert sorted(strumenti.non_disponibili) == [
            "cerca_linee_guida", "cerca_prodotto", "confronta_prodotti", "verifica_allergeni"]
        assert strumenti.tools_openai == []
        e = await strumenti.esegui("cerca_prodotto", "{}")
        assert e.esito == "errore"
