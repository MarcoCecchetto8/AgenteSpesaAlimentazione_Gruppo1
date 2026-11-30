"""Server MCP `mcp-linee-guida`: espone lo strumento `cerca_linee_guida` (C-T01).

Trasporto Streamable HTTP su http://0.0.0.0:8002/mcp (nel compose: http://mcp-linee-guida:8002/mcp).
Forma dei risultati ed errori: contratto `contratto-risultati-ricerca`.

Avvio (dalla radice del repository, dopo l'ingestion):
    python -m rag.server_mcp
"""

from __future__ import annotations

import json
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
from pydantic import Field

from . import config
from .direttive import DIRETTIVE
from .search import K_PREDEFINITO, ErroreRicerca, cerca_linee_guida

mcp = FastMCP("mcp-linee-guida", host="0.0.0.0", port=8002, streamable_http_path="/mcp")

_TABELLA_DIRETTIVE = "\n".join(f'- "{n}": {titolo}' + (" (introduzione e premesse, non e' una direttiva CREA)"
                                                         if n == 0 else "")
                               for n, (titolo, _, _) in DIRETTIVE.items())

DESCRIZIONE = f"""Cerca passaggi nelle "Linee guida per una sana alimentazione (CREA 2018)".
Restituisce JSON {{"esito": "ok"|"vuoto", "query", "direttiva", "risultati"}}; ogni risultato ha testo,
documento, direttiva, direttiva_titolo, sezione, pagina (pagina del file PDF), punteggio, chunk_id, url.
Con esito "vuoto" le linee guida non contengono passaggi pertinenti: non inventare la risposta.

Parametri:
- query: domanda in italiano, in linguaggio naturale.
- direttiva (facoltativo): filtra su una direttiva. Valori ammessi, come stringa:
{_TABELLA_DIRETTIVE}
- k (facoltativo): numero massimo di risultati, da 1 a {config.K_MASSIMO} (default {K_PREDEFINITO})."""


def _testo_json(dati: dict) -> list[TextContent]:
    return [TextContent(type="text", text=json.dumps(dati, ensure_ascii=False))]


@mcp.tool(name="cerca_linee_guida", description=DESCRIZIONE)
def cerca_linee_guida_mcp(
    query: str,
    direttiva: str | int | None = None,  # un numero inviato dal modello si converte in stringa, non si rifiuta
    k: Annotated[int, Field(strict=True)] = K_PREDEFINITO,
) -> CallToolResult:
    try:
        risultato = cerca_linee_guida(query, direttiva, k)
    except ErroreRicerca as errore:
        # errore esplicito: un'eccezione sollevata arriverebbe all'agente come testo non JSON
        return CallToolResult(isError=True, content=_testo_json(errore.come_dict()))
    return CallToolResult(content=_testo_json(risultato))


def main() -> None:
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
