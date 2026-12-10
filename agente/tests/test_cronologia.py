"""Test della cronologia: strumenti dei turni precedenti e troncamento (ADR-014, ADR-015)."""
import copy
import json

import pytest

from agente.cronologia import OMESSA, costruisci_messaggi, spazio_cronologia, stima_token, tronca
from agente.errori import ErroreAgente


def _conversazione():
    return [
        {"ruolo": "utente", "contenuto": "Ciao"},
        {
            "ruolo": "assistente",
            "contenuto": "Ecco il prodotto",
            "strumenti": [
                {"nome": "cerca_prodotto", "argomenti": {"nome": "latte"}, "esito": "ok", "risultato_sintesi": "3 prodotti"},
                {"nome": "verifica_allergeni", "argomenti": {"id": "1"}, "esito": "errore", "risultato_sintesi": None},
            ],
        },
        {"ruolo": "utente", "contenuto": "Grazie"},
    ]


def test_ruoli_tradotti():
    msg = costruisci_messaggi("PROMPT", [
        {"ruolo": "utente", "contenuto": "a"},
        {"ruolo": "assistente", "contenuto": "b"},
        {"ruolo": "utente", "contenuto": "c"},
    ])
    assert msg == [
        {"role": "system", "content": "PROMPT"},
        {"role": "user", "content": "a"},
        {"role": "assistant", "content": "b"},
        {"role": "user", "content": "c"},
    ]


def test_strumenti_diventano_tool_calls():
    msg = costruisci_messaggi("P", _conversazione())
    assert [m["role"] for m in msg] == ["system", "user", "assistant", "tool", "tool", "assistant", "user"]
    chiamate = msg[2]["tool_calls"]
    assert msg[2]["content"] is None
    assert [c["id"] for c in chiamate] == ["storico-1-1", "storico-1-2"]
    assert chiamate[0]["type"] == "function"
    assert chiamate[0]["function"]["name"] == "cerca_prodotto"
    assert json.loads(chiamate[0]["function"]["arguments"]) == {"nome": "latte"}
    assert msg[3] == {"role": "tool", "tool_call_id": "storico-1-1", "content": "[turno precedente] 3 prodotti"}
    assert msg[4] == {"role": "tool", "tool_call_id": "storico-1-2", "content": "[turno precedente] errore"}
    assert msg[5] == {"role": "assistant", "content": "Ecco il prodotto"}


def test_senza_campo_strumenti_funziona():
    msg = costruisci_messaggi("P", [
        {"ruolo": "utente", "contenuto": "a"},
        {"ruolo": "assistente", "contenuto": "b", "strumenti": []},
        {"ruolo": "utente", "contenuto": "c"},
    ])
    assert [m["role"] for m in msg] == ["system", "user", "assistant", "user"]


def test_argomenti_non_dizionario_diventano_vuoti():
    msg = costruisci_messaggi("P", [
        {"ruolo": "assistente", "contenuto": "b", "strumenti": [
            {"nome": "x", "argomenti": "boh", "esito": "ok", "risultato_sintesi": "r"}]},
    ])
    assert msg[1]["tool_calls"][0]["function"]["arguments"] == "{}"


def _lunga():
    return [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "u1"},
        {"role": "assistant", "content": "A" * 300},
        {"role": "user", "content": "u2"},
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": "t", "type": "function", "function": {"name": "f", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "t", "content": "[turno precedente] r"},
        {"role": "assistant", "content": "B" * 300},
        {"role": "user", "content": "u3"},
        {"role": "assistant", "content": "C" * 300},
        {"role": "user", "content": "u4"},
    ]


def test_tronca_non_serve():
    msg = _lunga()
    assert tronca(msg, 100000) == msg


def test_tronca_omette_dalla_piu_vecchia():
    msg = _lunga()
    senza_sistema = stima_token(msg[1:])
    # basta omettere la prima risposta
    out = tronca(msg, senza_sistema - 50)
    assert out[2]["content"] == OMESSA
    assert out[6]["content"] == "B" * 300
    assert out[8]["content"] == "C" * 300


def test_tronca_conserva_utente_e_ultima_risposta():
    msg = _lunga()
    originale = copy.deepcopy(msg)
    tutte_omesse = copy.deepcopy(msg)
    tutte_omesse[2]["content"] = tutte_omesse[6]["content"] = OMESSA
    out = tronca(msg, stima_token(tutte_omesse[1:]))
    assert msg == originale
    assert [m["content"] for m in out if m["role"] == "user"] == ["u1", "u2", "u3", "u4"]
    assert out[8]["content"] == "C" * 300
    assert out[2]["content"] == OMESSA and out[6]["content"] == OMESSA
    assert [m for m in out if m["role"] == "tool"] == [m for m in msg if m["role"] == "tool"]
    assert out[4] == msg[4]


def test_tronca_impossibile_contesto_superato():
    with pytest.raises(ErroreAgente) as e:
        tronca(_lunga(), 5)
    assert e.value.codice == "contesto_superato"


def test_stima_token_prudente():
    assert stima_token("a" * 300) == 100
    assert stima_token("a" * 301) == 101
    assert stima_token([{"a": "b"}]) == -(-len('[{"a": "b"}]') // 3)


def test_spazio_cronologia():
    assert spazio_cronologia(1000, "a" * 300, 100) == 800
    assert spazio_cronologia(100, "a" * 300, 100) == -100


def test_tronca_non_omette_mai_l_ultima_risposta():
    # lo spazio basterebbe solo omettendo anche l'ultima risposta: errore, non omissione
    msg = _lunga()
    tutte = copy.deepcopy(msg)
    for i in (2, 6, 8):
        tutte[i]["content"] = OMESSA
    with pytest.raises(ErroreAgente) as e:
        tronca(msg, stima_token(tutte[1:]))
    assert e.value.codice == "contesto_superato"


def test_tronca_una_sola_risposta_troppo_lunga():
    msg = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "u"},
        {"role": "assistant", "content": "A" * 300},
        {"role": "user", "content": "u2"},
    ]
    omessa = copy.deepcopy(msg)
    omessa[2]["content"] = OMESSA
    with pytest.raises(ErroreAgente) as e:
        tronca(msg, stima_token(omessa[1:]))  # entrerebbe solo omettendo la risposta
    assert e.value.codice == "contesto_superato"
    assert msg[2]["content"] == "A" * 300


def test_id_chiamate_contano_ogni_risposta_assistente():
    msg = costruisci_messaggi("P", [
        {"ruolo": "utente", "contenuto": "a"},
        {"ruolo": "assistente", "contenuto": "senza strumenti"},
        {"ruolo": "utente", "contenuto": "b"},
        {"ruolo": "assistente", "contenuto": "con strumenti", "strumenti": [
            {"nome": "x", "argomenti": {}, "esito": "ok", "risultato_sintesi": "r"},
            {"nome": "y", "argomenti": {}, "esito": "ok", "risultato_sintesi": "r"}]},
    ])
    ids = [c["id"] for m in msg if m.get("tool_calls") for c in m["tool_calls"]]
    assert ids == ["storico-2-1", "storico-2-2"]
