"""Test del grafo e del turno completo (COM-02, COM-05, COM-06, spec § 8.4 e § 10).

Niente modello e niente rete: `LMStudioFinto` restituisce risposte scritte a
mano, `StrumentiFinti` gli esiti degli strumenti; si raccolgono gli eventi
che il turno manda all'app.
"""
import asyncio
import json
import logging
import types
from dataclasses import replace

import pytest

from agente.config import Config
from agente.cronologia import OMESSA
from agente.errori import ErroreAgente
from agente.eventi import formatta_evento
from agente.grafo import CHIUSURA, CORREZIONE_TESTUALE, esegui_turno, instrada
from agente.numeri import AVVISO_NUMERI
from agente.lmstudio import ChiamataStrumento, RispostaModello, StatoModello
from agente.strumenti import PROMEMORIA_LINGUA, PROMEMORIA_PATOLOGIA, EsitoStrumento, Strumenti, schema_openai
from tests.finti import Lento, LMStudioFinto, StrumentiFinti, apri_con, pezzi_chiamate, pezzi_testo

MODELLO = "modello-di-prova"
FINALE = "Gli Oro Saiwa contengono latte. Verifica sempre l'etichetta del prodotto."
TESTUALE = '<tool_call>{"name": "cerca_prodotto", "arguments": {"nome": "Oro Saiwa"}}</tool_call>'

# ---------------------------------------------------------------------------
# Aiuti
# ---------------------------------------------------------------------------


class Raccoglitore:
    """Fa da `emetti`: tiene gli eventi in ordine."""

    def __init__(self):
        self.eventi: list[tuple[str, dict]] = []

    async def __call__(self, tipo, dati):
        self.eventi.append((tipo, dati))

    def tipi(self) -> list[str]:
        return [t for t, _ in self.eventi]

    def di_tipo(self, tipo: str) -> list[dict]:
        return [d for t, d in self.eventi if t == tipo]

    def fasi(self) -> list[str]:
        return [d["fase"] for d in self.di_tipo("fase")]


