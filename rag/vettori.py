"""Accesso a embedding (LM Studio) e database vettoriale (ChromaDB)."""

from __future__ import annotations

import chromadb
from chromadb.errors import NotFoundError
from openai import OpenAI

from . import config


class ErroreEmbedding(RuntimeError):
    """LM Studio non raggiungibile o modello di embedding non caricato."""


class IndiceNonTrovato(RuntimeError):
    """Chroma risponde, ma la collezione non esiste (ingestion non eseguita)."""


def _client_lmstudio(timeout: float, tentativi_ripetuti: int = 1) -> OpenAI:
    # LM Studio non richiede una chiave, ma il client openai ne vuole una qualsiasi
    return OpenAI(base_url=config.LMSTUDIO_BASE_URL, api_key="lm-studio",
                  timeout=timeout, max_retries=tentativi_ripetuti)


def calcola_embedding(testi: list[str], prefisso: str, modello: str | None = None,
                      timeout: float | None = None, tentativi_ripetuti: int = 1) -> list[list[float]]:
    """Calcola gli embedding con LM Studio, aggiungendo il prefisso richiesto dal modello.

    `modello` serve solo alla valutazione (eval_compare.py); di default si usa quello del .env.
    `timeout`: di default quello delle domande (breve); l'ingestion di lotti usa EMBEDDING_TIMEOUT_INGESTION.
    """
    modello = modello or config.EMBEDDING_MODEL
    try:
        risposta = _client_lmstudio(timeout or config.EMBEDDING_TIMEOUT, tentativi_ripetuti).embeddings.create(
            model=modello, input=[prefisso + t for t in testi])
    except Exception as errore:  # rete, timeout, modello non caricato...
        raise ErroreEmbedding(
            f"Servizio di embedding non disponibile ({config.LMSTUDIO_BASE_URL}, "
            f"modello {modello}): {errore}") from errore
    return [d.embedding for d in sorted(risposta.data, key=lambda d: d.index)]


def embedding_documenti(testi: list[str]) -> list[list[float]]:
    return calcola_embedding(testi, config.EMBEDDING_PREFISSO_DOC, timeout=config.EMBEDDING_TIMEOUT_INGESTION)


def embedding_query(testo: str) -> list[float]:
    # domanda dell'agente: risposta rapida anche se LM Studio non risponde (timeout breve, nessun nuovo tentativo)
    return calcola_embedding([testo], config.EMBEDDING_PREFISSO_QUERY,
                             timeout=config.EMBEDDING_TIMEOUT, tentativi_ripetuti=0)[0]


def client_chroma() -> chromadb.ClientAPI:
    if config.CHROMA_HOST:
        return chromadb.HttpClient(host=config.CHROMA_HOST, port=config.CHROMA_PORT)
    return chromadb.PersistentClient(path=str(config.CHROMA_PERCORSO_LOCALE))


def collezione(client: chromadb.ClientAPI | None = None, crea: bool = False):
    """Collezione di produzione. Alla creazione registra il modello di embedding usato."""
    client = client or client_chroma()
    if crea:
        return client.get_or_create_collection(
            config.CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine", "modello": config.EMBEDDING_MODEL})
    try:
        return client.get_collection(config.CHROMA_COLLECTION)
    except NotFoundError as errore:
        raise IndiceNonTrovato(f"L'indice '{config.CHROMA_COLLECTION}' non esiste.") from errore


def modello_incoerente(coll) -> str | None:
    """Messaggio di errore se l'indice e' stato creato con un modello diverso da quello configurato.

    Vettori di modelli diversi non sono confrontabili: in quel caso va rifatta l'ingestion.
    Collezioni senza l'informazione (es. nei test) non vengono bloccate.
    """
    modello_indice = (getattr(coll, "metadata", None) or {}).get("modello")
    if modello_indice and modello_indice != config.EMBEDDING_MODEL:
        return (f"L'indice e' stato creato con il modello '{modello_indice}' ma e' configurato "
                f"'{config.EMBEDDING_MODEL}': rifare l'ingestion (python -m rag.ingest --reset).")
    return None
