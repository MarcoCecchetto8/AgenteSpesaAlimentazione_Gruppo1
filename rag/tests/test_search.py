"""Test di cerca_linee_guida con embedding finti e Chroma in memoria (non serve LM Studio)."""

import uuid

import chromadb
import pytest

from rag import search, vettori
from rag.search import ErroreRicerca

# vettori 3D scelti a mano: la query "dolci" e' vicina al chunk sui dolci
VETTORI_QUERY = {"dolci": [1.0, 0.0, 0.0], "sale": [0.0, 1.0, 0.0], "astronomia": [0.0, 0.0, 1.0]}
CAMPI = {"testo", "documento", "direttiva", "direttiva_titolo", "sezione", "pagina", "punteggio", "chunk_id", "url"}


def _meta(d, titolo, sez, pag):
    return {"direttiva": d, "titolo_direttiva": titolo, "sezione": sez,
            "pagina": pag, "pagina_stampata": pag - 1, "documento": "Linee guida per una sana alimentazione (CREA 2018)"}


def _nuova_collezione(metadata=None):
    return chromadb.EphemeralClient().create_collection(
        f"test_{uuid.uuid4().hex}", metadata={"hnsw:space": "cosine", **(metadata or {})})


@pytest.fixture
def collezione(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda testo: VETTORI_QUERY[testo])
    coll = _nuova_collezione()
    coll.add(
        ids=["crea2018-d06-p092-00", "crea2018-d07-p102-00"],
        documents=["Modera il consumo di alimenti e bevande dolci.", "Riduci il sale."],
        embeddings=[[0.95, 0.3, 0.0], [0.1, 0.95, 0.0]],
        metadatas=[_meta(6, "Zuccheri...", "Come comportarsi", 92), _meta(7, "Il sale?", "Come comportarsi", 102)],
    )
    return coll


def _codice(**argomenti) -> str:
    with pytest.raises(ErroreRicerca) as info:
        search.cerca_linee_guida(**argomenti)
    return info.value.codice


def test_risposta_e_campi_del_contratto(collezione):
    esito = search.cerca_linee_guida("dolci", k=2, collezione=collezione)
    assert set(esito) == {"esito", "query", "direttiva", "risultati"}
    assert esito["esito"] == "ok" and esito["query"] == "dolci" and esito["direttiva"] is None
    primo = esito["risultati"][0]
    assert set(primo) == CAMPI
    assert primo["chunk_id"] == "crea2018-d06-p092-00"
    assert primo["documento"] == "Linee guida per una sana alimentazione (CREA 2018)"
    assert primo["direttiva"] == "6" and primo["direttiva_titolo"] == "Zuccheri..."
    assert primo["pagina"] == 92 and primo["sezione"] == "Come comportarsi"  # pagina del file PDF
    assert primo["url"] == "https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf#page=92"
    assert 0 < primo["punteggio"] <= 1


def test_punteggio_non_arrotondato(collezione):
    punteggio = search.cerca_linee_guida("dolci", collezione=collezione)["risultati"][0]["punteggio"]
    assert punteggio != round(punteggio, 4)  # 0.95 / norma(0.95, 0.3) = 0.9535...


def test_risultati_poco_pertinenti_scartati(collezione):
    esito = search.cerca_linee_guida("dolci", k=2, collezione=collezione)
    assert [r["chunk_id"] for r in esito["risultati"]] == ["crea2018-d06-p092-00"]


@pytest.mark.parametrize("direttiva", ["7", 7, " 7 "])
def test_filtro_direttiva_stringa_o_intero(collezione, direttiva):
    esito = search.cerca_linee_guida("sale", direttiva=direttiva, collezione=collezione)
    assert esito["direttiva"] == "7"
    assert {r["direttiva"] for r in esito["risultati"]} == {"7"}


def test_vuoto(collezione):
    esito = search.cerca_linee_guida("astronomia", collezione=collezione)
    assert esito == {"esito": "vuoto", "query": "astronomia", "direttiva": None, "risultati": [],
                     "motivo": search.MOTIVO_VUOTO}


def test_filtro_valido_senza_risultati_e_vuoto(collezione):
    esito = search.cerca_linee_guida("dolci", direttiva="7", collezione=collezione)
    assert esito["esito"] == "vuoto" and esito["direttiva"] == "7"


@pytest.mark.parametrize("direttiva", [14, -1, "abc", "Direttiva 6", "06", True, 6.0])
def test_direttiva_inesistente(collezione, direttiva):
    with pytest.raises(ErroreRicerca) as info:
        search.cerca_linee_guida("dolci", direttiva=direttiva, collezione=collezione)
    assert info.value.codice == "direttiva_inesistente"
    assert '"13" = ' in info.value.messaggio  # elenca i valori ammessi


@pytest.mark.parametrize("query", ["", "   ", None])
def test_query_vuota(query):
    assert _codice(query=query) == "parametri_non_validi"


@pytest.mark.parametrize("k", [0, 11, -1, "3", 2.5, True])
def test_k_fuori_intervallo(collezione, k):
    assert _codice(query="dolci", k=k, collezione=collezione) == "parametri_non_validi"


