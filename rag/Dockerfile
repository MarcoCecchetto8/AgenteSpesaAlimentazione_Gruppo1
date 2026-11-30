# Immagine del componente rag (Documenti e retrieval): esegue l'ingestion delle Linee guida in ChromaDB.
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

# ingestion idempotente: gli id dei chunk sono stabili, upsert non crea duplicati
CMD ["python", "-m", "rag.ingest"]
