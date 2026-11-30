"""Configurazione letta da variabili d'ambiente (file .env nella radice del repository)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

CARTELLA_RAG = Path(__file__).resolve().parent
load_dotenv(CARTELLA_RAG.parent / ".env")

# URL di LM Studio senza /v1, come nel resto del repository (es. http://host.docker.internal:1234);
# /v1 (API compatibile OpenAI) viene aggiunto da url_api_openai()
LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234")


def url_api_openai(url: str | None = None) -> str:
    """URL dell'API compatibile OpenAI: aggiunge /v1 se manca (tollera un /v1 gia' presente)."""
    base = (url if url is not None else LM_STUDIO_URL).rstrip("/")
    return base if base.endswith("/v1") else base + "/v1"


# Modello adottato: bge-m3 (multilingue), senza prefissi. Scelta motivata dalla valutazione in
# tests/eval_compare.py (ADR del modello di embedding, in bozza).
# Cambiando modello bisogna rifare l'ingestion e ricalibrare SOGLIA_PERTINENZA.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-bge-m3")
# prefissi aggiunti ai testi: vuoti per bge-m3; nomic-embed-text richiede "search_document: " / "search_query: "
EMBEDDING_PREFISSO_DOC = os.getenv("EMBEDDING_PREFISSO_DOC", "")
EMBEDDING_PREFISSO_QUERY = os.getenv("EMBEDDING_PREFISSO_QUERY", "")
# timeout (s) per una domanda (senza tentativi ripetuti: se LM Studio non risponde, errore in ~15 s)
# e per un lotto di chunk in ingestion (bge-m3 su 32 chunk puo' superare 30 s; 3 tentativi per lotto)
EMBEDDING_TIMEOUT = float(os.getenv("EMBEDDING_TIMEOUT", "15"))
EMBEDDING_TIMEOUT_INGESTION = float(os.getenv("EMBEDDING_TIMEOUT_INGESTION", "120"))

# CHROMA_HOST vuoto = database locale su disco (sviluppo senza Docker)
CHROMA_HOST = os.getenv("CHROMA_HOST", "")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
CHROMA_PERCORSO_LOCALE = Path(os.getenv("CHROMA_PERCORSO_LOCALE", CARTELLA_RAG / "data" / "chroma"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "linee_guida_crea_2018")

# similarita' coseno minima del passaggio; 0.607 scelta per bge-m3 sulle tre liste di valutazione
# (nessun pertinente scartato; vedi ADR del modello di embedding). Per nomic sarebbe 0.716.
SOGLIA_PERTINENZA = float(os.getenv("SOGLIA_PERTINENZA", "0.607"))
K_MASSIMO = 10

# PDF nella cartella dati della radice del repository (provenienza in data/linee-guida/FONTE.md)
PERCORSO_PDF = Path(os.getenv("PERCORSO_PDF", CARTELLA_RAG.parent / "data" / "linee-guida" / "linee_guida_2018.pdf"))
