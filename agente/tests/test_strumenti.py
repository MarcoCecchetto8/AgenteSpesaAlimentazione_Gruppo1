"""Test del client MCP, degli esiti e delle sintesi (COM-03, COM-06)."""
import asyncio
import json
import re
import types
from contextlib import asynccontextmanager

import pytest

from agente import strumenti as strumenti_modulo
from agente.config import Config
from agente.numeri import numeri_senza_fonte
from agente.strumenti import (PROMEMORIA_ALLERGENE, PROMEMORIA_LINGUA, PROMEMORIA_NUMERI, PROMEMORIA_PATOLOGIA, EsitoStrumento, Strumenti, apri_strumenti,
                              codice_non_ottenuto, codici_non_visti, codici_visti, con_promemoria,
                              interpreta, nomina_patologia, per_modello, schema_openai, sintesi)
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


def test_sintesi_cerca_prodotto_categoria_ignorata():
    ripetuta = dict(PRODOTTI, categoria_ignorata="cereali")
    assert sintesi("cerca_prodotto", ripetuta) == (
        "categoria cereali: nessun prodotto; su tutte: 2 prodotti: Oro Saiwa · Saiwa · 8001234567890; "
        "Pavesini · Pavesi · 8001234567891")
    vuoto = {"esito": "vuoto", "categoria_ignorata": "biscotti"}
    assert sintesi("cerca_prodotto", vuoto, {"nome": "kinder"}) == \
        "categoria biscotti: nessun prodotto; su tutte: nessun prodotto per «kinder»"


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
    assert len(righe) == 4 and righe[-1] == PROMEMORIA_NUMERI
    assert "punteggio" not in per_modello("cerca_linee_guida", LINEE_GUIDA)
    assert per_modello("cerca_linee_guida", {"esito": "vuoto", "motivo": "Nessun passaggio"}) == "Nessun passaggio"
    assert per_modello("cerca_prodotto", {"esito": "ok", "a": "è"}) == '{"esito":"ok","a":"è"}'


def test_per_modello_linee_guida_promemoria_numeri():
    assert per_modello("cerca_linee_guida", LINEE_GUIDA).endswith("\n" + PROMEMORIA_NUMERI)
    assert per_modello("cerca_linee_guida", {"esito": "vuoto", "motivo": "m"}) == "m"


# --- Risultati dei prodotti come testo (spec rifiniture § 5.15) -----------------

SKYR = {"codice_a_barre": "3033490004743", "nome": "Skyr", "marca": "Danone", "categoria": "yogurt",
        "nutriscore": "a", "valori_100g": {"energia_kcal": 57.0, "grassi_g": 0.2, "zuccheri_g": 3.9,
                                           "sale_g": 0.09, "proteine_g": 10.0}}
GRECO = {"codice_a_barre": "8001234567890", "nome": "Yogurt greco 0%", "marca": None, "categoria": None,
         "nutriscore": None, "valori_100g": {"energia_kcal": 54, "grassi_g": None, "zuccheri_g": 4.1,
                                             "sale_g": 0.1, "proteine_g": 9.0}}
RIGHE_SKYR = [
    "- Skyr · Danone · codice a barre 3033490004743 · categoria yogurt · Nutri-Score A",
    "  valori per 100 g (per 100 ml nelle bevande): energia 57.0 kcal, grassi 0.2 g, zuccheri 3.9 g, "
    "sale 0.09 g, proteine 10.0 g"]
RIGHE_GRECO = [
    "- Yogurt greco 0% · codice a barre 8001234567890 · categoria non indicata · Nutri-Score non disponibile",
    "  valori per 100 g (per 100 ml nelle bevande): energia 54 kcal, grassi (dato assente), zuccheri 4.1 g, "
    "sale 0.1 g, proteine 9.0 g"]
NOTA_CEREALI = "Nessun prodotto nella categoria «cereali»: ricerca ripetuta su tutte le categorie."

