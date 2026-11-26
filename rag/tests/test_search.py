"""Test di cerca_linee_guida con embedding finti e Chroma in memoria (non serve LM Studio)."""

import uuid

import chromadb
import pytest

from rag import search, vettori

# vettori 3D scelti a mano: la query "dolci" e' vicina al chunk sui dolci
VETTORI_QUERY = {"dolci": [1.0, 0.0, 0.0], "sale": [0.0, 1.0, 0.0], "astronomia": [0.0, 0.0, 1.0]}


@pytest.fixture
def collezione(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda testo: VETTORI_QUERY[testo])
    client = chromadb.EphemeralClient()
    coll = client.create_collection(f"test_{uuid.uuid4().hex}", metadata={"hnsw:space": "cosine"})
    meta = lambda d, titolo, sez, pag: {"direttiva": d, "titolo_direttiva": titolo, "sezione": sez,
                                       "pagina": pag, "pagina_pdf": pag + 1, "fonte": "CREA 2018"}
    coll.add(
        ids=["d06_p092_c00", "d07_p101_c00"],
        documents=["Modera il consumo di alimenti e bevande dolci.", "Riduci il sale."],
        embeddings=[[0.95, 0.3, 0.0], [0.1, 0.95, 0.0]],
        metadatas=[meta(6, "Zuccheri...", "Come comportarsi", 91), meta(7, "Il sale?", "Come comportarsi", 101)],
    )
    return coll


def test_risultato_pertinente_con_metadati(collezione):
    esito = search.cerca_linee_guida("dolci", k=2, collezione=collezione)
    assert esito["status"] == "ok"
    primo = esito["risultati"][0]
    assert primo["id"] == "d06_p092_c00"
    assert primo["direttiva"] == 6 and primo["pagina"] == 91 and primo["sezione"] == "Come comportarsi"
    assert 0 < primo["punteggio"] <= 1
    assert primo["url"].endswith("#page=92")


def test_risultati_poco_pertinenti_scartati(collezione):
    esito = search.cerca_linee_guida("dolci", k=2, collezione=collezione)
    assert [r["id"] for r in esito["risultati"]] == ["d06_p092_c00"]  # il chunk sul sale e' sotto soglia


def test_filtro_direttiva(collezione):
    esito = search.cerca_linee_guida("sale", direttiva=7, collezione=collezione)
    assert {r["direttiva"] for r in esito["risultati"]} == {7}


def test_nessun_risultato_pertinente(collezione):
    esito = search.cerca_linee_guida("astronomia", collezione=collezione)
    assert esito["status"] == "nessun_risultato"
    assert esito["risultati"] == []


def test_filtro_che_esclude_tutto(collezione):
    esito = search.cerca_linee_guida("dolci", direttiva=7, collezione=collezione)
    assert esito["status"] == "nessun_risultato"
    assert "direttiva 7" in esito["messaggio"]


@pytest.mark.parametrize("direttiva", [14, -1, "abc"])
def test_direttiva_inesistente(collezione, direttiva):
    esito = search.cerca_linee_guida("dolci", direttiva=direttiva, collezione=collezione)
    assert esito["status"] == "errore"


@pytest.mark.parametrize("query", ["", "   ", None])
def test_query_vuota(query):
    assert search.cerca_linee_guida(query)["status"] == "errore"


def test_k_limitato(collezione):
    esito = search.cerca_linee_guida("dolci", k=500, collezione=collezione)
    assert esito["status"] == "ok" and len(esito["risultati"]) <= 10


def test_lm_studio_non_raggiungibile(collezione, monkeypatch):
    def guasto(testo):
        raise vettori.ErroreEmbedding("Servizio di embedding non disponibile")
    monkeypatch.setattr(vettori, "embedding_query", guasto)
    esito = search.cerca_linee_guida("dolci", collezione=collezione)
    assert esito["status"] == "errore" and "embedding" in esito["messaggio"]


def test_messaggio_singolare_e_plurale(collezione):
    assert search.cerca_linee_guida("dolci", collezione=collezione)["messaggio"] == "1 passaggio trovato."
    collezione.add(ids=["d06_p093_c00"], documents=["Altri dolci."], embeddings=[[0.9, 0.2, 0.0]],
                   metadatas=[{"direttiva": 6, "titolo_direttiva": "Z", "sezione": "S",
                               "pagina": 92, "pagina_pdf": 93, "fonte": "CREA 2018"}])
    assert search.cerca_linee_guida("dolci", collezione=collezione)["messaggio"] == "2 passaggi trovati."


def test_soglia_confrontata_sul_valore_esatto(monkeypatch):
    # similarita' esatta 0.586: arrotondata sarebbe 0.59 e passerebbe la soglia 0.59, ma va scartata
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])
    monkeypatch.setattr(search.config, "SOGLIA_PERTINENZA", 0.59)
    coll = chromadb.EphemeralClient().create_collection(
        f"test_{uuid.uuid4().hex}", metadata={"hnsw:space": "cosine"})
    coll.add(ids=["d06_p092_c00"], documents=["Testo al limite."], embeddings=[[0.586, (1 - 0.586 ** 2) ** 0.5, 0.0]],
             metadatas=[{"direttiva": 6, "titolo_direttiva": "Z", "sezione": "S",
                         "pagina": 91, "pagina_pdf": 92, "fonte": "CREA 2018"}])
    assert search.cerca_linee_guida("dolci", collezione=coll)["status"] == "nessun_risultato"
    monkeypatch.setattr(search.config, "SOGLIA_PERTINENZA", 0.585)
    esito = search.cerca_linee_guida("dolci", collezione=coll)
    assert esito["status"] == "ok" and esito["risultati"][0]["punteggio"] == 0.59


def test_indice_creato_con_altro_modello(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])
    coll = chromadb.EphemeralClient().create_collection(
        f"test_{uuid.uuid4().hex}", metadata={"hnsw:space": "cosine", "modello": "un-altro-modello"})
    esito = search.cerca_linee_guida("dolci", collezione=coll)
    assert esito["status"] == "errore" and "rifare l'ingestion" in esito["messaggio"]


def test_database_non_disponibile(monkeypatch):
    monkeypatch.setattr(vettori, "embedding_query", lambda t: [1.0, 0.0, 0.0])

    class CollezioneRotta:
        def query(self, **kwargs):
            raise ConnectionError("chroma spento")
    esito = search.cerca_linee_guida("dolci", collezione=CollezioneRotta())
    assert esito["status"] == "errore" and "Database vettoriale" in esito["messaggio"]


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
