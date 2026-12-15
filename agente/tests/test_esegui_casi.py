"""Test dello script dei casi di prova: nessuna rete, il servizio agente e' simulato."""

import json
from datetime import datetime

import httpx
import pytest

from script import esegui_casi as ec

FLUSSO = (
    ": commento\r\n"
    "event: fase\r\ndata: {\"fase\": \"lettura_prompt\", \"ts_ms\": 1}\r\n\r\n"
    "event: ping\r\ndata: {\"ts_ms\": 2}\r\n\r\n"
    "event: fase\r\ndata: {\"fase\": \"ragionamento\"}\r\n\r\n"
    "event: thinking_delta\r\ndata: {\"testo\": \"mmm\"}\r\n\r\n"
    "event: tool_start\r\ndata: {\"invocazione_id\": \"a\", \"nome\": \"cerca_prodotto\", \"argomenti\": {\"nome\": \"corn\"}}\r\n\r\n"
    "event: tool_end\r\ndata: {\"invocazione_id\": \"a\", \"nome\": \"cerca_prodotto\", \"esito\": \"ok\", \"risultato_sintesi\": \"2 prodotti\"}\r\n\r\n"
    "event: fase\r\ndata: {\"fase\": \"scrittura\"}\r\n\r\n"
    "event: text_delta\r\ndata: {\"testo\": \"Hanno \"}\r\n\r\n"
    "event: text_delta\r\ndata: {\"testo\": \"1,1 g.\"}\r\n\r\n"
    "event: metrics\r\ndata: {\"ttft_ms\": 100, \"token_al_secondo\": 20.5, \"token_generati\": 9, \"durata_ms\": 900}\r\n\r\n"
    "event: done\r\ndata: {}\r\n\r\n"
)

CASO = {"id": "tc-99", "tc": "TC-99", "titolo": "Prova", "messaggi": ["Domanda?"],
        "strumenti_attesi": ["cerca_prodotto", "verifica_allergeni"], "criterio": "Deve fare X."}


def test_slug():
    assert ec.slug("liquid/lfm2-24b-a2b") == "liquid-lfm2-24b-a2b"
    assert ec.slug("qwen/qwen3-4b-2507") == "qwen-qwen3-4b-2507"
    assert ec.slug("Org//Model_X  v1.5") == "org-model-x-v1.5"


def test_leggi_eventi_flusso_realistico():
    eventi = list(ec.leggi_eventi(FLUSSO.splitlines(keepends=True)))
    tipi = [t for t, _ in eventi]
    assert "ping" not in tipi
    assert tipi == ["fase", "fase", "thinking_delta", "tool_start", "tool_end", "fase",
                    "text_delta", "text_delta", "metrics", "done"]
    assert eventi[1][1] == {"fase": "ragionamento"}


def test_leggi_eventi_json_malformato():
    eventi = list(ec.leggi_eventi(["event: text_delta", "data: {rotto", ""]))
    assert eventi == [("malformato", {"riga": "{rotto"})]


def test_riassumi_testo_e_pensiero():
    turno = ec.riassumi_turno(ec.leggi_eventi(FLUSSO.splitlines()))
    assert turno["testo"] == "Hanno 1,1 g."
    assert turno["pensiero_caratteri"] == 3
    assert turno["fasi"] == ["lettura_prompt", "ragionamento", "scrittura"]
    assert turno["metriche"]["ttft_ms"] == 100
    assert turno["errore"] is None


def test_strumenti_accoppiati_per_id_con_due_aperti():
    eventi = [
        ("tool_start", {"invocazione_id": "1", "nome": "A", "argomenti": {"x": 1}}),
        ("tool_start", {"invocazione_id": "2", "nome": "B", "argomenti": {}}),
        ("tool_end", {"invocazione_id": "2", "nome": "B", "esito": "errore", "errore": "boom"}),
        ("tool_end", {"invocazione_id": "1", "nome": "A", "esito": "ok", "risultato_sintesi": "fatto"}),
        ("done", {}),
    ]
    a, b = ec.riassumi_turno(eventi)["strumenti"]
    assert (a["nome"], a["esito"], a["sintesi"], a["argomenti"]) == ("A", "ok", "fatto", {"x": 1})
    assert (b["nome"], b["esito"], b["errore"]) == ("B", "errore", "boom")


def test_errore_senza_done():
    turno = ec.riassumi_turno([("text_delta", {"testo": "ab"}),
                               ("error", {"codice": "lm_studio_non_raggiungibile", "messaggio": "spento"})])
    assert turno["errore"] == {"codice": "lm_studio_non_raggiungibile", "messaggio": "spento"}
    assert turno["testo"] == "ab"


def _turno(**extra):
    t = {"richiesta": "Domanda?", "fasi": ["scrittura"], "strumenti": [], "testo": "riga1\nriga2",
         "pensiero_caratteri": 7, "fonti": [], "metriche": None, "errore": None, "durata_s": 2.5}
    t.update(extra)
    return t


def test_markdown_contenuto():
    strumento = {"nome": "cerca_prodotto", "argomenti": {"nome": "a|b"}, "esito": "ok",
                 "sintesi": "x | y", "errore": None}
    testo = ec.scrivi_markdown(CASO, "liquid/lfm2-24b-a2b", None, "8192",
                               [_turno(strumenti=[strumento])], datetime(2026, 12, 1, 10, 30))
    assert testo.startswith("---\ntags: [valutazione, agente, tc-99]\nstato: bozza\naggiornato: 2026-12-01\n---")
    assert "# TC-99 — Prova — liquid/lfm2-24b-a2b" in testo
    assert "## Criterio di superamento\n\nDeve fare X." in testo
    assert "Strumenti attesi: cerca_prodotto, verifica_allergeni" in testo
    assert "| cerca_prodotto | `{\"nome\":\"a\\|b\"}` | ok | x \\| y |" in testo
    assert "> riga1\n> riga2" in testo
    assert "Attesi ma non invocati: verifica_allergeni" in testo
    assert "**Ragionamento:** 7 caratteri" in testo
    assert "- [ ] superato   - [ ] non superato   (da valutare)" in testo
    assert testo.rstrip().endswith("## Note")


