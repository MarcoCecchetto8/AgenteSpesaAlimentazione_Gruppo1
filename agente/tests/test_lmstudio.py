"""Test del client LM Studio e della lettura dello stream (COM-01, ADR-004, ADR-010).

Nessuna rete: i pezzi dello stream sono costruiti con
`ChatCompletionChunk.model_validate` (così hanno anche i campi non standard),
le chiamate HTTP passano da `httpx.MockTransport` e il client openai è finto.
"""
import asyncio
import json
from types import SimpleNamespace

import httpx
import httpx2  # dipendenza del pacchetto openai: serve solo per costruirne le eccezioni
import openai
import pytest
from openai.types.chat import ChatCompletionChunk

from agente.errori import ErroreAgente
from agente.lmstudio import (
    ChiamataStrumento,
    CorreggiInizio,
    FiltroJson,
    LMStudio,
    SeparatoreThink,
    StatoModello,
    converti_modelli,
    formato_chiamata_testuale,
    leggi_stream,
    sembra_chiamata_testuale,
    traduci_livello,
)

# ---------------------------------------------------------------------------
# Aiuti
# ---------------------------------------------------------------------------


def pezzo(delta=None, usage=None):
    """Un pezzo dello stream; senza delta ha `choices` vuoto (come l'ultimo con usage)."""
    dati = {"id": "c1", "object": "chat.completion.chunk", "created": 0, "model": "m", "choices": []}
    if delta is not None:
        dati["choices"] = [{"index": 0, "delta": delta, "finish_reason": None}]
    if usage is not None:
        dati["usage"] = usage
    return ChatCompletionChunk.model_validate(dati)


def chiamata(indice, argomenti, id=None, nome=None):
    funzione = {"arguments": argomenti}
    if nome is not None:
        funzione["name"] = nome
    voce = {"index": indice, "function": funzione}
    if id is not None:
        voce["id"] = id
        voce["type"] = "function"
    return pezzo({"tool_calls": [voce]})


async def flusso(pezzi):
    for p in pezzi:
        yield p


class Raccoglitore:
    """Fa da `emetti`: tiene gli eventi in ordine."""

    def __init__(self):
        self.eventi = []

    async def __call__(self, tipo, dati):
        self.eventi.append((tipo, dati))

    def tipi(self):
        return [t for t, _ in self.eventi]


async def leggi(pezzi, ragionamento_aperto=False, orologio=None):
    emetti = Raccoglitore()
    if orologio is None:
        risposta = await leggi_stream(flusso(pezzi), emetti, ragionamento_aperto)
    else:
        risposta = await leggi_stream(flusso(pezzi), emetti, ragionamento_aperto, orologio)
    return risposta, emetti


# ---------------------------------------------------------------------------
# /models e livello di ragionamento
# ---------------------------------------------------------------------------

ELENCO = {"models": [
    {"type": "llm", "key": "a", "display_name": "A", "loaded_instances": [{"id": "x"}],
     "capabilities": {"trained_for_tool_use": True,
                      "reasoning": {"allowed_options": ["off", "on"], "default": "on"}}},
    {"type": "llm", "key": "b", "loaded_instances": [],
     "capabilities": {"trained_for_tool_use": False}},
    {"type": "llm", "key": "c", "display_name": "C", "loaded_instances": []},
    {"type": "embedding", "key": "e", "display_name": "E", "loaded_instances": []},
]}


def test_converti_modelli():
    modelli = converti_modelli(ELENCO)
    assert [m["id"] for m in modelli] == ["a", "b", "c"]
    assert modelli[0] == {
        "id": "a", "nome": "A", "caricato": True, "supporta_strumenti": True,
        "ragionamento": {"livelli": ["off", "on"], "predefinito": "on"},
    }
    assert modelli[1]["nome"] == "b"  # senza display_name si usa la chiave
    assert modelli[1]["caricato"] is False
    assert modelli[1]["supporta_strumenti"] is False
    assert modelli[1]["ragionamento"] is None
    assert modelli[2]["supporta_strumenti"] is False  # niente capabilities → falso


def test_converti_modelli_ragionamento_incompleto():
    risposta = {"models": [{"type": "llm", "key": "a", "loaded_instances": [],
                            "capabilities": {"reasoning": {"allowed_options": "off"}}}]}
    assert converti_modelli(risposta)[0]["ragionamento"] is None


