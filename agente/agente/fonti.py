"""Fonti dalle citazioni del testo finale (COM-05, ADR-018).

Le fonti inviate all'app sono solo quelle che il modello ha citato nella
risposta con l'etichetta `[direttiva N, pag. P]` e che corrispondono a un
risultato di `cerca_linee_guida` ottenuto nel turno.
"""

import logging
import re

log = logging.getLogger(__name__)

# Citazione tollerante (maiuscole/minuscole ignorate, vedi re.IGNORECASE):
#   \bdir(?:ettiva)?\.?   "direttiva", "dir." o "dir"
#   \s*(\d+)              il numero della direttiva (gruppo 1)
#   \s*(?:[,;]|\be\b)?\s* separatore facoltativo: virgola, punto e virgola o "e"
#   (?:pagina|pag|p)\.?   "pagina", "pag", "pag." oppure "p."
#   \s*(\d+)              il numero di pagina (gruppo 2)
# Le parentesi [] o () attorno alla citazione non servono: restano fuori dal match.
CITAZIONE = re.compile(
    r"\bdir(?:ettiva)?\.?\s*(\d+)\s*(?:[,;]|\be\b)?\s*(?:pagina|pag|p)\.?\s*(\d+)",
    re.IGNORECASE,
)


def etichetta(direttiva: str, pagina: int) -> str:
    """Etichetta che il modello deve copiare per citare un passaggio."""
    return f"[direttiva {direttiva}, pag. {pagina}]"


def trova_citazioni(testo: str) -> list[tuple[str, int]]:
    """Coppie (direttiva, pagina) citate, in ordine di prima comparsa, senza doppioni."""
    trovate: list[tuple[str, int]] = []
    for direttiva, pagina in CITAZIONE.findall(testo):
        coppia = (_normalizza_numero(direttiva), int(pagina))
        if coppia not in trovate:
            trovate.append(coppia)
    return trovate


def _normalizza_numero(valore) -> str:
    """Numero senza zeri iniziali ("06" -> "6", "0" -> "0", 92.0 -> "92");
    se non è numerico resta la stringa originale."""
    try:
        return str(int(float(str(valore).strip())))
    except ValueError:
        return str(valore)


def _testo_o_none(valore) -> str | None:
    """Stringa non vuota oppure None (mai "")."""
    if valore is None or str(valore) == "":
        return None
    return str(valore)


def _fonte(r: dict) -> dict:
    """Un risultato di ricerca nel formato dell'evento `sources`."""
    return {
        "documento": str(r["documento"]),
        "direttiva": _testo_o_none(r.get("direttiva")),
        "sezione": _testo_o_none(r.get("sezione")),
        "pagina": int(_normalizza_numero(r["pagina"])),
        "url": _testo_o_none(r.get("url")),
        "chunk_id": _testo_o_none(r.get("chunk_id")),
    }


def scegli_fonti(testo: str, risultati: list[dict]) -> tuple[list[dict], int]:
    """Fonti citate nel testo e numero di citazioni senza risultato corrispondente."""
    fonti: list[dict] = []
    visti: set = set()
    non_valide = 0
    for direttiva, pagina in trova_citazioni(testo):
        corrispondenti = [
            r for r in risultati
            if r.get("documento")
            and _normalizza_numero(r.get("direttiva", "")) == direttiva
            and _normalizza_numero(r.get("pagina")) == str(pagina)
        ]
        if not corrispondenti:
            non_valide += 1
            log.info("citazione non valida: direttiva %s, pag. %s", direttiva, pagina)
        for r in corrispondenti:
            if r.get("chunk_id") in visti:
                continue
            visti.add(r.get("chunk_id"))
            fonti.append(_fonte(r))
    return fonti, non_valide
