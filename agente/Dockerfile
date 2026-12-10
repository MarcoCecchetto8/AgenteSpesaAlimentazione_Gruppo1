# Immagine del componente Agente e strumenti (ADR-011): UNA sola immagine per due servizi.
#   - agente        -> uvicorn agente.server:app (porta 8000), il CMD qui sotto
#   - mcp-prodotti  -> python -m mcp_prodotti.server (porta 8001), `command` nel compose
# I due servizi condividono dipendenze e codice: una build sola, nessuna deriva di versioni.
# Build dalla cartella agente/:  docker build -t assistente-agente:locale agente
FROM python:3.12-slim

WORKDIR /app
# output non bufferizzato: i log escono subito, nell'ordine in cui sono scritti
ENV PYTHONUNBUFFERED=1
# prima solo requirements.txt: finché non cambia, Docker riusa il livello con le librerie
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# solo i due pacchetti: niente test, script, ambiente virtuale (vedi .dockerignore).
# Il catalogo NON è nell'immagine: arriva dal volume ./data/off montato dal compose.
COPY agente/ agente/
COPY mcp_prodotti/ mcp_prodotti/

EXPOSE 8000
CMD ["uvicorn", "agente.server:app", "--host", "0.0.0.0", "--port", "8000"]