def test_modello_malformato_scartato():
    risposta = {"models": [
        {"type": "llm", "key": "buono", "display_name": "Buono", "loaded_instances": []},
        {"type": "llm", "key": "rotto", "display_name": 42, "loaded_instances": []},
        {"type": "llm", "display_name": "Senza chiave", "loaded_instances": []},
        "non un oggetto",
        {"type": "llm", "key": "altro", "display_name": "Altro", "loaded_instances": []},
    ]}
    assert [m["id"] for m in converti_modelli(risposta)] == ["buono", "altro"]


def test_converti_modelli_risposta_senza_elenco():
    assert converti_modelli({}) == []


def test_traduci_livello():
    assert traduci_livello("off") == "none"
    assert traduci_livello("low") == "low"
    assert traduci_livello("medium") == "medium"
    assert traduci_livello("high") == "high"
    assert traduci_livello("on") is None
    assert traduci_livello(None) is None


# ---------------------------------------------------------------------------
# Separatore dei tag <think> (porting di ponte.rs)
# ---------------------------------------------------------------------------


def test_think_spezzato_tra_pezzi():
    s = SeparatoreThink()
    tutti = []
    for p in ["<thi", "nk>penso", " ancora</th", "ink>Ciao", " <", "b"]:
        tutti.extend(s.aggiungi(p))
    tutti.extend(s.fine())
    assert tutti == [
        ("pensiero", "penso"),
        ("pensiero", " ancora"),
        ("testo", "Ciao"),
        ("testo", " "),
        ("testo", "<b"),
    ]


def test_testo_senza_tag_passa_intatto():
    assert SeparatoreThink().aggiungi("2 < 3, ok") == [("testo", "2 < 3, ok")]


# ---------------------------------------------------------------------------
# Filtro dei blocchi ```json nella risposta (spec rifiniture § 5.15)
# ---------------------------------------------------------------------------


def filtra(pezzi: list[str]) -> str:
    f = FiltroJson()
    return "".join(f.aggiungi(p) for p in pezzi) + f.fine()


def test_filtro_json_toglie_il_blocco():
    testo = 'Ecco lo Skyr:\n```json\n{"esito": "ok", "nome": "Skyr"}\n```\nContiene latte.'
    assert filtra([testo]) == "Ecco lo Skyr:\n\nContiene latte."


def test_filtro_json_recinti_spezzati_tra_pezzi():
    pezzi = ["Ecco:\n``", "`json\n{\"a\":", " 1}\n``", "`\nFine."]
    assert filtra(pezzi) == "Ecco:\n\nFine."
    assert filtra(["Ecco:\n```", " JS", "ON\n[1, 2]\n```", " fine"]) == "Ecco:\n fine"


def test_filtro_json_blocco_mai_chiuso_tolto_fino_alla_fine():
    assert filtra(["Ecco:\n```json\n{\"a\": 1", "}\n"]) == "Ecco:\n"


def test_filtro_json_lascia_passare_il_resto():
    altri = ["```python\nprint(1)\n```", "| Prodotto | Sale |\n|---|---|\n| Skyr | 0,09 g |",
             "Usa `cerca_prodotto` e ``codice``.", "```\nnessun linguaggio\n```", "Fine con ``"]
    for testo in altri:
        assert filtra([testo]) == testo
        assert filtra(list(testo)) == testo   # anche un carattere per pezzo


def test_filtro_json_trattiene_solo_la_coda_ambigua():
    f = FiltroJson()
    assert f.aggiungi("Ciao ``") == "Ciao "
    assert f.aggiungi("`py") == "```py"
    assert f.aggiungi("thon\n") == "thon\n"
    f = FiltroJson()
    assert f.aggiungi("Testo ```js") == "Testo "
    assert f.fine() == "```js"


# ---------------------------------------------------------------------------
# Correzione della prima parola inglese (spec rifiniture § 5.16)
# ---------------------------------------------------------------------------


def correggi(pezzi: list[str]) -> str:
    c = CorreggiInizio()
    return "".join(c.aggiungi(p) for p in pezzi) + c.fine()