TROVATI = {"esito": "ok", "prodotti": [SKYR, GRECO]}
TROPPE = {"esito": "troppe_corrispondenze", "numero": 14, "esempi": ["Skyr · Danone", "Yogurt greco"],
          "motivo": "Precisa marca o nome", "categoria_ignorata": "cereali", "nota": NOTA_CEREALI}
VUOTO_CATEGORIA = {"esito": "vuoto", "categoria_ignorata": "biscotti",
                   "motivo": "Nessun prodotto del catalogo locale corrisponde a «kinder», in nessuna categoria"}
SPIEGAZIONE_PRESENTE = ("Dichiarato tra gli allergeni del prodotto: da evitare se è un tuo allergene "
                        "o una tua intolleranza.")
MOTIVO_KIWI = "allergene non riconosciuto, perché non è tra i 14 allergeni che Open Food Facts registra"
SPIEGAZIONE_KIWI = (f"Non è possibile verificarlo: {MOTIVO_KIWI}. "
                    "Consideralo incerto: controlla l'etichetta e, nel dubbio, evitalo.")
ALLERGENI = {"esito": "ok", "codice_a_barre": "3033490004743", "nome": "Skyr", "marca": "Danone", "allergeni": [
    {"richiesto": "latte", "tag": "en:milk", "verificato_come": "latte", "esito": "presente",
     "campo": "allergens_tags", "spiegazione": SPIEGAZIONE_PRESENTE},
    {"richiesto": "kiwi", "tag": None, "verificato_come": None, "esito": "non verificabile", "campo": None,
     "motivo": MOTIVO_KIWI, "spiegazione": SPIEGAZIONE_KIWI}]}
ESCLUSO_GRECO = [{"codice_a_barre": "8001234567890", "motivo": "dato assente"}]


def _valore(minimo: tuple, massimo: tuple, differenza) -> dict:
    return {"minimo": {"codice_a_barre": minimo[0], "valore": minimo[1]},
            "massimo": {"codice_a_barre": massimo[0], "valore": massimo[1]},
            "differenza": differenza, "esclusi": []}


CONFRONTO = {"esito": "ok", "prodotti": [SKYR, GRECO], "unita": "per 100 g (per 100 ml nelle bevande)",
             "confronto": {
                 "energia_kcal": _valore(("8001234567890", 54), ("3033490004743", 57.0), 3.0),
                 "grassi_g": {"minimo": None, "massimo": None, "differenza": None, "esclusi": ESCLUSO_GRECO},
                 "zuccheri_g": _valore(("3033490004743", 3.9), ("8001234567890", 4.1), 0.2),
                 "sale_g": _valore(("3033490004743", 0.09), ("8001234567890", 0.1), 0.01),
                 "proteine_g": _valore(("8001234567890", 9.0), ("3033490004743", 10.0), 1.0),
                 "nutriscore": {"ordine": ["3033490004743"], "esclusi": ESCLUSO_GRECO}}}


def test_per_modello_cerca_prodotto_ok():
    assert per_modello("cerca_prodotto", TROVATI) == "\n".join(
        ["Prodotti trovati: 2."] + RIGHE_SKYR + RIGHE_GRECO)


def test_per_modello_cerca_prodotto_categoria_ignorata():
    ripetuta = {"esito": "ok", "prodotti": [SKYR], "categoria_ignorata": "cereali", "nota": NOTA_CEREALI}
    assert per_modello("cerca_prodotto", ripetuta) == "\n".join(
        [NOTA_CEREALI, "Prodotti trovati: 1."] + RIGHE_SKYR)


