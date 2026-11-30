# Immagine del componente rag (Documenti e retrieval): server MCP mcp-linee-guida (porta 8002, /mcp).
# Stessa immagine per l'ingestion (python -m rag.ingest), servizio ingest-linee-guida del compose (ADR-030)
# Build dalla radice del repository:  docker build -f rag/Dockerfile .
FROM python:3.12-slim

WORKDIR /app
# output non bufferizzato: i messaggi del log escono nell'ordine in cui sono scritti (stdout e stderr)
ENV PYTHONUNBUFFERED=1
COPY rag/requirements.txt rag/requirements.txt
RUN pip install --no-cache-dir -r rag/requirements.txt
# solo codice e PDF: gli indici locali (rag/data/chroma*) non entrano nell'immagine
COPY rag/*.py rag/
COPY data/linee-guida/ data/linee-guida/

EXPOSE 8002
# server MCP (Streamable HTTP su 0.0.0.0:8002/mcp); se l'indice manca risponde indice_non_pronto
CMD ["python", "-m", "rag.server_mcp"]