class Orologio:
    """Orologio finto: il tempo avanza solo quando lo dice il test."""

    def __init__(self, t: float = 1000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t

    def avanza(self, secondi: float) -> None:
        self.t += secondi


def configurazione(**modifiche) -> Config:
    return replace(Config.da_env({}), **modifiche)


def richiesta(livello: str | None = "off", messaggi: list[dict] | None = None) -> dict:
    return {
        "versione": "0.1",
        "modello": MODELLO,
        "livello_ragionamento": livello,
        "messaggi": messaggi or [{"ruolo": "utente", "contenuto": "Gli Oro Saiwa contengono latte?"}],
    }


def esito_ok(sintesi: str = "1 prodotti: Oro Saiwa · Saiwa · 8001234567890") -> EsitoStrumento:
    return EsitoStrumento("ok", '{"esito":"ok"}', sintesi, None, [])


TOOLS = [
    schema_openai("cerca_prodotto", "Cerca un prodotto", {"type": "object", "properties": {}}),
    schema_openai("verifica_allergeni", "Verifica gli allergeni", {"type": "object", "properties": {}}),
    schema_openai("cerca_linee_guida", "Cerca nelle linee guida", {"type": "object", "properties": {}}),
]


# Per i test che non riguardano i codici a barre: il codice lo scrive l'utente,
# così il controllo dei codici inventati non ferma la chiamata.
RICHIESTA_CON_CODICE = [{"ruolo": "utente", "contenuto": "Il prodotto 8001234567890 contiene latte?"}]


def strumenti_di_base(**risposte) -> StrumentiFinti:
    tutte = {"cerca_prodotto": esito_ok(), "verifica_allergeni": esito_ok("Oro Saiwa · 800: latte → presente")}
    tutte.update(risposte)
    return StrumentiFinti(tutte, tools_openai=list(TOOLS))


async def esegui(lm, strumenti=None, config=None, orologio=None, req=None) -> Raccoglitore:
    emetti = Raccoglitore()
    strumenti = strumenti if strumenti is not None else strumenti_di_base()
    argomenti = {}
    if orologio is not None:
        argomenti["orologio"] = orologio
    await esegui_turno(req or richiesta(), config or configurazione(), lm, apri_con(strumenti), emetti, **argomenti)
    return emetti


def chiamata_prodotto() -> list:
    return pezzi_chiamate([("cerca_prodotto", {"nome": "Oro Saiwa"})])


class StrumentiAsincroni(StrumentiFinti):
    """Strumenti finti con risposte `async def` (per attese e parallelismo veri)."""

    async def esegui(self, nome, argomenti_json):
        self.chiamate.append((nome, argomenti_json))
        return await self.risposte[nome](argomenti_json)


# ---------------------------------------------------------------------------
# Instradamento (funzione pura)
# ---------------------------------------------------------------------------


def _stato(chiamate: int, iterazioni: int, inizio: float = 0.0) -> dict:
    ultima = RispostaModello(
        testo="", chiamate=[ChiamataStrumento(f"c{i}", "cerca_prodotto", "{}") for i in range(chiamate)],
        token_generati=1, pezzi=1, t_primo=None, t_ultimo=None, testo_inviato=False)
    return {"messaggi": [], "iterazioni": iterazioni, "inizio": inizio, "passaggi_linee_guida": [],
            "testo_finale": "", "ultima": ultima, "chiusura": False}


def test_instrada_tre_casi():
    config = configurazione(max_iterazioni=3, tempo_massimo_turno_s=570, margine_chiusura_s=60)
    assert instrada(_stato(chiamate=0, iterazioni=0), config, ora=1.0) == "fine"
    assert instrada(_stato(chiamate=0, iterazioni=3), config, ora=999.0) == "fine"  # l'arresto vince
    assert instrada(_stato(chiamate=1, iterazioni=0), config, ora=1.0) == "strumenti"
    assert instrada(_stato(chiamate=1, iterazioni=3), config, ora=1.0) == "chiusura"
    assert instrada(_stato(chiamate=2, iterazioni=0), config, ora=510.0) == "chiusura"  # 570 - 60
    assert instrada(_stato(chiamate=2, iterazioni=0), config, ora=509.9) == "strumenti"


# ---------------------------------------------------------------------------
# Turno completo
# ---------------------------------------------------------------------------


async def test_risposta_senza_strumenti():
    lm = LMStudioFinto([pezzi_testo(FINALE, pensiero="L'utente chiede del latte.")])
    strumenti = strumenti_di_base()
    emetti = await esegui(lm, strumenti)

    assert emetti.tipi() == ["fase", "fase", "thinking_delta", "fase", "text_delta", "metrics", "done"]
    assert emetti.fasi() == ["lettura_prompt", "ragionamento", "scrittura"]
    assert emetti.di_tipo("text_delta") == [{"testo": FINALE}]
    assert emetti.di_tipo("done") == [{}]
    metriche = emetti.di_tipo("metrics")[0]
    assert metriche["token_generati"] == 5
    assert isinstance(metriche["durata_ms"], int) and isinstance(metriche["ttft_ms"], int)
    # Una sola chiamata: livello «off» → reasoning_effort "none", nessun tool_choice, strumenti offerti.
    assert len(lm.chiamate) == 1
    chiamata = lm.chiamate[0]
    assert chiamata["modello"] == MODELLO
    assert chiamata["reasoning_effort"] == "none"
    assert chiamata["tool_choice"] is None
    assert chiamata["strumenti"] == TOOLS
    assert chiamata["messaggi"][0]["role"] == "system"
    assert chiamata["messaggi"][-1] == {"role": "user", "content": "Gli Oro Saiwa contengono latte?"}
    assert lm.flussi_chiusi == 1
    assert (strumenti.aperti, strumenti.chiusi) == (1, 1)


@pytest.mark.parametrize("livello, atteso", [("high", "high"), (None, None), ("on", None)])
async def test_livello_di_ragionamento_tradotto(livello, atteso):
    lm = LMStudioFinto([pezzi_testo(FINALE)])
    await esegui(lm, req=richiesta(livello=livello))
    assert lm.chiamate[0]["reasoning_effort"] == atteso


async def test_caricamento_modello():
    lm = LMStudioFinto([pezzi_testo(FINALE)], stato=StatoModello(esiste=True, caricato=False, contesto=None))
    emetti = await esegui(lm)

    assert emetti.fasi()[:2] == ["caricamento_modello", "lettura_prompt"]
    assert emetti.tipi()[:2] == ["fase", "fase"]
    assert lm.caricamenti == [(MODELLO, 16384)]
    assert emetti.tipi()[-1] == "done"


async def test_ciclo_con_strumenti_e_arresto():
    lm = LMStudioFinto([
        pezzi_chiamate([
            ("cerca_prodotto", {"nome": "Oro Saiwa", "categoria": "biscotti"}),
            ("verifica_allergeni", {"codice_a_barre": "8001234567890", "allergeni": ["latte"]}),
        ]),
        pezzi_testo(FINALE, pensiero="Il latte è presente."),  # pensiero nella seconda chiamata
    ])
    strumenti = strumenti_di_base()
    emetti = await esegui(lm, strumenti, req=richiesta(messaggi=RICHIESTA_CON_CODICE))

    tipi = emetti.tipi()
    assert tipi[-1] == "done"
    # Tutti i tool_start prima di qualunque tool_end; id univoci nel turno.
    avvii = emetti.di_tipo("tool_start")
    assert avvii == [
        {"invocazione_id": "inv-1", "nome": "cerca_prodotto",
         "argomenti": {"nome": "Oro Saiwa", "categoria": "biscotti"}},
        {"invocazione_id": "inv-2", "nome": "verifica_allergeni",
         "argomenti": {"codice_a_barre": "8001234567890", "allergeni": ["latte"]}},
    ]
    assert list(avvii[0]["argomenti"]) == ["nome", "categoria"]  # ordine del modello
    assert max(i for i, t in enumerate(tipi) if t == "tool_start") < min(i for i, t in enumerate(tipi) if t == "tool_end")
    fine = emetti.di_tipo("tool_end")
    assert sorted(f["invocazione_id"] for f in fine) == ["inv-1", "inv-2"]
    for f in fine:
        assert set(f) == {"invocazione_id", "nome", "esito", "risultato_sintesi", "errore"}
        assert f["esito"] == "ok" and f["errore"] is None
    assert {f["nome"] for f in fine} == {"cerca_prodotto", "verifica_allergeni"}
    # Una sola «fase: ragionamento», all'inizio della seconda chiamata (dopo gli strumenti):
    # il pensiero di quella chiamata non ne apre un'altra.
    assert emetti.fasi() == ["lettura_prompt", "ragionamento", "scrittura"]
    assert emetti.di_tipo("thinking_delta") == [{"testo": "Il latte è presente."}]
    assert tipi.index("fase", tipi.index("tool_end")) > max(i for i, t in enumerate(tipi) if t == "tool_end")
    # Messaggi per il modello alla seconda chiamata: assistant con tool_calls, poi un tool per chiamata.
    seconda = lm.chiamate[1]["messaggi"]
    assert seconda[-3] == {
        "role": "assistant", "content": None,
        "tool_calls": [
            {"id": "call_0", "type": "function", "function": {
                "name": "cerca_prodotto", "arguments": '{"nome": "Oro Saiwa", "categoria": "biscotti"}'}},
            {"id": "call_1", "type": "function", "function": {
                "name": "verifica_allergeni",
                "arguments": '{"codice_a_barre": "8001234567890", "allergeni": ["latte"]}'}},
        ],
    }
    # In fondo a ogni risultato il promemoria della lingua (spec rifiniture § 5.15).
    risultato = '{"esito":"ok"}\n' + PROMEMORIA_LINGUA
    assert seconda[-2] == {"role": "tool", "tool_call_id": "call_0", "content": risultato}
    assert seconda[-1] == {"role": "tool", "tool_call_id": "call_1", "content": risultato}
    assert [n for n, _ in strumenti.chiamate] == ["cerca_prodotto", "verifica_allergeni"]


async def test_strumenti_della_stessa_risposta_in_parallelo():
    """Le chiamate della stessa risposta partono insieme: la seconda finisce prima della prima."""
    sblocca = asyncio.Event()

    async def lento(argomenti_json):
        await sblocca.wait()
        return esito_ok()

    async def veloce(argomenti_json):
        sblocca.set()
        return esito_ok("Oro Saiwa · 800: latte → presente")

    strumenti = StrumentiAsincroni({"cerca_prodotto": lento, "verifica_allergeni": veloce}, tools_openai=list(TOOLS))
    lm = LMStudioFinto([
        pezzi_chiamate([("cerca_prodotto", {"nome": "Oro Saiwa"}), ("verifica_allergeni", {"codice_a_barre": "8001234567890"})]),
        pezzi_testo(FINALE),
    ])
    emetti = await asyncio.wait_for(esegui(lm, strumenti, req=richiesta(messaggi=RICHIESTA_CON_CODICE)), timeout=5)
    assert [f["invocazione_id"] for f in emetti.di_tipo("tool_end")] == ["inv-2", "inv-1"]
    # I messaggi tool restano nell'ordine delle chiamate, non in quello di fine.
    assert [m["tool_call_id"] for m in lm.chiamate[1]["messaggi"] if m["role"] == "tool"] == ["call_0", "call_1"]
    assert emetti.tipi()[-1] == "done"


async def test_max_iterazioni_chiusura():
    lm = LMStudioFinto([chiamata_prodotto(), chiamata_prodotto(), chiamata_prodotto(), pezzi_testo(FINALE)])
    strumenti = strumenti_di_base()
    emetti = await esegui(lm, strumenti, config=configurazione(max_iterazioni=2))

    assert len(lm.chiamate) == 4
    assert [c["tool_choice"] for c in lm.chiamate] == [None, None, None, "none"]
    ultima = lm.chiamate[-1]
    assert ultima["strumenti"] == TOOLS  # gli strumenti restano nella richiesta di chiusura
    assert ultima["messaggi"][-1] == {"role": "user", "content": CHIUSURA}
    # La terza risposta (chiamate non eseguite) non entra nei messaggi: 2 giri di strumenti.
    assert sum(1 for m in ultima["messaggi"] if m.get("tool_calls")) == 2
    assert len(strumenti.chiamate) == 2
    assert [d["invocazione_id"] for d in emetti.di_tipo("tool_start")] == ["inv-1", "inv-2"]
    assert emetti.di_tipo("text_delta") == [{"testo": FINALE}]
    assert emetti.fasi() == ["lettura_prompt", "ragionamento", "ragionamento", "ragionamento", "scrittura"]
    assert emetti.tipi()[-2:] == ["metrics", "done"]


@pytest.mark.parametrize("chiusura", [
    chiamata_prodotto(),                                    # chiama ancora uno strumento
    pezzi_testo(""),                                        # nessun testo
    pezzi_testo(TESTUALE),                                  # chiamata scritta come testo
], ids=["strumento", "vuota", "testuale"])
async def test_chiusura_fallita_limite_iterazioni(chiusura):
    lm = LMStudioFinto([chiamata_prodotto(), chiamata_prodotto(), chiusura])
    emetti = await esegui(lm, config=configurazione(max_iterazioni=1))

    assert lm.chiamate[-1]["tool_choice"] == "none"
    assert emetti.tipi()[-1] == "error"
    assert emetti.di_tipo("error") == [{
        "codice": "limite_iterazioni",
        "messaggio": "L'agente ha raggiunto il numero massimo di passaggi senza concludere.",
    }]
    assert "metrics" not in emetti.tipi() and "done" not in emetti.tipi()


async def test_chiusura_con_errore_di_lm_studio_mantiene_il_codice():
    """Un errore vero durante la chiusura (LM Studio spento, stream interrotto) non viene mascherato."""
    lm = LMStudioFinto([chiamata_prodotto(), chiamata_prodotto(), ErroreAgente("lm_studio_interrotto")])
    emetti = await esegui(lm, config=configurazione(max_iterazioni=1))

    assert lm.chiamate[-1]["tool_choice"] == "none"
    assert [d["codice"] for d in emetti.di_tipo("error")] == ["lm_studio_interrotto"]
    assert emetti.tipi()[-1] == "error"


@pytest.mark.parametrize("dove, passo, attese, esito", [
    # Gli strumenti portano il turno a 520 s (oltre 570 - 60): chiusura prima della chiamata, con 50 s di tempo.
    ("strumenti", 520, [None, "none"], "done"),
    # Ogni chiamata al modello «dura» 260 s: dopo la seconda risposta (520 s) si va in chiusura.
    ("modello", 260, [None, None, "none"], "done"),
    # Ogni chiamata «dura» 300 s: la chiusura partirebbe a 600 s, oltre la scadenza di 570 s.
    ("modello", 300, [None, None], "tempo_esaurito"),
], ids=["durante_gli_strumenti", "durante_il_modello", "chiusura_oltre_la_scadenza"])
async def test_tempo_massimo(dove, passo, attese, esito):
    """Oltre 570 - 60 s: si passa alla chiusura, sia prima di una chiamata sia dopo una risposta."""
    orologio = Orologio()
    config = configurazione(tempo_massimo_turno_s=570, margine_chiusura_s=60, max_iterazioni=6)
    if dove == "strumenti":
        def lento(argomenti_json):
            orologio.avanza(passo)
            return esito_ok()
        strumenti = strumenti_di_base(cerca_prodotto=lento)
        lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo(FINALE)])
    else:
        strumenti = strumenti_di_base()
        lm = LMStudioFinto([chiamata_prodotto(), chiamata_prodotto(), pezzi_testo(FINALE)],
                           prima_della_chiamata=lambda: orologio.avanza(passo))
    emetti = await esegui(lm, strumenti, config=config, orologio=orologio)

    assert [c["tool_choice"] for c in lm.chiamate] == attese
    if esito == "done":
        assert lm.chiamate[-1]["messaggi"][-1] == {"role": "user", "content": CHIUSURA}
        assert emetti.tipi()[-1] == "done"
        assert emetti.di_tipo("text_delta") == [{"testo": FINALE}]
    else:
        assert [d["codice"] for d in emetti.di_tipo("error")] == [esito]
        assert emetti.tipi()[-1] == "error"