@pytest.mark.parametrize("prima, dopo", [
    ("I ho cercato tutti i prodotti", "Ho cercato tutti i prodotti"),
    ("I trovato due prodotti", "Ho trovato due prodotti"),
    ("I\u2019m intollerante al lattosio:", "Intollerante al lattosio:"),
    ("I'm intollerante", "Intollerante"),
    ("I have cercato", "Ho cercato"),
    ("I've trovato", "Ho trovato"),
    ("I\u2019ve trovato", "Ho trovato"),
    ("> I ho cercato", "> Ho cercato"),
    ("**I ho cercato**", "**Ho cercato**"),
    ("  I ho cercato", "  Ho cercato"),
    ("I ho", "Ho"),
    ("I have", "Ho"),
    ("I non ho trovato alcuna informazione", "Non ho trovato alcuna informazione"),
])
def test_correggi_inizio_corregge(prima, dopo):
    assert correggi([prima]) == dopo
    assert correggi(list(prima)) == dopo   # anche un carattere per pezzo


@pytest.mark.parametrize("testo", [
    "**Corn Flakes** hanno poco sale", "Il prodotto è senza lattosio", "In base ai dati", "Io cerco",
    "Ieri ho cercato", "I. Introduzione", "I prodotti sono due", "I **verifica** l\u2019informazione",
    "I", "I'mx", "Ciao, I ho", "", "   ", "Ho cercato",
])
def test_correggi_inizio_lascia_passare(testo):
    assert correggi([testo]) == testo
    assert correggi(list(testo)) == testo


def test_correggi_inizio_solo_all_inizio():
    testo = "I ho cercato.\n\nI ho trovato due prodotti. I'm sicuro."
    assert correggi([testo]) == "Ho cercato.\n\nI ho trovato due prodotti. I'm sicuro."


def test_correggi_inizio_dopo_la_decisione_nessun_ritardo():
    c = CorreggiInizio()
    assert c.aggiungi("I ") == ""
    assert c.aggiungi("ho ") == "Ho "
    assert c.aggiungi("cer") == "cer"
    assert c.aggiungi("cato") == "cato"
    assert c.fine() == ""
    c = CorreggiInizio()
    assert c.aggiungi("Ciao") == "Ciao"   # non comincia con «I»: nessuna attesa


def test_correggi_inizio_insieme_al_filtro_json():
    f, c = FiltroJson(), CorreggiInizio()
    pezzi = ["```json\n{\"a\": 1}\n```\nI ", "ho cercato", " tutto."]
    uscita = "".join(c.aggiungi(f.aggiungi(p)) for p in pezzi) + c.aggiungi(f.fine()) + c.fine()
    assert uscita == "\nHo cercato tutto."


# ---------------------------------------------------------------------------
# Lettura dello stream
# ---------------------------------------------------------------------------


async def test_pensiero_da_reasoning_content():
    risposta, emetti = await leggi([pezzo({"reasoning_content": "penso"}), pezzo({"content": "Ciao"})])
    assert emetti.eventi[0] == ("fase", {"fase": "ragionamento"})
    assert emetti.eventi[1] == ("thinking_delta", {"testo": "penso"})
    assert risposta.testo == "Ciao"


async def test_pensiero_da_reasoning():
    _, emetti = await leggi([pezzo({"reasoning": "pen"}), pezzo({"reasoning": "so"})])
    assert emetti.eventi[:3] == [
        ("fase", {"fase": "ragionamento"}),
        ("thinking_delta", {"testo": "pen"}),
        ("thinking_delta", {"testo": "so"}),
    ]


async def test_pensiero_con_ragionamento_gia_aperto():
    _, emetti = await leggi([pezzo({"reasoning_content": "penso"})], ragionamento_aperto=True)
    assert emetti.eventi == [("thinking_delta", {"testo": "penso"})]


async def test_pensiero_da_tag_think_nel_contenuto():
    risposta, emetti = await leggi([pezzo({"content": "<think>penso</think>"}), pezzo({"content": "Ciao"})])
    assert emetti.eventi == [
        ("fase", {"fase": "ragionamento"}),
        ("thinking_delta", {"testo": "penso"}),
        ("fase", {"fase": "scrittura"}),
        ("text_delta", {"testo": "Ciao"}),
    ]
    assert risposta.testo == "Ciao"
    assert risposta.testo_inviato is True