def test_per_modello_cerca_prodotto_vuoto_e_troppe():
    vuoto = {"esito": "vuoto", "motivo": "Nessun prodotto del catalogo locale corrisponde a «kinder»"}
    assert per_modello("cerca_prodotto", vuoto) == "Nessun prodotto del catalogo locale corrisponde a «kinder»."
    assert per_modello("cerca_prodotto", VUOTO_CATEGORIA) == (
        "Nessun prodotto nella categoria «biscotti»: ricerca ripetuta su tutte le categorie.\n"
        "Nessun prodotto del catalogo locale corrisponde a «kinder», in nessuna categoria.")
    assert per_modello("cerca_prodotto", TROPPE) == (
        NOTA_CEREALI + "\n"
        "Prodotti trovati: 14, troppi da elencare. Precisa marca o nome. Alcuni esempi:\n"
        "- Skyr · Danone\n"
        "- Yogurt greco")


def test_per_modello_verifica_allergeni():
    assert per_modello("verifica_allergeni", ALLERGENI) == (
        "Verifica degli allergeni di Skyr · Danone · codice a barre 3033490004743\n"
        f"- latte: presente (verificato come latte; campo allergens_tags). Spiegazione: {SPIEGAZIONE_PRESENTE}\n"
        f"- kiwi: non verificabile (motivo: {MOTIVO_KIWI}). Spiegazione: {SPIEGAZIONE_KIWI}\n"
        + PROMEMORIA_ALLERGENE)


def test_per_modello_confronta_prodotti():
    assert per_modello("confronta_prodotti", CONFRONTO) == "\n".join(
        ["Prodotti confrontati: 2."] + RIGHE_SKYR + RIGHE_GRECO + [
            "Confronto calcolato dallo strumento, valori per 100 g (per 100 ml nelle bevande):",
            "- energia: minimo Yogurt greco 0% (8001234567890) con 54 kcal, "
            "massimo Skyr (3033490004743) con 57.0 kcal, differenza 3.0 kcal",
            "- grassi: non confrontabile, servono almeno due valori; "
            "esclusi: Yogurt greco 0% (8001234567890) per dato assente",
            "- zuccheri: minimo Skyr (3033490004743) con 3.9 g, "
            "massimo Yogurt greco 0% (8001234567890) con 4.1 g, differenza 0.2 g",
            "- sale: minimo Skyr (3033490004743) con 0.09 g, "
            "massimo Yogurt greco 0% (8001234567890) con 0.1 g, differenza 0.01 g",
            "- proteine: minimo Yogurt greco 0% (8001234567890) con 9.0 g, "
            "massimo Skyr (3033490004743) con 10.0 g, differenza 1.0 g",
            "- Nutri-Score dal migliore al peggiore: Skyr (3033490004743); "
            "esclusi: Yogurt greco 0% (8001234567890) per dato assente"])


TUTTI_I_RISULTATI = [("cerca_prodotto", TROVATI), ("cerca_prodotto", TROPPE), ("cerca_prodotto", VUOTO_CATEGORIA),
                     ("verifica_allergeni", ALLERGENI), ("confronta_prodotti", CONFRONTO)]


@pytest.mark.parametrize("nome, dati", TUTTI_I_RISULTATI)
def test_per_modello_prodotti_senza_json_e_con_tutti_i_numeri(nome, dati):
    testo = per_modello(nome, dati)
    assert "{" not in testo and '"' not in testo
    # Nessun numero perso né riscritto: ogni numero del JSON compare uguale nel testo.
    cifre = r"\d+(?:\.\d+)?"
    assert set(re.findall(cifre, j(dati))) <= set(re.findall(cifre, testo))


def test_per_modello_prodotti_codici_e_controllo_dei_numeri():
    fonti = [per_modello("confronta_prodotti", CONFRONTO), per_modello("verifica_allergeni", ALLERGENI)]
    visti = codici_visti([{"role": "tool", "content": t} for t in fonti])
    assert {"3033490004743", "8001234567890"} <= visti
    risposta = ("Lo Skyr (3033490004743) ha 57.0 kcal, 0,09 g di sale e 10 g di proteine; "
                "lo yogurt greco ha 54 kcal: 3 kcal in meno.")
    assert numeri_senza_fonte(risposta, fonti) == []