@pytest.mark.parametrize("dove", ["chiamata_normale", "chiusura"])
async def test_scadenza_rigida_durante_una_chiamata(dove):
    """Una chiamata lenta si interrompe alla scadenza del turno (tempo vero): `tempo_esaurito`, stream chiuso."""
    config = configurazione(tempo_massimo_turno_s=0.3, margine_chiusura_s=0, max_iterazioni=1)
    lenta = Lento(pezzi_testo(FINALE), attesa_s=5)
    if dove == "chiamata_normale":
        lm = LMStudioFinto([lenta])
        attese = [None]
    else:
        lm = LMStudioFinto([chiamata_prodotto(), chiamata_prodotto(), lenta])
        attese = [None, None, "none"]
    emetti = await asyncio.wait_for(esegui(lm, config=config), timeout=3)

    assert [c["tool_choice"] for c in lm.chiamate] == attese
    assert [d["codice"] for d in emetti.di_tipo("error")] == ["tempo_esaurito"]
    assert emetti.tipi()[-1] == "error"
    assert "text_delta" not in emetti.tipi()
    assert lm.flussi_aperti == len(attese) and lm.flussi_chiusi == lm.flussi_aperti


async def test_tempo_massimo_chiusura_fallita():
    orologio = Orologio()

    def lento(argomenti_json):
        orologio.avanza(520)   # oltre 570 - 60, ma prima della scadenza: la chiusura parte
        return esito_ok()

    lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo("")])
    emetti = await esegui(lm, strumenti_di_base(cerca_prodotto=lento), orologio=orologio)

    assert lm.chiamate[-1]["tool_choice"] == "none"
    assert [d["codice"] for d in emetti.di_tipo("error")] == ["tempo_esaurito"]
    assert emetti.tipi()[-1] == "error"


