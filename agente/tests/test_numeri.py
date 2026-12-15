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
    # La fonte dice «venti» in lettere: falso allarme accettato.
    assert numeri_senza_fonte("almeno 20 minuti", fonti) == [D(20)]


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