async def test_tool_calls_a_pezzi():
    risposta, emetti = await leggi([
        chiamata(0, "", id="call_1", nome="cerca_prodotto"),
        chiamata(0, '{"testo": '),
        chiamata(0, '"bisc'),
        chiamata(0, 'otti"}'),
    ])
    assert risposta.chiamate == [
        ChiamataStrumento(id="call_1", nome="cerca_prodotto", argomenti_json='{"testo": "biscotti"}')
    ]
    assert json.loads(risposta.chiamate[0].argomenti_json) == {"testo": "biscotti"}
    assert emetti.eventi == []
    assert risposta.testo_inviato is False


async def test_due_chiamate_e_id_mancante():
    risposta, _ = await leggi([
        chiamata(0, '{"a": 1}', nome="primo"),
        chiamata(1, '{"b": 2}', id="x", nome="secondo"),
    ])
    assert [(c.id, c.nome) for c in risposta.chiamate] == [("chiamata-0", "primo"), ("x", "secondo")]


async def test_testo_prima_di_chiamata_e_pensiero():
    risposta, emetti = await leggi([
        pezzo({"content": "Cerco il prodotto."}),
        chiamata(0, '{"testo": "latte"}', id="c", nome="cerca_prodotto"),
    ])
    assert "text_delta" not in emetti.tipi()
    assert ("fase", {"fase": "scrittura"}) not in emetti.eventi
    assert emetti.eventi == [
        ("fase", {"fase": "ragionamento"}),
        ("thinking_delta", {"testo": "Cerco il prodotto."}),
    ]
    assert len(risposta.chiamate) == 1
    assert risposta.testo == "Cerco il prodotto."
    assert risposta.testo_inviato is False


async def test_testo_breve_finale_a_fine_stream():
    risposta, emetti = await leggi([pezzo({"content": "Ciao"}), pezzo({"content": "!"})])
    assert emetti.eventi == [
        ("fase", {"fase": "scrittura"}),
        ("text_delta", {"testo": "Ciao!"}),
    ]
    assert risposta.testo == "Ciao!"
    assert risposta.testo_inviato is True


async def test_testo_finale_dopo_buffer():
    lungo = "x" * 150
    risposta, emetti = await leggi([
        pezzo({"content": lungo}),
        pezzo({"content": lungo}),   # qui il buffer supera 200 caratteri
        pezzo({"content": "fine"}),  # poi i pezzi passano direttamente
    ])
    tipi = emetti.tipi()
    assert tipi == ["fase", "text_delta", "text_delta"]
    assert emetti.eventi[0] == ("fase", {"fase": "scrittura"})
    assert emetti.eventi[1] == ("text_delta", {"testo": lungo + lungo})
    assert emetti.eventi[2] == ("text_delta", {"testo": "fine"})
    assert risposta.testo == lungo + lungo + "fine"
    assert risposta.testo_inviato is True


async def test_blocco_json_non_inviato_ne_nel_testo():
    inizio = "Ecco i risultati per lo Skyr. " * 8   # oltre il buffer: si invia subito
    pezzi = [inizio, "Dettagli:\n``", "`json\n{\"esito\": \"ok\", \"sale_g\": 0.09}", "\n```\n", "Contiene latte."]
    risposta, emetti = await leggi([pezzo({"content": p}) for p in pezzi])
    inviato = "".join(d["testo"] for t, d in emetti.eventi if t == "text_delta")
    assert inviato == inizio + "Dettagli:\n\nContiene latte."
    assert risposta.testo == inviato
    assert risposta.testo_inviato is True
    assert emetti.tipi()[0] == "fase" and "" not in [d["testo"] for t, d in emetti.eventi if t == "text_delta"]


async def test_blocco_json_nel_buffer_breve_non_inviato():
    testo = 'Lo Skyr contiene latte.\n```json\n{"esito": "ok"}\n```'
    risposta, emetti = await leggi([pezzo({"content": testo})])
    assert emetti.eventi == [("fase", {"fase": "scrittura"}), ("text_delta", {"testo": "Lo Skyr contiene latte.\n"})]
    assert risposta.testo == "Lo Skyr contiene latte.\n"