def test_per_modello_prodotti_forma_inattesa_resta_json():
    assert per_modello("cerca_prodotto", {"esito": "strano"}) == '{"esito":"strano"}'
    assert per_modello("confronta_prodotti", {"esito": "ok", "prodotti": []}) == '{"esito":"ok","prodotti":[]}'
    assert per_modello("verifica_allergeni", {"esito": "ok"}) == '{"esito":"ok"}'


def _allergeni(*esiti: str) -> dict:
    return {"esito": "ok", "codice_a_barre": "1", "nome": "X", "marca": None,
            "allergeni": [{"richiesto": f"a{i}", "esito": e} for i, e in enumerate(esiti)]}


@pytest.mark.parametrize("esiti", [("presente",), ("tracce",), ("presente", "assente"),
                                   ("assente", "tracce", "non verificabile")])
def test_per_modello_allergeni_promemoria(esiti):
    testo = per_modello("verifica_allergeni", _allergeni(*esiti))
    assert testo.endswith("\n" + PROMEMORIA_ALLERGENE)
    assert testo.count(PROMEMORIA_ALLERGENE) == 1


@pytest.mark.parametrize("dati", [_allergeni("assente"), _allergeni("non verificabile", "assente"),
                                  {"esito": "errore", "messaggio": "x"}])
def test_per_modello_allergeni_senza_promemoria(dati):
    assert PROMEMORIA_ALLERGENE not in per_modello("verifica_allergeni", dati)


def test_allergeni_promemoria_non_tocca_sintesi_e_precede_patologia():
    dati = _allergeni("presente")
    e = interpreta("verifica_allergeni", j(dati), False)
    assert PROMEMORIA_ALLERGENE not in e.sintesi
    assert e.per_modello.endswith("\n" + PROMEMORIA_ALLERGENE)
    assert con_promemoria(e, PROMEMORIA_PATOLOGIA).per_modello.endswith(
        PROMEMORIA_ALLERGENE + "\n" + PROMEMORIA_PATOLOGIA)


def _utente(*testi: str) -> list[dict]:
    return [{"role": "user", "content": t} for t in testi]


@pytest.mark.parametrize("messaggi", [
    _utente("Ho la GASTRITE: lo Skyr contiene latte?"),
    _utente("sono diabètico, cosa posso mangiare?"),
    _utente("Ho il reflusso", "E il formaggio?"),
    _utente("Ho il colesterolo alto"),
    _utente("soffro di ipercolesterolemia"),
])
def test_nomina_patologia_vero(messaggi):
    assert nomina_patologia(messaggi) is True


@pytest.mark.parametrize("messaggi", [
    _utente("Sono celiaco"),
    _utente("Sono intollerante al lattosio"),
    _utente("la pressione del pneumatico"),
    _utente("Quanto colesterolo ha un uovo?"),
    [{"role": "system", "content": "gastrite"}],
    [{"role": "assistant", "content": "gastrite"}],
])
def test_nomina_patologia_falso(messaggi):
    assert nomina_patologia(messaggi) is False


def test_promemoria_lingua():
    assert PROMEMORIA_LINGUA == ("Rispondi all'utente in italiano, con frasi e tabelle Markdown, "
                                 "senza copiare il risultato così com'è.")
    assert not re.search(r"\d", PROMEMORIA_LINGUA)   # nessun numero in più tra le fonti


def test_con_promemoria():
    e = EsitoStrumento("ok", "testo", "sintesi", None, [{"p": 1}])
    c = con_promemoria(e, "Nota")
    assert c.per_modello == "testo\nNota"
    assert (c.esito, c.sintesi, c.errore, c.passaggi) == ("ok", "sintesi", None, [{"p": 1}])
    assert e.per_modello == "testo"