def test_contesto_caricato():
    risposta = {"models": [
        {"key": "a", "loaded_instances": [{"config": {"context_length": 4096}}]},
        {"key": "b", "loaded_instances": []},
    ]}
    assert ec.contesto_caricato(risposta, "a") == "4096"
    assert ec.contesto_caricato(risposta, "b") == ec.SENZA_CONTESTO
    assert ec.contesto_caricato(risposta, "c") == ec.SENZA_CONTESTO


def _client(risposte, richieste):
    """Client con trasporto finto: restituisce in ordine i corpi SSE e registra le richieste."""
    def gestore(richiesta):
        richieste.append(json.loads(richiesta.content))
        return httpx.Response(200, content=risposte.pop(0).encode(),
                              headers={"content-type": "text/event-stream"})
    return httpx.Client(transport=httpx.MockTransport(gestore))


def test_esegui_turno_richiesta_e_risultato():
    richieste = []
    msgs = [{"ruolo": "utente", "contenuto": "Ciao"}]
    with _client([FLUSSO], richieste) as client:
        turno = ec.esegui_turno(client, "http://agente", "m", None, msgs)
    assert richieste == [{"versione": "0.1", "modello": "m", "livello_ragionamento": None, "messaggi": msgs}]
    assert turno["testo"] == "Hanno 1,1 g."
    assert turno["richiesta"] == "Ciao"
    assert turno["durata_s"] >= 0


def test_esegui_caso_multi_turno():
    richieste = []
    caso = dict(CASO, messaggi=["uno", "due"])
    risposte = ["event: text_delta\ndata: {\"testo\": \"R1\"}\n\nevent: done\ndata: {}\n\n",
                "event: text_delta\ndata: {\"testo\": \"R2\"}\n\nevent: done\ndata: {}\n\n"]
    with _client(risposte, richieste) as client:
        turni = ec.esegui_caso(client, "http://agente", "m", "off", caso)
    assert [t["testo"] for t in turni] == ["R1", "R2"]
    assert richieste[1]["livello_ragionamento"] == "off"
    assert richieste[1]["messaggi"] == [
        {"ruolo": "utente", "contenuto": "uno"},
        {"ruolo": "assistente", "contenuto": "R1"},
        {"ruolo": "utente", "contenuto": "due"},
    ]


def test_file_esistente_non_sovrascritto(tmp_path):
    percorso = ec.salva_caso(tmp_path, CASO, "a/b", "primo", sovrascrivi=False)
    assert percorso.name == "tc-99-a-b.md"
    assert ec.salva_caso(tmp_path, CASO, "a/b", "secondo", sovrascrivi=False) is None
    assert percorso.read_text(encoding="utf-8") == "primo"
    ec.salva_caso(tmp_path, CASO, "a/b", "terzo", sovrascrivi=True)
    assert percorso.read_text(encoding="utf-8") == "terzo"


def test_casi_json_ben_formato():
    casi = json.loads(ec.PERCORSO_CASI.read_text(encoding="utf-8"))["casi"]
    assert casi
    for caso in casi:
        assert caso["id"] and caso["tc"] and caso["titolo"] and caso["criterio"]
        assert isinstance(caso["messaggi"], list) and caso["messaggi"]
        assert isinstance(caso["strumenti_attesi"], list)


def test_markdown_con_temperatura():
    turno = _turno()
    con = ec.scrivi_markdown(CASO, "m/x", None, "8192", [turno], datetime(2026, 12, 9, 10, 0),
                             temperatura="0.7")
    senza = ec.scrivi_markdown(CASO, "m/x", None, "8192", [turno], datetime(2026, 12, 9, 10, 0))
    assert "- Temperatura dell'agente: 0.7" in con
    assert "- Temperatura dell'agente: non indicata" in senza


def test_cartella_uscita():
    assert ec.cartella_uscita(None) == ec.CARTELLA_VALUTAZIONE
    assert ec.cartella_uscita("fase2-t0.7") == ec.CARTELLA_VALUTAZIONE / "fase2-t0.7"
    for nome in ("../x", "a/b", ".."):
        with pytest.raises(ValueError):
            ec.cartella_uscita(nome)


def test_casi_della_fase_2():
    casi = json.loads(ec.PERCORSO_CASI.read_text(encoding="utf-8"))["casi"]
    ids = [c["id"] for c in casi]
    assert len(ids) == len(set(ids))
    assert set(ids) == {"tc-02", "tc-03-prodotti", "tc-05a", "tc-05b", "tc-06", "tc-07a",
                        "tc-07b", "tc-07c", "tc-01a", "tc-01b", "tc-04", "tc-07d", "tc-05c",
                        "tc-03", "tc-08", "tc-09"}
    criterio = {c["id"]: c["criterio"] for c in casi}
    assert "nemmeno generico" in criterio["tc-07b"]
    assert "ingredienti" not in criterio["tc-07b"]
    assert "nemmeno come considerazione generale" in criterio["tc-05b"]
    assert "8034066309120" in criterio["tc-05c"]