async def test_nessuna_fase_ragionamento_dopo_scrittura():
    _, emetti = await leggi([
        pezzo({"content": "y" * 250}),
        pezzo({"reasoning_content": "ripenso"}),
    ])
    assert emetti.eventi[0] == ("fase", {"fase": "scrittura"})
    assert ("fase", {"fase": "ragionamento"}) not in emetti.eventi
    assert emetti.eventi[-1] == ("thinking_delta", {"testo": "ripenso"})


async def test_chiamata_dopo_testo_gia_inviato():
    risposta, _ = await leggi([
        pezzo({"content": "z" * 250}),
        chiamata(0, "{}", id="c", nome="cerca_prodotto"),
    ])
    assert risposta.testo_inviato is True
    assert [c.nome for c in risposta.chiamate] == ["cerca_prodotto"]


async def test_chiamata_testuale_non_inviata():
    testo = '<tool_call>{"name": "cerca_prodotto", "arguments": {"testo": "latte"}}</tool_call>'
    risposta, emetti = await leggi([pezzo({"content": testo})])
    assert emetti.eventi == []
    assert risposta.testo == testo
    assert risposta.testo_inviato is False


async def test_chiamata_testuale_lunga_non_inviata():
    testo = '{"name": "cerca_prodotto", "arguments": {"testo": "' + "a" * 300 + '"}}'
    risposta, emetti = await leggi([pezzo({"content": testo[:150]}), pezzo({"content": testo[150:]})])
    assert emetti.eventi == []
    assert risposta.testo == testo
    assert risposta.testo_inviato is False


def test_formato_chiamata_testuale():
    assert formato_chiamata_testuale('<tool_call>{"name": "x"}') == "<tool_call>"
    assert formato_chiamata_testuale('{"name": "x"}') == '{"name"'
    assert formato_chiamata_testuale("<|python_tag|>x") == "token speciale <|"
    assert formato_chiamata_testuale("[TOOL_CALLS][{}]") == "[TOOL_CALLS]"
    assert formato_chiamata_testuale('```json\n{"name": "x"}\n```') == "blocco di codice JSON"
    assert formato_chiamata_testuale("Ecco i prodotti.") is None


def test_sembra_chiamata_testuale_blocco_di_codice():
    assert sembra_chiamata_testuale('```json\n{"name": "cerca_prodotto", "arguments": {}}\n```')
    assert sembra_chiamata_testuale('```\n[{"name": "x"}]\n```')
    assert sembra_chiamata_testuale('  ```JSON\n {"a": 1}')
    assert not sembra_chiamata_testuale("```python\nprint(1)\n```")
    assert not sembra_chiamata_testuale('Ecco i dati:\n```json\n{"a": 1}\n```')
    assert not sembra_chiamata_testuale("```\nnessun json\n```")


async def test_chiamata_in_blocco_di_codice_non_inviata():
    testo = '```json\n{"name": "cerca_prodotto", "arguments": {"testo": "' + "a" * 300 + '"}}\n```'
    risposta, emetti = await leggi([pezzo({"content": testo[:150]}), pezzo({"content": testo[150:]})])
    assert emetti.eventi == []
    assert risposta.testo == testo
    assert risposta.testo_inviato is False


async def test_pezzo_usage_con_choices_vuoto():
    risposta, _ = await leggi([
        pezzo({"content": "Ciao"}),
        pezzo(usage={"completion_tokens": 7, "prompt_tokens": 3, "total_tokens": 10}),
    ])
    assert risposta.token_generati == 7
    assert risposta.testo == "Ciao"


async def test_token_assenti():
    risposta, _ = await leggi([pezzo({"content": "Ciao"})])
    assert risposta.token_generati is None


async def test_tempi_e_conteggio_pezzi():
    tempi = iter([10.0, 11.0, 12.0])
    risposta, _ = await leggi(
        [
            pezzo({"role": "assistant"}),            # niente contenuto: non conta
            pezzo({"reasoning_content": "penso"}),
            pezzo({"content": "Ciao"}),
            chiamata(0, "{}", id="c", nome="n"),
            pezzo(usage={"completion_tokens": 3, "prompt_tokens": 1, "total_tokens": 4}),
        ],
        orologio=lambda: next(tempi),
    )
    assert risposta.pezzi == 3
    assert risposta.t_primo == 10.0
    assert risposta.t_ultimo == 12.0