def test_interpreta_per_modello_errore():
    e = interpreta("cerca_prodotto", j({"codice": "prodotto_non_trovato", "messaggio": "Nessun prodotto"}), True)
    assert e.per_modello == "Errore prodotto_non_trovato: Nessun prodotto"


async def test_esegui_argomenti_non_validi():
    s = Strumenti([], [])
    for argomenti in ("non json", "[1, 2]"):
        e = await s.esegui("cerca_prodotto", argomenti)
        assert e == EsitoStrumento(
            "errore",
            "Errore argomenti_non_validi: Argomenti non validi: devono essere un oggetto JSON.",
            None, "argomenti non validi", [])


async def test_esegui_strumento_sconosciuto():
    e = await Strumenti([], []).esegui("inventato", "{}")
    assert (e.esito, e.errore, e.sintesi) == ("errore", "strumento non disponibile", None)
    assert e.per_modello == "Errore strumento_non_disponibile: Lo strumento inventato non è disponibile."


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


# --- Risultati malformati: mai fatali (COM-06) ---------------------------------

@pytest.mark.parametrize("nome", ["cerca_prodotto", "verifica_allergeni", "confronta_prodotti", "cerca_linee_guida"])
async def test_risultato_malformato_non_solleva(nome):
    for payload in ({"esito": "ok"}, {"esito": "vuoto"}, {"esito": "ok", "prodotti": [{}], "risultati": [{}], "allergeni": [{}]}):
        sessione = SessioneFinta({nome: j(payload)})
        s = Strumenti([], [], {nome: sessione})
        e = await s.esegui(nome, "{}")
        assert e.esito in ("ok", "vuoto", "errore")
        if e.esito == "errore":
            assert e.errore == "risposta dello strumento non leggibile"


async def test_risultato_malformato_diventa_errore():
    s = Strumenti([], [], {"verifica_allergeni": SessioneFinta({"verifica_allergeni": j({"esito": "ok"})})})
    e = await s.esegui("verifica_allergeni", "{}")
    assert (e.esito, e.errore) == ("errore", "risposta dello strumento non leggibile")


def test_messaggio_errore_troncato_e_stringa():
    e = interpreta("x", j({"codice": "c", "messaggio": "m" * 500}), True)
    assert len(e.errore) == 300
    assert interpreta("x", j({"messaggio": 42}), True).errore == "42"


# --- Sessioni finte: chiusura, server giù, server appeso, timeout ----------------

class Risultato:
    def __init__(self, testo, errore=False):
        self.content = [types.SimpleNamespace(type="text", text=testo)]
        self.isError = errore


class SessioneFinta:
    """Sessione MCP finta per `esegui`: risposte per nome strumento."""
    def __init__(self, risposte=None, ritardo=0):
        self.risposte, self.ritardo = risposte or {}, ritardo

    async def call_tool(self, nome, argomenti):
        await asyncio.sleep(self.ritardo)
        return Risultato(self.risposte[nome])


class SessioneLineeGuida:
    """Sessione finta: registra gli argomenti e risponde in base alla presenza del filtro."""
    def __init__(self, con_filtro, senza_filtro):   # testi JSON, oppure Risultato(..., errore=True)
        self.chiamate, self.con_filtro, self.senza_filtro = [], con_filtro, senza_filtro

    async def call_tool(self, nome, argomenti):
        self.chiamate.append(dict(argomenti))
        r = self.con_filtro if "direttiva" in argomenti else self.senza_filtro
        return r if isinstance(r, Risultato) else Risultato(r)


VUOTO = j({"esito": "vuoto", "motivo": "Nessun passaggio delle linee guida supera la soglia di pertinenza."})
ANNUNCIO_3 = "Nessun passaggio pertinente nella direttiva 3: ricerca ripetuta su tutte le linee guida."


def strumenti_linee_guida(sessione) -> Strumenti:
    return Strumenti([], [], {"cerca_linee_guida": sessione})


