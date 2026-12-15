"""Controllo dei numeri della risposta contro le fonti del turno (spec § 5.12 punto 2, COM-06)."""
import pytest
from decimal import Decimal

import agente.numeri as modulo
from agente.numeri import AVVISO_NUMERI, numeri, numeri_senza_fonte

D = Decimal


def test_avviso_testo_esatto():
    assert AVVISO_NUMERI == "\n\n⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali."


def test_numeri_base():
    assert numeri("1,1 g e 376.666666666667 kcal") == [D("1.1"), D("376.666666666667")]


def test_decimali_dei_json_non_diventano_migliaia():
    assert numeri("0.125") == [D("0.125")]
    assert numeri('{"grassi_g":0.125}') == [D("0.125")]


def test_arrotondamenti_e_virgola():
    fonti = ['{"sale_g":1.1,"energia_kcal":376.666666666667}']
    assert numeri_senza_fonte("1,1 g di sale e 377 kcal", fonti) == []
    assert numeri_senza_fonte("376,7 kcal", fonti) == []
    assert numeri_senza_fonte("380 kcal", fonti) == [D("380")]


def test_numero_enorme_non_manda_in_errore():
    # 1e30 arrotondato a tre decimali supera la precisione del contesto: InvalidOperation = non uguale.
    assert numeri_senza_fonte("0,001", ["1" + "0" * 30]) == [D("0.001")]


def test_fonti_lette_anche_senza_unire_le_migliaia():
    assert numeri_senza_fonte("1,1 g di sale", ['{"sale_g":1.125}']) == []
    assert numeri_senza_fonte("250 g", ["Latte 125 250 375"]) == []
    assert numeri_senza_fonte("circa 8 000–10 000 passi", ["60 minuti"]) == [D(8000), D(10000)]


def test_passi_inventati_della_fase_2():
    fonti = ["[direttiva 1, pag. 35] … quattro o cinque volte la settimana, un esercizio fisico di almeno venti "
             "minuti …", "[direttiva 10, pag. 170] … 60 minuti al giorno …"]
    assert numeri_senza_fonte("circa **8 000–10 000 passi**", fonti) == [D(8000), D(10000)]
    assert numeri_senza_fonte("circa 3.000-6.000 passi", fonti) == [D(3000), D(6000)]
    assert numeri_senza_fonte("almeno 60 minuti", fonti) == []
    # La fonte dice «venti» in lettere: dal § 5.13 sostiene «20».
    assert numeri_senza_fonte("almeno 20 minuti", fonti) == []
    assert numeri_senza_fonte("almeno 25 minuti", fonti) == [D(25)]


def test_elenchi_citazioni_e_prompt():
    risposta = "1. Cerca\n2. Verifica\n[direttiva 9, pag. 138] … CREA 2018 … chiama il 112"
    assert numeri_senza_fonte(risposta, ["… CREA 2018 … 112 …"]) == []


def test_fonti_solo_system_user_tool():
    messaggi = [
        {"role": "system", "content": "prompt"},
        {"role": "user", "content": "domanda"},
        {"role": "assistant", "content": "ho trovato 777", "tool_calls": [{"id": "1"}]},
        {"role": "assistant", "content": None},
        {"role": "tool", "tool_call_id": "1", "content": "risultato"},
    ]
    fonti = modulo.testi_delle_fonti(messaggi)
    assert fonti == ["prompt", "domanda", "risultato"]
    assert numeri_senza_fonte("777", fonti) == [D(777)]


FONTE_CITAZIONE = "[direttiva 9, pag. 138] … 10 g extra vergine di oliva 2 e ½ volte"


def test_citazione_in_grassetto_non_e_un_numero():
    assert numeri_senza_fonte("[**direttiva 9, pag. 138**] 10 g", [FONTE_CITAZIONE]) == []


def test_citazione_abbreviata_non_e_un_numero():
    assert numeri_senza_fonte("(Dir. 9, p. 138) 10 g", [FONTE_CITAZIONE]) == []


FONTE_TABELLA = ("[direttiva 9, pag. 138] Tabella 9.2 … 4-6 ANNI Quantità e frequenza giorno: "
                 "10 g extra vergine di oliva 2 e ½ volte")


@pytest.mark.parametrize("risposta", [
    "Secondo la direttiva 9 (pag. 138): 10 g",
    "direttiva 9 a pagina 138: 10 g",
    "La direttiva 9 consiglia 10 g",
    "(Direttiva 9 – pag. 138) 10 g",
])
def test_numeri_della_citazione_della_fonte_valgono_come_fonte(risposta):
    assert numeri_senza_fonte(risposta, [FONTE_TABELLA]) == []