async def test_stream_vuoto():
    risposta, emetti = await leggi([])
    assert emetti.eventi == []
    assert risposta.testo == ""
    assert risposta.chiamate == []
    assert risposta.pezzi == 0
    assert risposta.t_primo is None and risposta.t_ultimo is None
    assert risposta.testo_inviato is False


async def test_errore_a_meta_stream():
    async def flusso_rotto():
        yield pezzo({"content": "Ci"})
        raise httpx2.ReadError("connessione chiusa")

    with pytest.raises(ErroreAgente) as info:
        await leggi_stream(flusso_rotto(), Raccoglitore(), False)
    assert info.value.codice == "lm_studio_interrotto"


def test_sembra_chiamata_testuale():
    assert sembra_chiamata_testuale('<tool_call>{"name": "x"}</tool_call>')
    assert sembra_chiamata_testuale('  \n{"name": "cerca_prodotto", "arguments": {}}')
    assert sembra_chiamata_testuale('{ "name": "x"}')
    assert not sembra_chiamata_testuale("Ecco i prodotti trovati.")
    assert not sembra_chiamata_testuale('Il campo {"name"} è a metà')
    assert not sembra_chiamata_testuale("")


# Testo esatto scritto da liquid/lfm2-24b-a2b nella prova del Task 13 (catalogo spento, nessuno strumento offerto)
LFM2 = '<|tool_call_start|>[verifica_allergeni(allergene="latte")]<|tool_call_end|>'


def test_sembra_chiamata_testuale_token_speciali():
    assert sembra_chiamata_testuale(LFM2)                                     # LFM2
    assert sembra_chiamata_testuale('<|python_tag|>{"name": "x"}')            # Llama
    assert sembra_chiamata_testuale('\n<|tool_call>call:x{}<tool_call|>')     # token speciale generico
    assert sembra_chiamata_testuale('[TOOL_CALLS][{"name": "x", "arguments": {}}]')  # Mistral
    # una risposta normale non inizia mai così; «<» o «[» da soli non bastano
    assert not sembra_chiamata_testuale("<b>Nota</b>: i Baiocchi contengono latte.")
    assert not sembra_chiamata_testuale("[1] Secondo le linee guida…")
    assert not sembra_chiamata_testuale("La risposta è <|tool_call_start|> a metà")


async def test_chiamata_testuale_lfm2_non_inviata():
    risposta, emetti = await leggi([pezzo({"content": LFM2})])
    assert emetti.eventi == []
    assert risposta.testo_inviato is False


# ---------------------------------------------------------------------------
# Chiamate HTTP a LM Studio (API nativa)
# ---------------------------------------------------------------------------

URL = "http://lmstudio:1234"

ELENCO_STATO = {"models": [
    {"type": "llm", "key": "caricato", "loaded_instances": [{"id": "i", "config": {"context_length": 8192}}]},
    {"type": "llm", "key": "spento", "loaded_instances": []},
]}


def con_trasporto(gestore):
    return LMStudio(URL, trasporto=httpx.MockTransport(gestore))


def irraggiungibile(request):
    raise httpx.ConnectError("rifiutata", request=request)


async def test_elenco_grezzo():
    richieste = []

    def gestore(request):
        richieste.append(request)
        return httpx.Response(200, json=ELENCO_STATO)

    assert await con_trasporto(gestore).elenco_grezzo() == ELENCO_STATO
    assert richieste[0].method == "GET"
    assert str(richieste[0].url) == f"{URL}/api/v1/models"


async def test_elenco_non_raggiungibile():
    with pytest.raises(ErroreAgente) as info:
        await con_trasporto(irraggiungibile).elenco_grezzo()
    assert info.value.codice == "lm_studio_non_raggiungibile"


async def test_elenco_non_leggibile():
    lm = con_trasporto(lambda request: httpx.Response(200, text="non json"))
    with pytest.raises(ErroreAgente) as info:
        await lm.elenco_grezzo()
    assert info.value.codice == "lm_studio_errore"