@pytest.mark.parametrize("domanda, atteso", [
    ("Ho la gastrite: lo Skyr Danone contiene latte?", True),
    ("Lo Skyr Danone contiene latte?", False),
])
async def test_promemoria_patologia_nel_turno(domanda, atteso):
    lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo(FINALE)])
    await esegui(lm, req=richiesta(messaggi=[{"ruolo": "utente", "contenuto": domanda}]))

    risultato = lm.chiamate[1]["messaggi"][-1]
    assert risultato["role"] == "tool"
    assert risultato["content"].endswith(PROMEMORIA_PATOLOGIA) is atteso
    # Il promemoria della lingua c'è sempre e viene prima di quello della patologia.
    coda = PROMEMORIA_LINGUA + ("\n" + PROMEMORIA_PATOLOGIA if atteso else "")
    assert risultato["content"].endswith("\n" + coda)


async def test_strumento_in_errore_non_fatale():
    errore = EsitoStrumento("errore", '{"errore": "catalogo_non_disponibile", "messaggio": "Catalogo assente."}',
                            None, "Catalogo assente.", [])
    lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo("Il catalogo non è disponibile in questo momento.")])
    emetti = await esegui(lm, strumenti_di_base(cerca_prodotto=errore))

    assert emetti.di_tipo("tool_end") == [{
        "invocazione_id": "inv-1", "nome": "cerca_prodotto", "esito": "errore",
        "risultato_sintesi": None, "errore": "Catalogo assente.",
    }]
    assert lm.chiamate[1]["messaggi"][-1]["content"] == errore.per_modello + "\n" + PROMEMORIA_LINGUA
    assert emetti.tipi()[-1] == "done"
    assert "error" not in emetti.tipi()


async def test_argomenti_non_json_errore_non_fatale():
    # Nessuna risposta programmata per cerca_prodotto: decide `Strumenti.esegui` (argomenti non validi).
    strumenti = StrumentiFinti({}, tools_openai=list(TOOLS))
    lm = LMStudioFinto([pezzi_chiamate([("cerca_prodotto", '{"nome": "Oro')]), pezzi_testo(FINALE)])
    emetti = await esegui(lm, strumenti)

    assert emetti.di_tipo("tool_start") == [{"invocazione_id": "inv-1", "nome": "cerca_prodotto", "argomenti": {}}]
    fine = emetti.di_tipo("tool_end")[0]
    assert fine["esito"] == "errore" and fine["errore"] == "argomenti non validi"
    assert fine["risultato_sintesi"] is None
    # Il modello riceve l'errore e può correggersi; gli argomenti originali restano nei suoi messaggi.
    messaggi = lm.chiamate[1]["messaggi"]
    assert messaggi[-2]["tool_calls"][0]["function"]["arguments"] == '{"nome": "Oro'
    assert messaggi[-1]["content"].startswith("Errore argomenti_non_validi: ")
    assert emetti.tipi()[-1] == "done"
    assert "error" not in emetti.tipi()


async def test_strumento_sconosciuto_errore_non_fatale():
    lm = LMStudioFinto([pezzi_chiamate([("ordina_pizza", {"gusto": "margherita"})]), pezzi_testo(FINALE)])
    emetti = await esegui(lm)

    assert emetti.di_tipo("tool_start")[0]["nome"] == "ordina_pizza"
    fine = emetti.di_tipo("tool_end")[0]
    assert fine["nome"] == "ordina_pizza"
    assert fine["esito"] == "errore" and fine["errore"] == "strumento non disponibile"
    assert lm.chiamate[1]["messaggi"][-1]["content"].startswith("Errore strumento_non_disponibile: ")
    assert emetti.tipi()[-1] == "done"