def test_k_predefinito_e_massimo(collezione):
    assert search.K_PREDEFINITO == 4
    assert search.cerca_linee_guida("dolci", k=10, collezione=collezione)["esito"] == "ok"


def test_lm_studio_non_raggiungibile(collezione, monkeypatch):
    def guasto(testo):
        raise vettori.ErroreEmbedding("Servizio di embedding non disponibile")
    monkeypatch.setattr(vettori, "embedding_query", guasto)
    assert _codice(query="dolci", collezione=collezione) == "embedding_non_disponibile"


def test_ordinati_per_punteggio(collezione):
    collezione.add(ids=["crea2018-d06-p093-00"], documents=["Altri dolci."], embeddings=[[0.9, 0.2, 0.0]],
                   metadatas=[_meta(6, "Z", "S", 93)])
    punteggi = [r["punteggio"] for r in search.cerca_linee_guida("dolci", collezione=collezione)["risultati"]]
    assert len(punteggi) == 2 and punteggi == sorted(punteggi, reverse=True)


def test_soglia_confrontata_sul_valore_esatto(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])
    monkeypatch.setattr(search.config, "SOGLIA_PERTINENZA", 0.607)
    coll = _nuova_collezione()
    coll.add(ids=["crea2018-d06-p092-00"], documents=["Testo al limite."],
             embeddings=[[0.6066, (1 - 0.6066 ** 2) ** 0.5, 0.0]], metadatas=[_meta(6, "Z", "S", 92)])
    assert search.cerca_linee_guida("dolci", collezione=coll)["esito"] == "vuoto"  # 0.6066 < 0.607
    monkeypatch.setattr(search.config, "SOGLIA_PERTINENZA", 0.606)
    esito = search.cerca_linee_guida("dolci", collezione=coll)
    assert esito["esito"] == "ok" and esito["risultati"][0]["punteggio"] == pytest.approx(0.6066, abs=1e-6)


def test_indice_creato_con_altro_modello(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])
    coll = _nuova_collezione({"modello": "un-altro-modello"})
    coll.add(ids=["x"], documents=["t"], embeddings=[[1.0, 0.0, 0.0]], metadatas=[_meta(6, "Z", "S", 92)])
    with pytest.raises(ErroreRicerca) as info:
        search.cerca_linee_guida("dolci", collezione=coll)
    assert info.value.codice == "indice_non_pronto" and "rifare l'ingestion" in info.value.messaggio


def test_indice_vuoto(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])
    assert _codice(query="dolci", collezione=_nuova_collezione()) == "indice_non_pronto"


def test_indice_inesistente(monkeypatch):
    monkeypatch.setattr(search.config, "CHROMA_COLLECTION", f"inesistente_{uuid.uuid4().hex}")
    monkeypatch.setattr(vettori, "client_chroma", chromadb.EphemeralClient)
    assert _codice(query="dolci") == "indice_non_pronto"


def test_database_non_raggiungibile(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])

    class CollezioneRotta:
        metadata = None

        def count(self):
            return 1

        def query(self, **kwargs):
            raise ConnectionError("chroma spento")
    assert _codice(query="dolci", collezione=CollezioneRotta()) == "database_non_raggiungibile"


def test_chroma_spento_alla_connessione(monkeypatch):
    def guasto():
        raise ConnectionError("Could not connect to a Chroma server")
    monkeypatch.setattr(vettori, "client_chroma", guasto)
    assert _codice(query="dolci") == "database_non_raggiungibile"


def test_env_example_coerente_con_config(monkeypatch):
    """I valori di rag/.env.example coincidono con i predefiniti di config.py (es. SOGLIA_PERTINENZA 0.607)."""
    import importlib

    from dotenv import dotenv_values

    from rag import config
    esempio = dotenv_values(config.CARTELLA_RAG / ".env.example")
    for nome in ("EMBEDDING_MODEL", "EMBEDDING_PREFISSO_DOC", "EMBEDDING_PREFISSO_QUERY", "SOGLIA_PERTINENZA",
                 "EMBEDDING_TIMEOUT", "EMBEDDING_TIMEOUT_INGESTION", "CHROMA_COLLECTION"):
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)  # niente .env locale: solo i predefiniti
    predefiniti = importlib.reload(config)
    try:
        assert predefiniti.SOGLIA_PERTINENZA == float(esempio["SOGLIA_PERTINENZA"]) == 0.607
        assert predefiniti.EMBEDDING_MODEL == esempio["EMBEDDING_MODEL"]
        assert predefiniti.EMBEDDING_PREFISSO_DOC == (esempio["EMBEDDING_PREFISSO_DOC"] or "")
        assert predefiniti.EMBEDDING_PREFISSO_QUERY == (esempio["EMBEDDING_PREFISSO_QUERY"] or "")
        assert predefiniti.EMBEDDING_TIMEOUT == float(esempio["EMBEDDING_TIMEOUT"])
        assert predefiniti.EMBEDDING_TIMEOUT_INGESTION == float(esempio["EMBEDDING_TIMEOUT_INGESTION"])
        assert predefiniti.CHROMA_COLLECTION == esempio["CHROMA_COLLECTION"]
    finally:
        monkeypatch.undo()
        importlib.reload(config)
