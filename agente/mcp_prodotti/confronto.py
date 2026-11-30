"""confronta_prodotti: minimo, massimo e differenza calcolati nel codice, mai dal modello (C-T04, COM-06)."""
from mcp_prodotti.catalogo import come_risultato, prodotto
from mcp_prodotti.errori import ErroreStrumento

MIN_PRODOTTI = 2
MAX_PRODOTTI = 5
VALORI = ("energia_kcal", "grassi_g", "zuccheri_g", "sale_g", "proteine_g")
UNITA = "per 100 g (per 100 ml nelle bevande)"
DATO_ASSENTE = "dato assente"


def _confronto_valore(records: list[dict], campo: str) -> dict:
    presenti = [r for r in records if r[campo] is not None]
    esclusi = [{"codice_a_barre": r["codice_a_barre"], "motivo": DATO_ASSENTE}
               for r in records if r[campo] is None]
    if len(presenti) < 2:
        # con meno di due valori non c'è nulla da confrontare
        return {"minimo": None, "massimo": None, "differenza": None, "esclusi": esclusi}
    # min() e max() restituiscono il primo in caso di parità
    minimo = min(presenti, key=lambda r: r[campo])
    massimo = max(presenti, key=lambda r: r[campo])
    return {
        "minimo": {"codice_a_barre": minimo["codice_a_barre"], "valore": minimo[campo]},
        "massimo": {"codice_a_barre": massimo["codice_a_barre"], "valore": massimo[campo]},
        "differenza": round(massimo[campo] - minimo[campo], 2),
        "esclusi": esclusi,
    }


def _ordine_nutriscore(records: list[dict]) -> dict:
    con_grado = [r for r in records if r["nutriscore"] is not None]
    esclusi = [{"codice_a_barre": r["codice_a_barre"], "motivo": DATO_ASSENTE}
               for r in records if r["nutriscore"] is None]
    ordinati = sorted(con_grado, key=lambda r: r["nutriscore"])  # a < b < ...; sorted è stabile
    return {"ordine": [r["codice_a_barre"] for r in ordinati], "esclusi": esclusi}


def confronta_su_prodotti(records: list[dict]) -> dict:
    confronto = {campo: _confronto_valore(records, campo) for campo in VALORI}
    confronto["nutriscore"] = _ordine_nutriscore(records)
    return {"esito": "ok", "prodotti": [come_risultato(r) for r in records],
            "confronto": confronto, "unita": UNITA}


def confronta_prodotti(conn, codici_a_barre: list[str]) -> dict:
    if not isinstance(codici_a_barre, list) or any(
            not isinstance(c, str) or not c.strip() for c in codici_a_barre):
        raise ErroreStrumento("parametri_non_validi",
                              "codici_a_barre deve essere una lista di codici non vuoti.")
    codici = [c.strip() for c in codici_a_barre]
    if not MIN_PRODOTTI <= len(codici) <= MAX_PRODOTTI:
        raise ErroreStrumento("parametri_non_validi",
                              f"Servono da {MIN_PRODOTTI} a {MAX_PRODOTTI} codici a barre.")
    if len(set(codici)) != len(codici):
        raise ErroreStrumento("parametri_non_validi", "I codici a barre non devono ripetersi.")
    records = [prodotto(conn, c) for c in codici]
    mancanti = [c for c, r in zip(codici, records) if r is None]
    if mancanti:
        raise ErroreStrumento("prodotto_non_trovato",
                              "Prodotti non presenti nel catalogo: " + ", ".join(mancanti))
    return confronta_su_prodotti(records)