@pytest.mark.parametrize("seconda, esito", [
    (pezzi_testo(FINALE), "done"),
    (pezzi_testo(TESTUALE), "risposta_modello_non_valida"),
], ids=["poi_valida", "due_volte"])
async def test_chiamata_testuale_riprova_una_volta(seconda, esito):
    lm = LMStudioFinto([pezzi_testo(TESTUALE), seconda])
    strumenti = strumenti_di_base()
    emetti = await esegui(lm, strumenti, config=configurazione(max_iterazioni=1))

    assert len(lm.chiamate) == 2
    assert lm.chiamate[1]["messaggi"][-1] == {"role": "user", "content": CORREZIONE_TESTUALE}
    assert lm.chiamate[1]["tool_choice"] is None  # il nuovo tentativo non è una chiusura
    assert strumenti.chiamate == []
    # La chiamata scritta come testo non arriva mai all'utente.
    assert all(TESTUALE not in d["testo"] for d in emetti.di_tipo("text_delta"))
    if esito == "done":
        assert emetti.tipi()[-2:] == ["metrics", "done"]
        assert emetti.di_tipo("text_delta") == [{"testo": FINALE}]
    else:
        assert [d["codice"] for d in emetti.di_tipo("error")] == [esito]
        assert emetti.tipi()[-1] == "error"


@pytest.mark.parametrize("testo", ["", "   \n "])
async def test_risposta_vuota(testo):
    lm = LMStudioFinto([pezzi_testo(testo)])
    emetti = await esegui(lm)
    assert emetti.tipi()[-1] == "error"
    assert [d["codice"] for d in emetti.di_tipo("error")] == ["risposta_vuota"]


async def test_modello_non_trovato():
    lm = LMStudioFinto([], stato=StatoModello(esiste=False, caricato=False, contesto=None))
    strumenti = strumenti_di_base()
    emetti = await esegui(lm, strumenti)

    assert emetti.eventi == [("error", {
        "codice": "modello_non_trovato",
        "messaggio": "Il modello scelto non è installato in LM Studio: scegline un altro.",
    })]
    assert lm.chiamate == [] and strumenti.aperti == 0


async def test_lm_studio_spento():
    lm = LMStudioFinto([], errore_stato=ErroreAgente("lm_studio_non_raggiungibile"))
    emetti = await esegui(lm)
    assert emetti.eventi == [("error", {
        "codice": "lm_studio_non_raggiungibile",
        "messaggio": "LM Studio non risponde: verifica che sia acceso con il server attivo.",
    })]


async def test_caricamento_fallito():
    class NonCarica(LMStudioFinto):
        async def carica(self, modello, contesto):
            raise ErroreAgente("caricamento_modello_fallito")

    lm = NonCarica([], stato=StatoModello(esiste=True, caricato=False, contesto=None))
    emetti = await esegui(lm)
    assert emetti.tipi() == ["fase", "error"]
    assert emetti.di_tipo("error")[0]["codice"] == "caricamento_modello_fallito"


def _passaggio(pagina: int, chunk: str) -> dict:
    return {"chunk_id": chunk, "documento": "Linee guida CREA 2018", "direttiva": "6",
            "sezione": "Zuccheri", "pagina": pagina, "url": None, "testo": "…"}


def _strumenti_linee_guida() -> StrumentiFinti:
    passaggi = [_passaggio(92, "c-92"), _passaggio(93, "c-93"), _passaggio(94, "c-94")]
    esito = EsitoStrumento("ok", "[direttiva 6, pag. 92] Zuccheri — …", "3 passaggi: dir. 6 p. 92, dir. 6 p. 93, dir. 6 p. 94",
                           None, passaggi)
    return strumenti_di_base(cerca_linee_guida=esito)


async def test_fonti_solo_citate(caplog):
    caplog.set_level(logging.INFO, logger="agente.grafo")
    lm = LMStudioFinto([
        pezzi_chiamate([("cerca_linee_guida", {"domanda": "zuccheri"})]),
        pezzi_testo("Limita gli zuccheri aggiunti [direttiva 6, pag. 93]. Verifica sempre l'etichetta."),
    ])
    emetti = await esegui(lm, _strumenti_linee_guida())

    assert emetti.tipi()[-3:] == ["sources", "metrics", "done"]
    assert emetti.di_tipo("sources") == [{"fonti": [{
        "documento": "Linee guida CREA 2018", "direttiva": "6", "sezione": "Zuccheri",
        "pagina": 93, "url": None, "chunk_id": "c-93",
    }]}]
    assert "passaggi ricevuti 3, citati 1, citazioni non valide 0" in caplog.text


class SessioneLineeGuidaFinta:
    """Sessione MCP finta: «vuoto» se gli argomenti hanno il filtro `direttiva`, un passaggio senza."""

    async def call_tool(self, nome, argomenti):
        if "direttiva" in argomenti:
            testo = json.dumps({"esito": "vuoto", "motivo": "Nessun passaggio supera la soglia."})
        else:
            testo = json.dumps({"esito": "ok", "query": argomenti["query"], "direttiva": None, "risultati": [{
                "chunk_id": "c-92", "documento": "Linee guida CREA 2018", "direttiva": "6",
                "sezione": "Zuccheri", "pagina": 92, "url": None, "testo": "Limita i dolci.",
                "punteggio": 0.6}]})
        return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=testo)], isError=False)


async def test_turno_con_strumenti_veri_filtro_vuoto_ripetuto_senza_filtro():
    strumenti = Strumenti(list(TOOLS), [], {"cerca_linee_guida": SessioneLineeGuidaFinta()})
    strumenti.aperti = strumenti.chiusi = 0  # `apri_con` li conta
    lm = LMStudioFinto([
        pezzi_chiamate([("cerca_linee_guida", {"query": "dolci", "direttiva": "3"})]),
        pezzi_testo("Limita i dolci [direttiva 6, pag. 92]. Verifica sempre l'etichetta."),
    ])
    emetti = await esegui(lm, strumenti)

    assert [d["nome"] for d in emetti.di_tipo("tool_start")] == ["cerca_linee_guida"]
    fine = emetti.di_tipo("tool_end")
    assert len(fine) == 1 and fine[0]["nome"] == "cerca_linee_guida" and fine[0]["esito"] == "ok"
    assert fine[0]["risultato_sintesi"].startswith("direttiva 3: nessun passaggio; su tutte:")
    fonti = emetti.di_tipo("sources")[0]["fonti"]
    assert [f["pagina"] for f in fonti] == [92]
    assert fonti[0]["documento"] == "Linee guida CREA 2018"


