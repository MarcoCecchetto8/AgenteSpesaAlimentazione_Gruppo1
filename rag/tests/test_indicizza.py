"""Test della sostituzione dell'indice in ingestion (Chroma in memoria, embedding finti)."""

import uuid

import chromadb
import pytest

from rag import config, ingest, vettori
from rag.ingest import Chunk


def _chunk(n: int) -> list[Chunk]:
    risultato = []
    for i in range(n):
        c = Chunk(f"testo {i}", 6, "Sezione", 92, indice=i)
        c.metadati = {"direttiva": 6, "titolo_direttiva": "Z", "sezione": "Sezione",
                      "pagina": 91, "pagina_pdf": 92, "fonte": "CREA 2018"}
        risultato.append(c)
    return risultato


@pytest.fixture
def client(monkeypatch):
    client = chromadb.EphemeralClient()
    monkeypatch.setattr(vettori, "client_chroma", lambda: client)
    monkeypatch.setattr(config, "CHROMA_COLLECTION", f"test_{uuid.uuid4().hex}")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "modello-test")
    monkeypatch.setattr(ingest.time, "sleep", lambda s: None)
    monkeypatch.setattr(vettori, "embedding_documenti", lambda testi: [[1.0, 0.0] for _ in testi])
    return client


def test_reset_sostituisce_indice(client):
    vecchio = client.create_collection(config.CHROMA_COLLECTION, metadata={"modello": "vecchio"})
    vecchio.add(ids=["x"], embeddings=[[0.0, 1.0]])
    ingest.indicizza(_chunk(40), reset=True)
    coll = client.get_collection(config.CHROMA_COLLECTION)
    assert coll.count() == 40 and coll.metadata["modello"] == "modello-test"
    assert [c.name for c in client.list_collections()].count(f"{config.CHROMA_COLLECTION}_in_costruzione") == 0


def test_reset_fallito_lascia_indice_intatto(client, monkeypatch):
    vecchio = client.create_collection(config.CHROMA_COLLECTION, metadata={"modello": "vecchio"})
    vecchio.add(ids=["x"], embeddings=[[0.0, 1.0]])
    chiamate = {"n": 0}

    def guasto_al_secondo_lotto(testi):
        chiamate["n"] += 1
        if chiamate["n"] > 1:
            raise vettori.ErroreEmbedding("timeout")
        return [[1.0, 0.0] for _ in testi]
    monkeypatch.setattr(vettori, "embedding_documenti", guasto_al_secondo_lotto)

    with pytest.raises(vettori.ErroreEmbedding):
        ingest.indicizza(_chunk(40), reset=True)
    coll = client.get_collection(config.CHROMA_COLLECTION)
    assert coll.count() == 1 and coll.metadata["modello"] == "vecchio"
    assert f"{config.CHROMA_COLLECTION}_in_costruzione" not in [c.name for c in client.list_collections()]


def test_lotto_riprovato_dopo_errore_temporaneo(client, monkeypatch):
    chiamate = {"n": 0}

    def guasto_una_volta(testi):
        chiamate["n"] += 1
        if chiamate["n"] == 1:
            raise vettori.ErroreEmbedding("timeout")
        return [[1.0, 0.0] for _ in testi]
    monkeypatch.setattr(vettori, "embedding_documenti", guasto_una_volta)
    ingest.indicizza(_chunk(5), reset=True)
    assert client.get_collection(config.CHROMA_COLLECTION).count() == 5


def test_aggiornamento_rifiutato_se_modello_diverso(client):
    client.create_collection(config.CHROMA_COLLECTION, metadata={"modello": "altro"}).add(
        ids=["x"], embeddings=[[0.0, 1.0]])
    with pytest.raises(SystemExit):
        ingest.indicizza(_chunk(3), reset=False)


# ---------------------------------------------------------------- ingestion idempotente

@pytest.fixture
def chiamate(monkeypatch):
    """Conta i lotti inviati a LM Studio (embedding finti)."""
    contatore = {"lotti": 0}

    def finto(testi):
        contatore["lotti"] += 1
        return [[1.0, 0.0] for _ in testi]
    monkeypatch.setattr(vettori, "embedding_documenti", finto)
    return contatore


def test_indice_assente_viene_costruito(client, chiamate):
    assert ingest.indicizza(_chunk(5), reset=False) == "assente"
    coll = client.get_collection(config.CHROMA_COLLECTION)
    assert coll.count() == 5 and coll.metadata["modello"] == "modello-test"


def test_indice_aggiornato_viene_saltato(client, chiamate):
    ingest.indicizza(_chunk(40), reset=False)
    lotti_prima = chiamate["lotti"]
    assert ingest.indicizza(_chunk(40), reset=False) == "aggiornato"
    assert chiamate["lotti"] == lotti_prima  # nessuna chiamata a LM Studio
    assert client.get_collection(config.CHROMA_COLLECTION).count() == 40


def test_indice_incompleto_viene_ricostruito(client, chiamate):
    ingest.indicizza(_chunk(5), reset=False)
    assert ingest.indicizza(_chunk(8), reset=False) == "incompleto"
    assert client.get_collection(config.CHROMA_COLLECTION).count() == 8


def test_chunk_obsoleti_rimossi(client, chiamate):
    # stesso numero di chunk ma id diversi (es. chunking cambiato): non e' "aggiornato"
    ingest.indicizza(_chunk(8), reset=False)
    nuovi = _chunk(8)
    for c in nuovi:
        c.indice += 50
    assert ingest.indicizza(nuovi, reset=False) == "incompleto"
    ids = set(client.get_collection(config.CHROMA_COLLECTION).get(include=[])["ids"])
    assert ids == {c.id for c in nuovi}


def test_reset_ricostruisce_anche_se_aggiornato(client, chiamate):
    ingest.indicizza(_chunk(5), reset=False)
    lotti_prima = chiamate["lotti"]
    assert ingest.indicizza(_chunk(5), reset=True) == "aggiornato"
    assert chiamate["lotti"] > lotti_prima


def test_modello_sconosciuto_rifiutato_senza_reset(client, chiamate):
    client.create_collection(config.CHROMA_COLLECTION).add(ids=["x"], embeddings=[[0.0, 1.0]])
    with pytest.raises(SystemExit):
        ingest.indicizza(_chunk(3), reset=False)
    assert chiamate["lotti"] == 0
    assert ingest.indicizza(_chunk(3), reset=True) == "modello_sconosciuto"
    assert client.get_collection(config.CHROMA_COLLECTION).metadata["modello"] == "modello-test"
