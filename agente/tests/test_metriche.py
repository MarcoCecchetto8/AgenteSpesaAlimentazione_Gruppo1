"""Test delle metriche del turno (DA-16, ADR-013), con orologio finto."""

from agente.lmstudio import RispostaModello
from agente.metriche import Metriche


class Orologio:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t


def risposta(token, t_primo, t_ultimo, pezzi=5):
    return RispostaModello(
        testo="x", chiamate=[], token_generati=token, pezzi=pezzi,
        t_primo=t_primo, t_ultimo=t_ultimo, testo_inviato=True,
    )


def test_ttft_dalla_prima_chiamata():
    o = Orologio(0)
    m = Metriche(o)
    m.inizio_turno()
    o.t = 10  # caricamento del modello: escluso
    m.inizio_chiamata()
    m.registra(risposta(10, 10.5, 12))
    o.t = 13
    assert m.risultato()["ttft_ms"] == 500


def test_token_sommati_e_tempo_generazione():
    o = Orologio(0)
    m = Metriche(o)
    m.inizio_turno()
    m.inizio_chiamata()
    m.registra(risposta(10, 1.0, 3.0))   # 2 s
    m.inizio_chiamata()                   # le chiamate seguenti non cambiano la base
    m.registra(risposta(20, 8.0, 12.0))  # 4 s, strumenti in mezzo esclusi
    o.t = 15
    r = m.risultato()
    assert r["token_generati"] == 30
    assert r["token_al_secondo"] == 5.0
    assert r["ttft_ms"] == 1000
    assert r["durata_ms"] == 15000


def test_token_mancanti_usa_pezzi():
    m = Metriche(Orologio())
    m.inizio_turno()
    m.inizio_chiamata()
    m.registra(risposta(None, 0.0, 2.0, pezzi=7))
    assert m.risultato()["token_generati"] == 7


def test_token_al_secondo_null_se_tempo_zero():
    m = Metriche(Orologio())
    m.inizio_turno()
    m.inizio_chiamata()
    m.registra(risposta(5, 1.0, 1.0))
    assert m.risultato()["token_al_secondo"] is None


def test_senza_dati_valori_null():
    m = Metriche(Orologio())
    r = m.risultato()
    assert r["ttft_ms"] is None and r["token_al_secondo"] is None
    assert r["durata_ms"] is None


def test_tutti_interi_tranne_token_al_secondo():
    o = Orologio(0)
    m = Metriche(o)
    m.inizio_turno()
    m.inizio_chiamata()
    m.registra(risposta(7, 0.3333, 1.7777))
    o.t = 2.5555
    r = m.risultato()
    assert isinstance(r["ttft_ms"], int)
    assert isinstance(r["token_generati"], int)
    assert isinstance(r["durata_ms"], int)
    assert isinstance(r["token_al_secondo"], float)
    assert r["token_al_secondo"] == round(r["token_al_secondo"], 1)