async def test_chiamata_testuale_registrata_nel_log(caplog):
    caplog.set_level(logging.INFO, logger="agente.grafo")
    lm = LMStudioFinto([pezzi_testo(TESTUALE), pezzi_testo(FINALE)])
    await esegui(lm)

    righe = [r.getMessage() for r in caplog.records if "scritta come testo" in r.getMessage()]
    assert len(righe) == 1
    assert "formato: <tool_call>" in righe[0]
    assert MODELLO in righe[0]
    assert "Oro Saiwa" not in righe[0]


async def test_nessuna_fonte_senza_citazioni(caplog):
    caplog.set_level(logging.INFO, logger="agente.grafo")
    lm = LMStudioFinto([
        pezzi_chiamate([("cerca_linee_guida", {"domanda": "zuccheri"})]),
        pezzi_testo("Le linee guida consigliano di limitare gli zuccheri aggiunti."),
    ])
    emetti = await esegui(lm, _strumenti_linee_guida())

    assert "sources" not in emetti.tipi()
    assert emetti.tipi()[-2:] == ["metrics", "done"]
    assert "passaggi ricevuti 3, citati 0, citazioni non valide 0" in caplog.text


async def test_contesto_superato_durante_il_turno():
    enorme = EsitoStrumento("ok", "x" * 9000, "1 prodotti", None, [])  # ~3000 token stimati
    lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo(FINALE)],
                       stato=StatoModello(esiste=True, caricato=True, contesto=2500))
    emetti = await esegui(lm, strumenti_di_base(cerca_prodotto=enorme),
                          config=configurazione(riserva_turno_token=100))

    assert len(lm.chiamate) == 1  # la seconda chiamata non parte
    assert emetti.tipi()[-1] == "error"
    assert [d["codice"] for d in emetti.di_tipo("error")] == ["contesto_superato"]


async def test_cronologia_troncata_a_inizio_turno():
    vecchia = "Risposta vecchia molto lunga. " * 200   # ~2000 token stimati
    messaggi = [
        {"ruolo": "utente", "contenuto": "Prima domanda"},
        {"ruolo": "assistente", "contenuto": vecchia},
        {"ruolo": "utente", "contenuto": "Seconda domanda"},
        {"ruolo": "assistente", "contenuto": "Ultima risposta"},
        {"ruolo": "utente", "contenuto": "Terza domanda"},
    ]
    lm = LMStudioFinto([pezzi_testo(FINALE)], stato=StatoModello(esiste=True, caricato=True, contesto=3000))
    emetti = await esegui(lm, config=configurazione(riserva_turno_token=500), req=richiesta(messaggi=messaggi))

    inviati = lm.chiamate[0]["messaggi"]
    assert [m["content"] for m in inviati if m["role"] == "assistant"] == [OMESSA, "Ultima risposta"]
    assert emetti.tipi()[-1] == "done"


async def test_contesto_predefinito_se_lm_studio_non_lo_dice():
    """Modello caricato ma contesto ignoto: si usa CONTESTO_PREDEFINITO_TOKEN."""
    vecchia = "Risposta vecchia molto lunga. " * 200
    messaggi = [
        {"ruolo": "utente", "contenuto": "Prima domanda"},
        {"ruolo": "assistente", "contenuto": vecchia},
        {"ruolo": "utente", "contenuto": "Seconda domanda"},
        {"ruolo": "assistente", "contenuto": "Ultima risposta"},
        {"ruolo": "utente", "contenuto": "Terza domanda"},
    ]
    lm = LMStudioFinto([pezzi_testo(FINALE)], stato=StatoModello(esiste=True, caricato=True, contesto=None))
    await esegui(lm, config=configurazione(riserva_turno_token=500, contesto_predefinito_token=3000),
                 req=richiesta(messaggi=messaggi))
    assert [m["content"] for m in lm.chiamate[0]["messaggi"] if m["role"] == "assistant"][0] == OMESSA


async def test_strumento_mcp_non_disponibile():
    strumenti = StrumentiFinti({"cerca_prodotto": esito_ok()}, tools_openai=[TOOLS[0]],
                               non_disponibili=["cerca_linee_guida"])
    lm = LMStudioFinto([pezzi_testo(FINALE)])
    emetti = await esegui(lm, strumenti)

    nomi = [t["function"]["name"] for t in lm.chiamate[0]["strumenti"]]
    assert nomi == ["cerca_prodotto"]
    prompt = lm.chiamate[0]["messaggi"][0]["content"]
    assert "Lo strumento cerca_linee_guida non è disponibile in questo momento" in prompt
    assert emetti.tipi()[-1] == "done"


async def test_testo_gia_inviato_poi_strumento():
    """Caso raro (spec § 9.4): testo già partito come risposta, poi una chiamata a strumento."""
    lungo = "Sto controllando il catalogo per te. " * 10   # oltre i 200 caratteri del buffer
    lm = LMStudioFinto([
        pezzi_chiamate([("cerca_prodotto", {"nome": "Oro Saiwa"})], testo=lungo),
        pezzi_testo(FINALE),
    ])
    emetti = await esegui(lm)

    assert emetti.fasi() == ["lettura_prompt", "scrittura", "ragionamento", "scrittura"]
    assert emetti.tipi()[-1] == "done"
    assert lm.chiamate[1]["messaggi"][-2]["content"] == lungo


async def test_eccezione_imprevista_errore_interno(caplog):
    def rotto(argomenti_json):
        raise RuntimeError("guasto inatteso")

    strumenti = strumenti_di_base(cerca_prodotto=rotto)
    lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo(FINALE)])
    emetti = await esegui(lm, strumenti)

    assert emetti.tipi()[-1] == "error"
    assert emetti.di_tipo("error") == [{"codice": "errore_interno_agente", "messaggio": "Errore interno dell'agente."}]
    assert "RuntimeError" in caplog.text
    assert "guasto inatteso" not in caplog.text and "Traceback" not in caplog.text
    assert strumenti.chiusi == 1


