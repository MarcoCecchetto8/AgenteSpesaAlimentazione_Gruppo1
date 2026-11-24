"""Ricerca nelle Linee guida CREA 2018: implementazione dello strumento `cerca_linee_guida`.

La funzione non solleva mai eccezioni: ogni problema e' restituito come
status "errore" o "nessun_risultato", cosi' l'agente puo' dichiararlo all'utente.

Uso da parte del server MCP (membro 1):
    from rag.search import cerca_linee_guida

    @mcp.tool()
    def cerca_linee_guida_tool(query: str, direttiva: int | None = None, k: int = 5) -> dict:
        return cerca_linee_guida(query, direttiva, k)

Prova da riga di comando:
    python -m rag.search "quante volte mangiare dolci" --direttiva 6
"""

from __future__ import annotations

import argparse
import json

from . import config, vettori
from .direttive import DIRETTIVE, FONTE, URL_FONTE


def _errore(messaggio: str) -> dict:
    return {"status": "errore", "messaggio": messaggio, "risultati": []}


def _elenco_direttive() -> str:
    return "; ".join(f"{n} = {titolo}" for n, (titolo, _, _) in DIRETTIVE.items())


def cerca_linee_guida(query: str, direttiva: int | None = None, k: int = 5,
                      collezione=None) -> dict:
    """Cerca i passaggi delle Linee guida piu' pertinenti alla domanda.

    Args:
        query: domanda o testo da cercare (in italiano).
        direttiva: numero della direttiva (capitolo) 0-13 per filtrare, None = tutte.
        k: numero massimo di passaggi restituiti (1-10).
        collezione: solo per i test, collezione Chroma da usare al posto di quella reale.

    Returns:
        dict con "status" ("ok" | "nessun_risultato" | "errore"), "messaggio", "risultati".
        Ogni risultato: id, testo, direttiva, titolo_direttiva, sezione, pagina, punteggio, fonte, url.
    """
    # --- validazione dei parametri
    if not isinstance(query, str) or not query.strip():
        return _errore("La query e' vuota: specificare il testo da cercare.")
    if direttiva is not None:
        try:
            direttiva = int(direttiva)
        except (TypeError, ValueError):
            return _errore(f"Direttiva non valida: {direttiva!r}. Valori ammessi: {_elenco_direttive()}")
        if direttiva not in DIRETTIVE:
            return _errore(f"La direttiva {direttiva} non esiste. Valori ammessi: {_elenco_direttive()}")
    try:
        k = max(1, min(int(k), config.K_MASSIMO))
    except (TypeError, ValueError):
        k = 5

    # --- indice: deve esistere ed essere stato creato con il modello configurato
    try:
        coll = collezione if collezione is not None else vettori.collezione()
    except Exception as errore:  # Chroma spento, collezione mancante (ingestion non eseguita)...
        return _errore(f"Database vettoriale non disponibile o indice non creato: {errore}")
    if errore_modello := vettori.modello_incoerente(coll):
        return _errore(errore_modello)

    # --- ricerca vettoriale
    try:
        vettore = vettori.embedding_query(query.strip())
    except vettori.ErroreEmbedding as errore:
        return _errore(str(errore))
    try:
        risposta = coll.query(
            query_embeddings=[vettore],
            n_results=k,
            where={"direttiva": direttiva} if direttiva is not None else None,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as errore:  # Chroma spento, collezione mancante (ingestion non eseguita)...
        return _errore(f"Database vettoriale non disponibile o indice non creato: {errore}")

    # --- composizione dei risultati, scartando quelli poco pertinenti
    risultati = []
    for id_, testo, meta, distanza in zip(risposta["ids"][0], risposta["documents"][0],
                                         risposta["metadatas"][0], risposta["distances"][0]):
        similarita = 1 - distanza  # distanza coseno -> similarita'
        if similarita < config.SOGLIA_PERTINENZA:  # confronto sul valore esatto, non arrotondato
            continue
        punteggio = round(similarita, 2)
        risultati.append({
            "id": id_,
            "testo": testo,
            "direttiva": meta["direttiva"],
            "titolo_direttiva": meta["titolo_direttiva"],
            "sezione": meta["sezione"],
            "pagina": meta["pagina"],
            "punteggio": punteggio,
            "fonte": meta.get("fonte", FONTE),
            "url": f"{URL_FONTE}#page={meta.get('pagina_pdf', meta['pagina'] + 1)}",
        })

    if not risultati:
        ambito = f" nella direttiva {direttiva}" if direttiva is not None else ""
        return {"status": "nessun_risultato",
                "messaggio": f"Nessun passaggio pertinente trovato nelle Linee guida{ambito}.",
                "risultati": []}
    n = len(risultati)
    messaggio = "1 passaggio trovato." if n == 1 else f"{n} passaggi trovati."
    return {"status": "ok", "messaggio": messaggio, "risultati": risultati}


def main() -> None:
    parser = argparse.ArgumentParser(description="Prova di cerca_linee_guida")
    parser.add_argument("query")
    parser.add_argument("--direttiva", type=int, default=None)
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args()
    print(json.dumps(cerca_linee_guida(args.query, args.direttiva, args.k), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