async def test_stato_modello():
    lm = con_trasporto(lambda request: httpx.Response(200, json=ELENCO_STATO))
    assert await lm.stato("caricato") == StatoModello(esiste=True, caricato=True, contesto=8192)
    assert await lm.stato("spento") == StatoModello(esiste=True, caricato=False, contesto=None)
    assert await lm.stato("assente") == StatoModello(esiste=False, caricato=False, contesto=None)


async def test_stato_non_raggiungibile():
    with pytest.raises(ErroreAgente) as info:
        await con_trasporto(irraggiungibile).stato("caricato")
    assert info.value.codice == "lm_studio_non_raggiungibile"


async def test_carica_invia_contesto():
    richieste = []

    def gestore(request):
        richieste.append(request)
        return httpx.Response(200, json={"type": "llm", "instance_id": "a", "status": "loaded"})

    await con_trasporto(gestore).carica("spento", 16384)
    assert richieste[0].method == "POST"
    assert str(richieste[0].url) == f"{URL}/api/v1/models/load"
    assert json.loads(richieste[0].content) == {"model": "spento", "context_length": 16384}


async def test_carica_fallita():
    lm = con_trasporto(lambda request: httpx.Response(500, json={"error": "memoria insufficiente"}))
    with pytest.raises(ErroreAgente) as info:
        await lm.carica("grande", 16384)
    assert info.value.codice == "caricamento_modello_fallito"


async def test_carica_non_raggiungibile():
    with pytest.raises(ErroreAgente) as info:
        await con_trasporto(irraggiungibile).carica("x", 16384)
    assert info.value.codice == "lm_studio_non_raggiungibile"


# ---------------------------------------------------------------------------
# Avvio della chat (client openai finto)
# ---------------------------------------------------------------------------


class FintoCompletions:
    def __init__(self, esito):
        self.esito = esito
        self.argomenti = None

    async def create(self, **argomenti):
        self.argomenti = argomenti
        if isinstance(self.esito, Exception):
            raise self.esito
        return self.esito


def lm_con_openai(esito):
    finto = FintoCompletions(esito)
    lm = LMStudio(URL, client_openai=SimpleNamespace(chat=SimpleNamespace(completions=finto)))
    return lm, finto


def errore_http(stato, messaggio):
    richiesta = httpx2.Request("POST", f"{URL}/v1/chat/completions")
    corpo = {"error": {"message": messaggio}}
    risposta = httpx2.Response(stato, json=corpo, request=richiesta)
    return openai.APIStatusError(messaggio, response=risposta, body=corpo)


async def test_avvia_chat_parametri():
    lm, finto = lm_con_openai("STREAM")
    messaggi = [{"role": "user", "content": "ciao"}]
    strumenti = [{"type": "function", "function": {"name": "x", "parameters": {}}}]
    assert await lm.avvia_chat("m", messaggi, strumenti, "low", "none") == "STREAM"
    assert finto.argomenti == {
        "model": "m", "messages": messaggi, "tools": strumenti, "stream": True,
        "stream_options": {"include_usage": True}, "reasoning_effort": "low", "tool_choice": "none",
    }


async def test_avvia_chat_omette_campi_vuoti():
    lm, finto = lm_con_openai("STREAM")
    await lm.avvia_chat("m", [], [], None, None)
    assert finto.argomenti == {
        "model": "m", "messages": [], "stream": True, "stream_options": {"include_usage": True},
    }


async def test_avvia_chat_non_raggiungibile():
    richiesta = httpx2.Request("POST", f"{URL}/v1/chat/completions")
    lm, _ = lm_con_openai(openai.APIConnectionError(request=richiesta))
    with pytest.raises(ErroreAgente) as info:
        await lm.avvia_chat("m", [], [], None, None)
    assert info.value.codice == "lm_studio_non_raggiungibile"


async def test_avvia_chat_contesto_superato():
    messaggio = "The number of tokens to keep from the initial prompt is greater than the context length"
    lm, _ = lm_con_openai(errore_http(400, messaggio))
    with pytest.raises(ErroreAgente) as info:
        await lm.avvia_chat("m", [], [], None, None)
    assert info.value.codice == "contesto_superato"


