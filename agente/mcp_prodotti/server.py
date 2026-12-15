"""Server MCP `mcp-prodotti`: cerca_prodotto, verifica_allergeni, confronta_prodotti (COM-03).

Trasporto Streamable HTTP su http://0.0.0.0:8001/mcp (nel compose: http://mcp-prodotti:8001/mcp).
Avvio dalla cartella agente/:  python -m mcp_prodotti.server
"""
import json
import logging
import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from mcp_prodotti.allergeni import verifica_allergeni as verifica_allergeni_catalogo
from mcp_prodotti.catalogo import CATEGORIE_AMMESSE, carica_catalogo, carica_nomi_allergeni
from mcp_prodotti.catalogo import cerca_prodotto as cerca_prodotto_catalogo
from mcp_prodotti.confronto import confronta_prodotti as confronta_prodotti_catalogo
from mcp_prodotti.errori import ErroreStrumento

log = logging.getLogger("mcp-prodotti")

# Porta da MCP_PRODOTTI_PORTA (default 8001): altrove la 8001 può essere occupata.
mcp = FastMCP("mcp-prodotti", host="0.0.0.0", port=int(os.environ.get("MCP_PRODOTTI_PORTA", "8001")),
              streamable_http_path="/mcp")

# Stato del catalogo: la connessione, oppure l'errore di caricamento che ogni strumento restituisce.
_stato: dict = {"conn": None, "errore": None}


def carica(percorso, percorso_allergeni=None) -> None:
    """Carica il catalogo; se fallisce il server resta su e ogni strumento restituisce l'errore.

    Il dizionario degli allergeni di OFF e' facoltativo: se manca o non e' valido, avviso nel log
    e si usano solo i tag standard (il controllo di coerenza resta attivo).
    """
    nomi = carica_nomi_allergeni(None if percorso_allergeni is None else Path(percorso_allergeni))
    if not nomi:
        log.warning("Dizionario degli allergeni non caricato (%s): solo tag standard", percorso_allergeni)
    try:
        _stato["conn"] = carica_catalogo(Path(percorso), nomi)
        _stato["errore"] = None
    except ErroreStrumento as errore:
        _stato["conn"] = None
        _stato["errore"] = errore
        log.error("Catalogo non caricato: %s", errore.messaggio)


def _testo_json(dati: dict) -> list[TextContent]:
    return [TextContent(type="text", text=json.dumps(dati, ensure_ascii=False))]


def _esegui(funzione) -> CallToolResult:
    """Esegue lo strumento: successo -> JSON; errore -> isError=True con codice e messaggio."""
    try:
        if _stato["errore"] is not None:
            raise _stato["errore"]
        return CallToolResult(content=_testo_json(funzione(_stato["conn"])))
    except ErroreStrumento as errore:
        return CallToolResult(isError=True, content=_testo_json(errore.come_dict()))
    except Exception:
        log.exception("Errore inatteso in uno strumento")  # il dettaglio resta nei log
        return CallToolResult(isError=True, content=_testo_json(
            {"codice": "errore_interno_strumento", "messaggio": "Errore interno dello strumento."}))


_CATEGORIE = ", ".join(CATEGORIE_AMMESSE)

DESCRIZIONE_CERCA = f"""Cerca prodotti alimentari confezionati nel catalogo locale.
Parametri: indica uno tra nome (anche parziale, con marca) e codice_a_barre, mai entrambi;
categoria (facoltativa) tra: {_CATEGORIE}. Con la sola categoria ottieni i prodotti di quella categoria;
con nome e categoria, se nella categoria non c'è niente, la ricerca si ripete su tutte le
categorie e il risultato lo dice con categoria_ignorata e nota.
Risultato JSON: esito "ok" con prodotti (codice_a_barre, nome, marca, categoria, nutriscore,
valori_100g), oppure "vuoto", oppure "troppe_corrispondenze" (precisa marca o nome).
Errori: parametri_non_validi, catalogo_non_disponibile."""

DESCRIZIONE_ALLERGENI = """Verifica se un prodotto contiene o può contenere allergeni.
Usalo per ogni domanda su allergeni, intolleranze e tracce: non rispondere a memoria.
Parametri: codice_a_barre del prodotto; allergeni, lista dei nomi in italiano come li ha scritti l'utente
(es. ["nocciole"]; per l'intolleranza al lattosio «lattosio», non «latte»: sono esiti diversi).
Risultato JSON: per ogni allergene esito, motivo (se serve) e spiegazione: riporta la spiegazione
all'utente senza cambiarne il senso. "non verificabile" significa dati mancanti o incoerenti:
non dire mai che l'allergene è presente o assente.
Errori: parametri_non_validi, prodotto_non_trovato, catalogo_non_disponibile."""

DESCRIZIONE_CONFRONTA = """Confronta da 2 a 5 prodotti. Usalo per OGNI confronto tra prodotti:
non confrontare i numeri da solo, riporta i risultati di questo strumento.
Parametri: codici_a_barre, lista di 2-5 codici diversi (ottenuti da cerca_prodotto).
Risultato JSON: prodotti, confronto (per energia_kcal, grassi_g, zuccheri_g, sale_g, proteine_g:
minimo, massimo, differenza, esclusi per dato assente; nutriscore: ordine dal migliore, esclusi),
unita (valori per 100 g, per 100 ml nelle bevande).
Errori: parametri_non_validi, prodotto_non_trovato, catalogo_non_disponibile."""


@mcp.tool(name="cerca_prodotto", description=DESCRIZIONE_CERCA)
def cerca_prodotto(nome: str | None = None, codice_a_barre: str | None = None,
                   categoria: str | None = None) -> CallToolResult:
    return _esegui(lambda conn: cerca_prodotto_catalogo(conn, nome, codice_a_barre, categoria))


@mcp.tool(name="verifica_allergeni", description=DESCRIZIONE_ALLERGENI)
def verifica_allergeni(codice_a_barre: str, allergeni: list[str]) -> CallToolResult:
    return _esegui(lambda conn: verifica_allergeni_catalogo(conn, codice_a_barre, allergeni))


@mcp.tool(name="confronta_prodotti", description=DESCRIZIONE_CONFRONTA)
def confronta_prodotti(codici_a_barre: list[str]) -> CallToolResult:
    return _esegui(lambda conn: confronta_prodotti_catalogo(conn, codici_a_barre))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    carica(os.environ.get("CATALOGO_PATH", "/data/off/catalogo.json"),
           os.environ.get("ALLERGENI_OFF_PATH", "/data/off/allergeni_off.json"))
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
