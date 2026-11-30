"""Test dei parametri del client LM Studio (timeout e tentativi), senza rete."""

import os

import pytest

from rag import config, vettori


class _ClientFinto:
    """Registra i parametri con cui viene creato e simula un LM Studio che non risponde."""
    creati: list[dict] = []

    def __init__(self, **kwargs):
        _ClientFinto.creati.append(kwargs)
        self.embeddings = self

    def create(self, **kwargs):
        raise TimeoutError("LM Studio non risponde")


@pytest.fixture
def client_finto(monkeypatch):
    _ClientFinto.creati = []
    monkeypatch.setattr(vettori, "OpenAI", _ClientFinto)
    return _ClientFinto.creati


def test_domanda_timeout_breve_senza_tentativi_ripetuti(client_finto, monkeypatch):
    # indipendente dall'ambiente (es. LM_STUDIO_URL del servizio compose): config legge la variabile
    # all'import, quindi oltre a toglierla si riassegna il valore che config avrebbe senza di essa
    monkeypatch.delenv("LM_STUDIO_URL", raising=False)
    monkeypatch.setattr(config, "LM_STUDIO_URL", os.getenv("LM_STUDIO_URL", "http://localhost:1234"))
    with pytest.raises(vettori.ErroreEmbedding):
        vettori.embedding_query("Quanta acqua bisogna bere?")
    assert client_finto == [{"base_url": "http://localhost:1234/v1", "api_key": "lm-studio",
                             "timeout": config.EMBEDDING_TIMEOUT, "max_retries": 0}]
    assert config.EMBEDDING_TIMEOUT == 15  # valore predefinito (nessun .env nei test)


def test_ingestion_timeout_lungo_con_tentativi(client_finto):
    with pytest.raises(vettori.ErroreEmbedding):
        vettori.embedding_documenti(["testo"])
    assert client_finto[0]["timeout"] == config.EMBEDDING_TIMEOUT_INGESTION == 120
    assert client_finto[0]["max_retries"] == 1  # piu' i 3 tentativi per lotto di ingest._carica_lotti


def test_timeout_domanda_configurabile(client_finto, monkeypatch):
    monkeypatch.setattr(config, "EMBEDDING_TIMEOUT", 7.5)
    with pytest.raises(vettori.ErroreEmbedding):
        vettori.embedding_query("prova")
    assert client_finto[0]["timeout"] == 7.5


@pytest.mark.parametrize("url", ["http://host.docker.internal:1234", "http://host.docker.internal:1234/",
                                 "http://host.docker.internal:1234/v1"])
def test_url_lm_studio_senza_v1(url):
    # LM_STUDIO_URL e' senza /v1 come nel resto del repository; il codice lo aggiunge (una sola volta)
    assert config.url_api_openai(url) == "http://host.docker.internal:1234/v1"
