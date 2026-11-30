"""Ricerca nelle Linee guida CREA 2018: implementazione dello strumento `cerca_linee_guida`.

Forma della risposta ed errori: contratto `contratto-risultati-ricerca` (docs/agenti/contratti/).
- risposta: {"esito": "ok" | "vuoto", "query", "direttiva", "risultati"} (+ "motivo" se vuoto);
- errori tecnici: eccezione `ErroreRicerca` con `codice` e `messaggio`; il server MCP
  (rag/server_mcp.py) la trasforma in un risultato MCP con isError=True.

Prova da riga di comando:
    python -m rag.search "quante volte mangiare dolci" --direttiva 6
"""

from __future__ import annotations

import argparse
import json

from . import config, vettori
from .direttive import DIRETTIVE, DOCUMENTO, URL_FONTE

K_PREDEFINITO = 4
MOTIVO_VUOTO = "Nessun passaggio delle linee guida supera la soglia di pertinenza."


class ErroreRicerca(Exception):
    """Errore tecnico della ricerca, con codice del contratto e messaggio in italiano."""

    def __init__(self, codice: str, messaggio: str):
        super().__init__(messaggio)
        self.codice = codice
        self.messaggio = messaggio

    def come_dict(self) -> dict:
        return {"codice": self.codice, "messaggio": self.messaggio}


def elenco_direttive() -> str:
    """Valori ammessi del filtro, ripetuti nei messaggi di errore e nella descrizione dello strumento."""
    return "; ".join(f'"{n}" = {titolo}' for n, (titolo, _, _) in DIRETTIVE.items())


def _direttiva_valida(direttiva: str | int | None) -> str | None:
    """Converte il filtro in stringa nuda ("6"); un intero (6) e' accettato e convertito."""
    if direttiva is None:
        return None
    if isinstance(direttiva, bool) or not isinstance(direttiva, (str, int)):
        valore = repr(direttiva)
    else:
        valore = str(direttiva).strip()
        if valore in {str(n) for n in DIRETTIVE}:
            return valore
    raise ErroreRicerca("direttiva_inesistente",
                        f"La direttiva {valore} non esiste. Valori ammessi: {elenco_direttive()}")


def _k_valido(k) -> int:
    if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= config.K_MASSIMO:
        raise ErroreRicerca("parametri_non_validi",
                            f"k deve essere un intero da 1 a {config.K_MASSIMO} (ricevuto {k!r}).")
    return k


def cerca_linee_guida(query: str, direttiva: str | int | None = None, k: int = K_PREDEFINITO,
                      collezione=None) -> dict:
    """Cerca i passaggi delle Linee guida piu' pertinenti alla domanda.

    Args:
        query: domanda in linguaggio naturale, in italiano.
        direttiva: filtro, "0"-"13" (un intero e' convertito in stringa); None = tutte.
        k: numero massimo di risultati, da 1 a 10.
        collezione: solo per i test, collezione Chroma da usare al posto di quella reale.

    Returns:
        {"esito": "ok" | "vuoto", "query", "direttiva", "risultati"} e "motivo" se vuoto.

    Raises:
        ErroreRicerca: codici direttiva_inesistente, parametri_non_validi, indice_non_pronto,
            embedding_non_disponibile, database_non_raggiungibile.
    """
    # --- validazione dei parametri
    if not isinstance(query, str) or not query.strip():
        raise ErroreRicerca("parametri_non_validi", "La query e' vuota: specificare il testo da cercare.")
    direttiva = _direttiva_valida(direttiva)
    k = _k_valido(k)

    # --- indice: deve esistere, non essere vuoto ed essere stato creato con il modello configurato
    try:
        coll = collezione if collezione is not None else vettori.collezione()
    except vettori.IndiceNonTrovato as errore:
        raise ErroreRicerca("indice_non_pronto", f"{errore} Eseguire l'ingestion (python -m rag.ingest).") from errore
    except Exception as errore:
        raise ErroreRicerca("database_non_raggiungibile",
                            f"Database vettoriale non raggiungibile: {errore}") from errore
    if errore_modello := vettori.modello_incoerente(coll):
        raise ErroreRicerca("indice_non_pronto", errore_modello)
    try:
        vuota = coll.count() == 0
    except Exception as errore:
        raise ErroreRicerca("database_non_raggiungibile",
                            f"Database vettoriale non raggiungibile: {errore}") from errore
    if vuota:
        raise ErroreRicerca("indice_non_pronto",
                            "L'indice e' vuoto: eseguire l'ingestion (python -m rag.ingest).")

    # --- ricerca vettoriale
    try:
        vettore = vettori.embedding_query(query.strip())
    except vettori.ErroreEmbedding as errore:
        raise ErroreRicerca("embedding_non_disponibile", str(errore)) from errore
    try:
        risposta = coll.query(
            query_embeddings=[vettore],
            n_results=k,
            where={"direttiva": int(direttiva)} if direttiva is not None else None,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as errore:
        raise ErroreRicerca("database_non_raggiungibile",
                            f"Database vettoriale non raggiungibile: {errore}") from errore

    # --- composizione dei risultati, scartando quelli sotto soglia (confronto sul valore esatto)
    risultati = []
    for id_, testo, meta, distanza in zip(risposta["ids"][0], risposta["documents"][0],
                                         risposta["metadatas"][0], risposta["distances"][0]):
        punteggio = 1 - distanza  # distanza coseno -> similarita', senza arrotondamento
        if punteggio < config.SOGLIA_PERTINENZA:
            continue
        risultati.append({
            "chunk_id": id_,
            "documento": DOCUMENTO,
            "direttiva": str(meta["direttiva"]),
            "direttiva_titolo": meta["titolo_direttiva"],
            "sezione": meta["sezione"],
            "pagina": meta["pagina"],  # pagina del file PDF (la stampata e' in meta["pagina_stampata"])
            "punteggio": punteggio,
            "url": f"{URL_FONTE}#page={meta['pagina']}",
            "testo": testo,
        })
    risultati.sort(key=lambda r: r["punteggio"], reverse=True)

    risposta_finale = {"esito": "ok" if risultati else "vuoto", "query": query,
                       "direttiva": direttiva, "risultati": risultati}
    if not risultati:
        risposta_finale["motivo"] = MOTIVO_VUOTO
    return risposta_finale


def main() -> None:
    parser = argparse.ArgumentParser(description="Prova di cerca_linee_guida")
    parser.add_argument("query")
    parser.add_argument("--direttiva", default=None)
    parser.add_argument("-k", type=int, default=K_PREDEFINITO)
    args = parser.parse_args()
    try:
        risultato = cerca_linee_guida(args.query, args.direttiva, args.k)
    except ErroreRicerca as errore:
        risultato = {"errore": errore.come_dict()}
    print(json.dumps(risultato, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