async def test_filtro_vuoto_ripete_senza_filtro():
    sessione = SessioneLineeGuida(VUOTO, j(LINEE_GUIDA))
    e = await strumenti_linee_guida(sessione).esegui(
        "cerca_linee_guida", '{"query":"q","direttiva":"3","k":4}')
    assert sessione.chiamate == [{"query": "q", "direttiva": "3", "k": 4}, {"query": "q", "k": 4}]
    assert e.esito == "ok"
    assert e.per_modello.startswith(ANNUNCIO_3 + "\n[direttiva 6, pag. 92]")
    assert e.sintesi == "direttiva 3: nessun passaggio; su tutte: 3 passaggi: dir. 6 p. 92, dir. 6 p. 93, dir. 9 p. 120"
    assert e.passaggi == LINEE_GUIDA["risultati"]


async def test_filtro_vuoto_e_anche_senza_filtro():
    sessione = SessioneLineeGuida(VUOTO, VUOTO)
    e = await strumenti_linee_guida(sessione).esegui(
        "cerca_linee_guida", '{"query":"q","direttiva":"3"}')
    assert len(sessione.chiamate) == 2
    assert e.esito == "vuoto"
    assert e.sintesi == "direttiva 3: nessun passaggio; su tutte: nessun passaggio pertinente"
    assert ANNUNCIO_3 in e.per_modello
    assert "soglia di pertinenza" in e.per_modello


async def test_senza_filtro_nessuna_ripetizione():
    sessione = SessioneLineeGuida(VUOTO, VUOTO)
    e = await strumenti_linee_guida(sessione).esegui("cerca_linee_guida", '{"query":"q"}')
    assert sessione.chiamate == [{"query": "q"}]
    assert e.esito == "vuoto"


async def test_filtro_con_risultati_nessuna_ripetizione():
    sessione = SessioneLineeGuida(j(LINEE_GUIDA), VUOTO)
    e = await strumenti_linee_guida(sessione).esegui(
        "cerca_linee_guida", '{"query":"q","direttiva":"6"}')
    assert len(sessione.chiamate) == 1
    assert e.esito == "ok"


async def test_errore_della_prima_nessuna_ripetizione():
    errore = Risultato('{"codice":"embedding_non_disponibile","messaggio":"x"}', errore=True)
    sessione = SessioneLineeGuida(errore, j(LINEE_GUIDA))
    e = await strumenti_linee_guida(sessione).esegui(
        "cerca_linee_guida", '{"query":"q","direttiva":"3"}')
    assert len(sessione.chiamate) == 1
    assert e.esito == "errore"


async def test_errore_della_seconda():
    errore = Risultato('{"codice":"embedding_non_disponibile","messaggio":"x"}', errore=True)
    sessione = SessioneLineeGuida(VUOTO, errore)
    e = await strumenti_linee_guida(sessione).esegui(
        "cerca_linee_guida", '{"query":"q","direttiva":"3"}')
    assert len(sessione.chiamate) == 2
    assert e.esito == "errore"
    assert e.errore == "x"


async def test_direttiva_intera():
    sessione = SessioneLineeGuida(VUOTO, j(LINEE_GUIDA))
    e = await strumenti_linee_guida(sessione).esegui(
        "cerca_linee_guida", '{"query":"q","direttiva":9}')
    assert "Nessun passaggio pertinente nella direttiva 9:" in e.per_modello
    assert e.sintesi.startswith("direttiva 9: nessun passaggio;")


async def test_ripetizione_nel_log_senza_query(caplog):
    sessione = SessioneLineeGuida(VUOTO, j(LINEE_GUIDA))
    with caplog.at_level("INFO", logger="agente.strumenti"):
        await strumenti_linee_guida(sessione).esegui(
            "cerca_linee_guida", '{"query":"olio per bambini","direttiva":"3"}')
    messaggi = [r.getMessage() for r in caplog.records]
    assert any("direttiva 3" in m for m in messaggi)
    assert not any("olio per bambini" in m for m in messaggi)