async def test_errore_imprevisto_annulla_gli_altri_strumenti():
    """Un'eccezione imprevista in uno strumento annulla gli altri: dopo `error` nessun `tool_end`."""
    finito = asyncio.Event()

    async def lento(argomenti_json):
        await asyncio.sleep(0.2)
        finito.set()
        return esito_ok()

    async def rotto(argomenti_json):
        raise RuntimeError("guasto inatteso")

    strumenti = StrumentiAsincroni({"cerca_prodotto": lento, "verifica_allergeni": rotto}, tools_openai=list(TOOLS))
    lm = LMStudioFinto([
        pezzi_chiamate([("cerca_prodotto", {"nome": "Oro Saiwa"}), ("verifica_allergeni", {"codice_a_barre": "8001234567890"})]),
        pezzi_testo(FINALE),
    ])
    emetti = await esegui(lm, strumenti, req=richiesta(messaggi=RICHIESTA_CON_CODICE))
    await asyncio.sleep(0.4)   # se lo strumento lento fosse ancora vivo, qui manderebbe il suo tool_end

    assert emetti.di_tipo("error") == [{"codice": "errore_interno_agente", "messaggio": "Errore interno dell'agente."}]
    assert emetti.tipi()[-1] == "error"
    assert "tool_end" not in emetti.tipi()
    assert not finito.is_set()
    assert strumenti.chiusi == 1


async def test_cancellazione_non_catturata():
    """Se l'app chiude la connessione il turno viene cancellato: niente `error`, strumenti chiusi."""
    partito = asyncio.Event()

    async def bloccato(argomenti_json):
        partito.set()
        await asyncio.sleep(60)

    strumenti = StrumentiAsincroni({"cerca_prodotto": bloccato}, tools_openai=list(TOOLS))
    lm = LMStudioFinto([chiamata_prodotto(), pezzi_testo(FINALE)])
    emetti = Raccoglitore()
    turno = asyncio.create_task(esegui_turno(richiesta(), configurazione(), lm, apri_con(strumenti), emetti))
    await asyncio.wait_for(partito.wait(), timeout=5)
    turno.cancel()
    with pytest.raises(asyncio.CancelledError):
        await turno
    assert "error" not in emetti.tipi() and "done" not in emetti.tipi()
    assert strumenti.chiusi == 1


# ---------------------------------------------------------------------------
# Garanzie su tutti gli scenari
# ---------------------------------------------------------------------------


def _scenari():
    """(nome, funzione che prepara lm, strumenti, config, orologio)."""
    def base(lm, strumenti=None, config=None, orologio=None):
        return lm, strumenti or strumenti_di_base(), config or configurazione(), orologio

    def tempo():
        orologio = Orologio()

        def lento(argomenti_json):
            orologio.avanza(520)
            return esito_ok()
        return base(LMStudioFinto([chiamata_prodotto(), pezzi_testo("")]),
                    strumenti_di_base(cerca_prodotto=lento), orologio=orologio)

    return {
        "senza_strumenti": lambda: base(LMStudioFinto([pezzi_testo(FINALE)])),
        "caricamento": lambda: base(LMStudioFinto(
            [pezzi_testo(FINALE)], stato=StatoModello(esiste=True, caricato=False, contesto=None))),
        "ciclo": lambda: base(LMStudioFinto([chiamata_prodotto(), pezzi_testo(FINALE)])),
        "chiusura_ok": lambda: base(LMStudioFinto(
            [chiamata_prodotto(), chiamata_prodotto(), pezzi_testo(FINALE)]), config=configurazione(max_iterazioni=1)),
        "chiusura_fallita": lambda: base(LMStudioFinto(
            [chiamata_prodotto(), chiamata_prodotto(), chiamata_prodotto()]), config=configurazione(max_iterazioni=1)),
        "tempo_esaurito": tempo,
        "testuale_due_volte": lambda: base(LMStudioFinto([pezzi_testo(TESTUALE), pezzi_testo(TESTUALE)])),
        "vuota": lambda: base(LMStudioFinto([pezzi_testo("")])),
        "modello_non_trovato": lambda: base(LMStudioFinto(
            [], stato=StatoModello(esiste=False, caricato=False, contesto=None))),
        "lm_studio_spento": lambda: base(LMStudioFinto([], errore_stato=ErroreAgente("lm_studio_non_raggiungibile"))),
        "interrotto": lambda: base(LMStudioFinto([chiamata_prodotto(), ErroreAgente("lm_studio_interrotto")])),
        "fonti": lambda: base(LMStudioFinto([
            pezzi_chiamate([("cerca_linee_guida", {"domanda": "zuccheri"})]),
            pezzi_testo("Limita gli zuccheri [direttiva 6, pag. 92]."),
        ]), _strumenti_linee_guida()),
        "contesto_superato": lambda: base(LMStudioFinto(
            [chiamata_prodotto(), pezzi_testo(FINALE)], stato=StatoModello(esiste=True, caricato=True, contesto=2500)),
            strumenti_di_base(cerca_prodotto=EsitoStrumento("ok", "x" * 9000, "1 prodotti", None, [])),
            configurazione(riserva_turno_token=100)),
    }


@pytest.mark.parametrize("nome", list(_scenari()))
async def test_eventi_tutti_con_ts_ms_e_fine_garantita(nome):
    lm, strumenti, config, orologio = _scenari()[nome]()
    emetti = await esegui(lm, strumenti, config=config, orologio=orologio)
    tipi = emetti.tipi()

    # L'ultimo evento è `done` o `error`, e ce n'è uno solo dei due.
    assert tipi[-1] in ("done", "error")
    assert tipi.count("done") + tipi.count("error") == 1
    if tipi[-1] == "error":
        assert "metrics" not in tipi and "sources" not in tipi
    else:
        assert tipi[-2] == "metrics"
    # Il `ts_ms` lo aggiunge il server: qui non c'è, e ogni evento diventa SSE valido con `ts_ms` intero.
    for tipo, dati in emetti.eventi:
        assert isinstance(dati, dict) and "ts_ms" not in dati
        riga_data = formatta_evento(tipo, dati).splitlines()[1]
        assert isinstance(json.loads(riga_data.removeprefix("data: "))["ts_ms"], int)
    # Le sessioni degli strumenti, se aperte, sono sempre chiuse.
    assert strumenti.aperti == strumenti.chiusi
    # Ogni stream di LM Studio aperto è stato chiuso.
    assert lm.flussi_chiusi == lm.flussi_aperti


