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
                      "pagina": 92, "pagina_stampata": 91, "documento": "CREA 2018"}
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


# ---------------------------------------------------------------- controllo rapido con impronta

def test_controllo_rapido_dopo_costruzione(client, chiamate):
    ingest.indicizza(_chunk(5), reset=True, impronta="abc")
    assert ingest.indice_aggiornato_rapido(client, "abc")
    assert not ingest.indice_aggiornato_rapido(client, "sorgenti-cambiate")


def test_controllo_rapido_falso_se_modello_cambiato(client, chiamate, monkeypatch):
    ingest.indicizza(_chunk(5), reset=True, impronta="abc")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "altro-modello")
    assert not ingest.indice_aggiornato_rapido(client, "abc")


def test_impronta_registrata_su_indice_gia_aggiornato(client, chiamate):
    ingest.indicizza(_chunk(5), reset=True)  # indice senza impronta (versioni precedenti)
    assert not ingest.indice_aggiornato_rapido(client, "abc")
    lotti = chiamate["lotti"]
    assert ingest.indicizza(_chunk(5), reset=False, impronta="abc") == "aggiornato"
    assert chiamate["lotti"] == lotti  # nessun ricalcolo degli embedding
    assert ingest.indice_aggiornato_rapido(client, "abc")
    # la metrica coseno resta quella fissata alla creazione
    coll = client.get_collection(config.CHROMA_COLLECTION)
    assert coll.query(query_embeddings=[[0.0, 1.0]], n_results=1)["distances"][0][0] == pytest.approx(1.0)


def test_impronta_dipende_dal_pdf(tmp_path):
    a, b = tmp_path / "a.pdf", tmp_path / "b.pdf"
    a.write_bytes(b"uno")
    b.write_bytes(b"due")
    assert ingest.impronta_sorgenti(a) != ingest.impronta_sorgenti(b)
    assert ingest.impronta_sorgenti(a) == ingest.impronta_sorgenti(a)


def test_impronta_indipendente_dai_fine_riga(tmp_path, monkeypatch):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"pdf")
    prima = ingest.impronta_sorgenti(pdf)
    letture_originali = ingest.Path.read_bytes
    monkeypatch.setattr(ingest.Path, "read_bytes",
                        lambda self: letture_originali(self).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                        if self.suffix == ".py"
                        else letture_originali(self))
    assert ingest.impronta_sorgenti(pdf) == prima


def test_sorgenti_cambiate_con_stessi_id_ricostruisce(client, chiamate):
    # stessi id ma impronta diversa (es. cambiano solo i metadati di sezione): va ricostruito
    ingest.indicizza(_chunk(5), reset=True, impronta="vecchia")
    lotti = chiamate["lotti"]
    nuovi = _chunk(5)
    for c in nuovi:
        c.metadati["sezione"] = "Sezione corretta"
    assert ingest.indicizza(nuovi, reset=False, impronta="nuova") == "sorgenti_cambiate"
    assert chiamate["lotti"] > lotti
    coll = client.get_collection(config.CHROMA_COLLECTION)
    assert coll.metadata["impronta"] == "nuova"
    assert {m["sezione"] for m in coll.get(include=["metadatas"])["metadatas"]} == {"Sezione corretta"}