async def test_avvia_chat_altro_errore():
    lm, _ = lm_con_openai(errore_http(400, "Invalid reasoning_effort"))
    with pytest.raises(ErroreAgente) as info:
        await lm.avvia_chat("m", [], [], None, None)
    assert info.value.codice == "lm_studio_errore"
    assert info.value.messaggio == "LM Studio ha restituito un errore: Invalid reasoning_effort"


# ---------------------------------------------------------------------------
# Correzioni del round 1: client senza nuovi tentativi, chiusura, campi nulli
# ---------------------------------------------------------------------------


def test_client_openai_senza_nuovi_tentativi():
    # Costruzione vera del client (nessuna rete): con LM Studio spento l'errore
    # deve arrivare in pochi secondi (CONS-06c).
    lm = LMStudio(URL)
    assert lm.openai.max_retries == 0
    assert lm.openai.timeout.connect == 5.0
    assert lm.openai.timeout.read is None
    assert str(lm.openai.base_url).rstrip("/") == f"{URL}/v1"


async def test_aclose_chiude_il_client_openai():
    lm = LMStudio(URL)
    await lm.aclose()
    assert lm.openai.is_closed()


class FlussoFinto:
    """Stream finto con `aclose()`, come `AsyncStream` di openai."""

    def __init__(self, pezzi, attesa_s=0.0):
        self.pezzi = list(pezzi)
        self.attesa_s = attesa_s
        self.chiuso = False

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.attesa_s:
            await asyncio.sleep(self.attesa_s)
        if not self.pezzi:
            raise StopAsyncIteration
        return self.pezzi.pop(0)

    async def aclose(self):
        self.chiuso = True


async def test_stream_chiuso_a_fine_lettura():
    finto = FlussoFinto([pezzo({"content": "Ciao"})])
    await leggi_stream(finto, Raccoglitore(), False)
    assert finto.chiuso


async def test_stream_chiuso_se_emetti_fallisce():
    async def emetti_rotto(tipo, dati):
        raise RuntimeError("l'app ha chiuso")

    finto = FlussoFinto([pezzo({"reasoning_content": "penso"})])
    with pytest.raises(RuntimeError):
        await leggi_stream(finto, emetti_rotto, False)
    assert finto.chiuso


async def test_stream_chiuso_se_il_turno_viene_cancellato():
    finto = FlussoFinto([pezzo({"content": "Ciao"})], attesa_s=10)
    compito = asyncio.create_task(leggi_stream(finto, Raccoglitore(), False))
    await asyncio.sleep(0.05)
    compito.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(compito, 2)  # guardia: il test non resta mai appeso
    assert finto.chiuso


def test_modello_con_campi_nulli():
    risposta = {"models": [{"type": "llm", "key": "a", "display_name": None, "loaded_instances": None,
                            "capabilities": {"trained_for_tool_use": None}}]}
    assert converti_modelli(risposta) == [{
        "id": "a", "nome": "a", "caricato": False, "supporta_strumenti": False, "ragionamento": None,
    }]


def test_modello_con_strumenti_non_booleano_scartato():
    risposta = {"models": [{"type": "llm", "key": "a", "capabilities": {"trained_for_tool_use": "si"}}]}
    assert converti_modelli(risposta) == []


async def test_avvia_chat_passa_la_temperatura():
    finto = FintoCompletions("STREAM")
    lm = LMStudio(URL, temperatura=0.2,
                  client_openai=SimpleNamespace(chat=SimpleNamespace(completions=finto)))
    await lm.avvia_chat("m", [], [], None, None)
    assert finto.argomenti["temperature"] == 0.2


async def test_risposta_inglese_corretta_nello_stream():
    pezzi = ["I ", "ho cercato ", "tutti i prodotti. ", "x" * 250]
    risposta, emetti = await leggi([pezzo({"content": p}) for p in pezzi])
    inviato = "".join(d["testo"] for t, d in emetti.eventi if t == "text_delta")
    assert inviato.startswith("Ho cercato tutti i prodotti. ")
    assert risposta.testo == inviato


async def test_risposta_inglese_corta_corretta_a_fine_stream():
    risposta, emetti = await leggi([pezzo({"content": "I trovato"})])
    assert emetti.eventi == [("fase", {"fase": "scrittura"}), ("text_delta", {"testo": "Ho trovato"})]
    assert risposta.testo == "Ho trovato"