# ---------------------------------------------------------------------------
# Codici a barre inventati (fase 2 del Task 14): la chiamata non parte
# ---------------------------------------------------------------------------


async def test_codice_inventato_non_esegue_lo_strumento(caplog):
    caplog.set_level(logging.INFO, logger="agente")
    lm = LMStudioFinto([
        pezzi_chiamate([("verifica_allergeni", {"codice_a_barre": "8002200000001", "allergeni": ["latte"]})]),
        pezzi_testo(FINALE),
    ])
    strumenti = strumenti_di_base()
    emetti = await esegui(lm, strumenti)

    assert strumenti.chiamate == []
    fine = emetti.di_tipo("tool_end")[0]
    assert fine["esito"] == "errore"
    assert fine["errore"] == "codice a barre non ottenuto da cerca_prodotto né dall'utente"
    assert lm.chiamate[1]["messaggi"][-1]["content"].startswith("Errore codice_non_ottenuto: ")
    assert lm.chiamate[1]["messaggi"][-1]["content"].endswith("\n" + PROMEMORIA_LINGUA)
    assert emetti.tipi()[-1] == "done"
    righe = [r.getMessage() for r in caplog.records if "non ottenuto" in r.getMessage()]
    assert righe == ["verifica_allergeni: codice a barre non ottenuto da cerca_prodotto né dall'utente, "
                     "chiamata non eseguita"]


async def test_codice_dal_risultato_di_cerca_prodotto():
    trovato = EsitoStrumento("ok", '{"esito":"ok","prodotti":[{"codice_a_barre":"8001234567890"}]}',
                             "1 prodotti: Oro Saiwa · Saiwa · 8001234567890", None, [])
    lm = LMStudioFinto([
        chiamata_prodotto(),
        pezzi_chiamate([("verifica_allergeni", {"codice_a_barre": "8001234567890", "allergeni": ["latte"]})]),
        pezzi_testo(FINALE),
    ])
    strumenti = strumenti_di_base(cerca_prodotto=trovato)
    await esegui(lm, strumenti)
    assert [n for n, _ in strumenti.chiamate] == ["cerca_prodotto", "verifica_allergeni"]


async def test_codice_scritto_dall_utente():
    lm = LMStudioFinto([
        pezzi_chiamate([("verifica_allergeni", {"codice_a_barre": "8001234567890", "allergeni": ["latte"]})]),
        pezzi_testo(FINALE),
    ])
    strumenti = strumenti_di_base()
    req = richiesta(messaggi=[{"ruolo": "utente", "contenuto": "Il prodotto 8001234567890 contiene latte?"}])
    await esegui(lm, strumenti, req=req)
    assert [n for n, _ in strumenti.chiamate] == ["verifica_allergeni"]


async def test_avviso_in_coda(caplog):
    caplog.set_level(logging.INFO, logger="agente.grafo")
    lm = LMStudioFinto([pezzi_testo("Servono 10.000 passi.")])
    emetti = await esegui(lm)

    testi = emetti.di_tipo("text_delta")
    assert testi[-1] == {"testo": AVVISO_NUMERI}
    tipi = emetti.tipi()
    assert tipi[-3:] == ["text_delta", "metrics", "done"]
    righe = [r.getMessage() for r in caplog.records if "Numeri senza fonte" in r.getMessage()]
    assert righe == ["Numeri senza fonte nella risposta: 1"]
    assert "10.000" not in caplog.text  # nei log solo il conteggio


async def test_blocco_json_fuori_dal_testo_finale():
    # I numeri del blocco tolto non arrivano all'utente: non fanno scattare l'avviso (§ 5.15).
    lm = LMStudioFinto([pezzi_testo(FINALE + '\n```json\n{"sale_g": 0.37}\n```')])
    emetti = await esegui(lm)
    assert "".join(d["testo"] for d in emetti.di_tipo("text_delta")) == FINALE + "\n"
    assert emetti.tipi()[-1] == "done"


async def test_nessun_avviso_se_il_numero_e_nel_messaggio_dell_utente():
    lm = LMStudioFinto([pezzi_testo("Il prodotto 8001234567890 non contiene latte.")])
    emetti = await esegui(lm, req=richiesta(messaggi=RICHIESTA_CON_CODICE))
    assert {"testo": AVVISO_NUMERI} not in emetti.di_tipo("text_delta")


async def test_nessun_avviso_senza_numeri(caplog):
    caplog.set_level(logging.INFO, logger="agente.grafo")
    emetti = await esegui(LMStudioFinto([pezzi_testo(FINALE)]))
    assert emetti.di_tipo("text_delta") == [{"testo": FINALE}]
    assert "Numeri senza fonte" not in caplog.text


async def test_nessun_avviso_senza_testo():
    lm = LMStudioFinto([], errore_stato=ErroreAgente("lm_studio_non_raggiungibile"))
    emetti = await esegui(lm)
    assert emetti.tipi() == ["error"]


async def test_avviso_anche_dopo_correzione_testuale():
    # Il messaggio user della correzione resta nello stato: non deve rendere fonte la risposta (§ 5.13).
    lm = LMStudioFinto([pezzi_testo(TESTUALE), pezzi_testo("Servono 10.000 passi.")])
    emetti = await esegui(lm)
    assert lm.chiamate[1]["messaggi"][-1] == {"role": "user", "content": CORREZIONE_TESTUALE}
    assert emetti.di_tipo("text_delta")[-1] == {"testo": AVVISO_NUMERI}
