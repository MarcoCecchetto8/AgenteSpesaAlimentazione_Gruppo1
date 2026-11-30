"""Prova del server MCP `mcp-linee-guida` dentro il compose, con un vero client MCP.

Chiama `cerca_linee_guida` con quattro casi e stampa una risposta sintetica per ciascuno,
con l'esito atteso accanto. Esce con codice 1 se almeno un caso non è conforme.

Esecuzione (dalla radice del repository, con i servizi del compose avviati). Lo script non è
nell'immagine: si monta la cartella rag/ del repository.
    docker compose run --rm -v ./rag:/app/rag mcp-linee-guida python -m rag.script.prova_mcp

URL del server: variabile MCP_LINEE_GUIDA_URL (predefinito http://mcp-linee-guida:8002/mcp).
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = os.getenv("MCP_LINEE_GUIDA_URL", "http://mcp-linee-guida:8002/mcp")

# (descrizione, argomenti, esito atteso, direttiva attesa del primo risultato)
CASI = [
    ("domanda pertinente", {"query": "Quanta acqua bisogna bere ogni giorno?"}, "ok", "4"),
    ("stessa domanda, direttiva 4", {"query": "Quanta acqua bisogna bere ogni giorno?", "direttiva": "4"},
     "ok", "4"),
    ("direttiva inesistente", {"query": "Quanta acqua bisogna bere ogni giorno?", "direttiva": "99"},
     "direttiva_inesistente", None),
    ("domanda fuori tema", {"query": "Quante calorie brucia un'ora di yoga?"}, "vuoto", None),
]


def _sintesi(errore: bool, dati: dict) -> tuple[str, str | None, str]:
    """Restituisce (esito o codice d'errore, direttiva del primo risultato, riga da stampare)."""
    if errore:
        return dati.get("codice", "?"), None, f"errore {dati.get('codice')}: {dati.get('messaggio')}"
    risultati = dati.get("risultati", [])
    if not risultati:
        return dati.get("esito", "?"), None, f"{dati.get('esito')} ({dati.get('motivo', '')})"
    primo = risultati[0]
    riga = (f"{dati['esito']}, {len(risultati)} risultati; primo: direttiva {primo['direttiva']}, "
            f"\"{primo['sezione']}\", pag. {primo['pagina']}, punteggio {primo['punteggio']:.3f}")
    return dati["esito"], primo["direttiva"], riga


async def _esegui() -> int:
    non_conformi = 0
    async with streamable_http_client(URL) as (lettura, scrittura, _):
        async with ClientSession(lettura, scrittura) as sessione:
            await sessione.initialize()
            strumenti = [s.name for s in (await sessione.list_tools()).tools]
            print(f"Server {URL}: strumenti {strumenti}")
            for descrizione, argomenti, esito_atteso, direttiva_attesa in CASI:
                risultato = await sessione.call_tool("cerca_linee_guida", argomenti)
                esito, direttiva, riga = _sintesi(bool(risultato.isError), json.loads(risultato.content[0].text))
                conforme = esito == esito_atteso and (direttiva_attesa is None or direttiva == direttiva_attesa)
                non_conformi += not conforme
                atteso = esito_atteso + (f", direttiva {direttiva_attesa}" if direttiva_attesa else "")
                print(f"[{'OK' if conforme else 'NO'}] {descrizione} {argomenti}\n"
                      f"     -> {riga}\n     atteso: {atteso}")
    print(f"\n{len(CASI) - non_conformi}/{len(CASI)} casi conformi")
    return 1 if non_conformi else 0


def main() -> None:
    sys.exit(asyncio.run(_esegui()))


if __name__ == "__main__":
    main()