def test_citazione_della_risposta_si_ignora_anche_se_non_e_nella_fonte():
    # La coerenza della citazione la controlla scegli_fonti, non il controllo dei numeri.
    assert numeri_senza_fonte("direttiva 7, pag. 99: 10 g", [FONTE_TABELLA]) == []


# --- § 5.13: meno falsi allarmi ---

def test_unita_di_riferimento_ignorate_nella_risposta():
    assert numeri_senza_fonte("il valore è indicato per 100 g", []) == []
    assert numeri_senza_fonte("Per 100 ML e ogni 100 grammi, /100 g, /100 ml, per 100 millilitri", []) == []
    tabella = "| Prodotto | Sale (g/100 g) |\n| A | 1,1 g |"
    assert numeri_senza_fonte(tabella, ['{"sale_g":1.1}']) == []
    assert numeri_senza_fonte("per 100 g: 5 g", []) == [D(5)]


FONTE_LETTERE = "almeno venti minuti di attività; mezz'ora - un’ora al giorno; due volte, cento passi"


def test_numeri_in_lettere_nelle_fonti():
    assert numeri_senza_fonte("almeno 20 minuti, 30-60 minuti al giorno", [FONTE_LETTERE]) == []
    assert numeri_senza_fonte("2 volte e 100 passi", [FONTE_LETTERE]) == []
    assert numeri_senza_fonte("almeno 25 minuti", [FONTE_LETTERE]) == [D(25)]
    # parola intera: «ventimila» e «dodici» non valgono
    assert numeri_senza_fonte("20", ["ventimila"]) == [D(20)]


def test_numeri_in_lettere_non_letti_nella_risposta():
    assert numeri_senza_fonte("almeno venti minuti", ["20 minuti"]) == []
    assert numeri(" venti minuti") == []


PRIMA = "Skyr: sale 1,1 g. Yogurt: sale 0,4 g."


def _storia(risposta_precedente: str, ultimo_utente="Quale ha meno sale?") -> list[dict]:
    return [
        {"role": "system", "content": "prompt"},
        {"role": "user", "content": "Confronta il sale"},
        {"role": "assistant", "content": risposta_precedente},
        {"role": "user", "content": ultimo_utente},
        {"role": "assistant", "content": None, "tool_calls": [{"id": "1"}]},
        {"role": "tool", "tool_call_id": "1", "content": "risultato"},
    ]


def test_risposta_precedente_senza_avviso_e_fonte():
    fonti = modulo.testi_delle_fonti(_storia(PRIMA), 4)
    assert numeri_senza_fonte("Lo yogurt: 0,4 g contro 1,1 g.", fonti) == []


def test_risposta_precedente_con_avviso_non_e_fonte():
    fonti = modulo.testi_delle_fonti(_storia(PRIMA + AVVISO_NUMERI), 4)
    assert numeri_senza_fonte("Lo yogurt: 0,4 g contro 1,1 g.", fonti) == [D("0.4"), D("1.1")]


def test_risposta_del_turno_in_corso_non_e_fonte_di_se_stessa():
    messaggi = [{"role": "system", "content": "p"}, {"role": "user", "content": "Quanti passi?"},
                {"role": "assistant", "content": "Servono 10.000 passi.", "tool_calls": [{"id": "1"}]}]
    assert numeri_senza_fonte("Servono 10.000 passi.", modulo.testi_delle_fonti(messaggi, 2)) == [D(10000)]


def test_messaggi_aggiunti_nel_turno_non_sono_fonti():
    # Dopo la risposta già mostrata il grafo può aggiungere un messaggio user (correzione o chiusura).
    messaggi = _storia(PRIMA)[:4] + [
        {"role": "assistant", "content": "Servono 10.000 passi.", "tool_calls": [{"id": "2"}]},
        {"role": "tool", "tool_call_id": "2", "content": "risultato"},
        {"role": "user", "content": "correzione"}]
    fonti = modulo.testi_delle_fonti(messaggi, 4)
    assert PRIMA in fonti and "Servono 10.000 passi." not in fonti
    assert numeri_senza_fonte("Servono 10.000 passi.", fonti) == [D(10000)]


def test_sei_verbo_non_e_il_numero_6():
    from agente.prompt import CATEGORIE, prompt_sistema
    assert numeri_senza_fonte("Ne bastano 6 g al giorno", [prompt_sistema(CATEGORIE, [])]) == [D(6)]