def test_sintesi_un_passaggio_al_singolare():
    dati = {"esito": "ok", "risultati": [{"direttiva": "9", "pagina": 138}]}
    assert sintesi("cerca_linee_guida", dati) == "1 passaggio: dir. 9 p. 138"


@pytest.fixture
def rete_finta(monkeypatch):
    """Sostituisce il client MCP: il comportamento di ogni URL e' 'ok', 'giu' o 'appeso'."""
    stato = types.SimpleNamespace(comportamento={}, aperte=[], chiuse=[])

    @asynccontextmanager
    async def trasporto(url):
        yield (url, None, None)

    class SessioneMcp:
        def __init__(self, lettura, scrittura):
            self.url = lettura

        async def __aenter__(self):
            stato.aperte.append(self.url)
            return self

        async def __aexit__(self, *args):
            stato.chiuse.append(self.url)

        async def initialize(self):
            c = stato.comportamento[self.url]
            if c == "giu":
                raise ConnectionError("rifiutata")
            if c == "appeso":
                await asyncio.sleep(60)

        async def list_tools(self):
            nome = "cerca_linee_guida" if "linee" in self.url else "cerca_prodotto"
            return types.SimpleNamespace(tools=[types.SimpleNamespace(
                name=nome, description="d", inputSchema={"type": "object"})])

    monkeypatch.setattr(strumenti_modulo, "streamable_http_client", trasporto)
    monkeypatch.setattr(strumenti_modulo, "ClientSession", SessioneMcp)
    monkeypatch.setattr(strumenti_modulo, "TIMEOUT_APERTURA_S", 0.3)
    return stato


def config_finta() -> Config:
    return Config.da_env({"MCP_PRODOTTI_URL": "http://prodotti/mcp", "MCP_LINEE_GUIDA_URL": "http://linee/mcp"})


async def test_un_server_su_uno_giu_chiude_la_sessione_aperta(rete_finta):
    rete_finta.comportamento = {"http://prodotti/mcp": "ok", "http://linee/mcp": "giu"}
    async with asyncio.timeout(5):
        async with apri_strumenti(config_finta()) as s:
            assert [t["function"]["name"] for t in s.tools_openai] == ["cerca_prodotto"]
            assert "cerca_linee_guida" in s.non_disponibili
            assert rete_finta.chiuse == ["http://linee/mcp"]  # quella caduta e' gia' chiusa
    assert sorted(rete_finta.chiuse) == sorted(rete_finta.aperte)


async def test_sessioni_chiuse_se_il_blocco_solleva(rete_finta):
    rete_finta.comportamento = {"http://prodotti/mcp": "ok", "http://linee/mcp": "ok"}
    async with asyncio.timeout(5):
        with pytest.raises(RuntimeError):
            async with apri_strumenti(config_finta()):
                raise RuntimeError("boom")
    assert len(rete_finta.aperte) == 2 and sorted(rete_finta.chiuse) == sorted(rete_finta.aperte)


async def test_sessioni_chiuse_se_il_blocco_e_cancellato(rete_finta):
    rete_finta.comportamento = {"http://prodotti/mcp": "ok", "http://linee/mcp": "ok"}

    async def lavoro():
        async with apri_strumenti(config_finta()):
            await asyncio.sleep(60)

    compito = asyncio.create_task(lavoro())
    await asyncio.sleep(0.2)
    compito.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(compito, 5)
    assert len(rete_finta.aperte) == 2 and sorted(rete_finta.chiuse) == sorted(rete_finta.aperte)


async def test_server_appeso_scade_e_non_blocca(rete_finta):
    rete_finta.comportamento = {"http://prodotti/mcp": "appeso", "http://linee/mcp": "ok"}
    async with asyncio.timeout(5):
        async with apri_strumenti(config_finta()) as s:
            assert sorted(s.non_disponibili) == ["cerca_prodotto", "confronta_prodotti", "verifica_allergeni"]
            assert [t["function"]["name"] for t in s.tools_openai] == ["cerca_linee_guida"]
    assert sorted(rete_finta.chiuse) == sorted(rete_finta.aperte)


async def test_esegui_timeout_dello_strumento():
    s = Strumenti([], [], {"cerca_prodotto": SessioneFinta({"cerca_prodotto": "{}"}, ritardo=5)}, timeout_s=0.1)
    e = await asyncio.wait_for(s.esegui("cerca_prodotto", "{}"), 3)
    assert (e.esito, e.errore) == ("errore", "lo strumento non ha risposto in tempo")


async def test_esegui_eccezione_di_rete():
    class Rotta:
        async def call_tool(self, nome, argomenti):
            raise ConnectionError("caduta")
    e = await Strumenti([], [], {"cerca_prodotto": Rotta()}).esegui("cerca_prodotto", "{}")
    assert e.esito == "errore" and e.errore == "lo strumento non è raggiungibile"


# --- Codici a barre inventati (fase 2: qwen3-4b in tc-03, tc-05a, tc-05b, tc-05c) ---


def test_codici_visti_da_utente_e_strumenti_non_dalle_chiamate():
    messaggi = [
        {"role": "system", "content": "prompt 1111111111111"},
        {"role": "user", "content": "Il codice è 8076 8095 73252, va bene?"},
        {"role": "assistant", "content": "Prima risposta: Gocciole 8013355999143."},
        {"role": "assistant", "content": "provo 9999999999999",
         "tool_calls": [{"id": "c", "type": "function",
                         "function": {"name": "verifica_allergeni",
                                      "arguments": '{"codice_a_barre": "8002200000001"}'}}]},
        {"role": "tool", "tool_call_id": "c", "content": '{"prodotti":[{"codice_a_barre":"3033490004743"}]}'},
    ]
    visti = codici_visti(messaggi)
    for codice in ("8076809573252", "8013355999143", "3033490004743"):
        assert codice in visti
    for codice in ("1111111111111", "9999999999999", "8002200000001"):
        assert codice not in visti


def test_codici_non_visti():
    visti = {"8076809573252"}
    assert codici_non_visti("verifica_allergeni", {"codice_a_barre": "8076809573252"}, visti) == []
    assert codici_non_visti("verifica_allergeni", {"codice_a_barre": "8002200000001"}, visti) == ["8002200000001"]
    assert codici_non_visti("confronta_prodotti", {"codici_a_barre": ["8076809573252", "123"]}, visti) == ["123"]
    assert codici_non_visti("verifica_allergeni", {"codice_a_barre": " 8076-8095-73252 "}, visti) == []
    # Un «codice» senza cifre è inventato anche lui (gpt-oss-20b, fase 2: «MILBONA_YOGURT_GRECO»).
    assert codici_non_visti("verifica_allergeni", {"codice_a_barre": "MILBONA_YOGURT_GRECO"}, visti) == \
        ["MILBONA_YOGURT_GRECO"]
    # Strumenti senza codici, argomenti mancanti o di tipo sbagliato: decide lo strumento.
    assert codici_non_visti("cerca_prodotto", {"codice_a_barre": "123"}, visti) == []
    assert codici_non_visti("verifica_allergeni", {}, visti) == []
    assert codici_non_visti("verifica_allergeni", {"codice_a_barre": ["123"]}, visti) == []
    assert codici_non_visti("confronta_prodotti", {"codici_a_barre": "abc"}, visti) == []


def test_codice_non_ottenuto():
    e = codice_non_ottenuto(["8002200000001"])
    assert e.esito == "errore"
    assert e.per_modello.startswith("Errore codice_non_ottenuto: Il codice a barre 8002200000001 ")
    assert "cerca_prodotto" in e.per_modello
    assert e.errore == "codice a barre non ottenuto da cerca_prodotto né dall'utente"
