"""Catalogo Open Food Facts: caricamento del JSON in SQLite in memoria e ricerca (C-O04, C-O05, C-T02)."""
import json
import re
import sqlite3
from pathlib import Path

from mcp_prodotti.errori import ErroreStrumento
from mcp_prodotti.testo import normalizza

CATEGORIE_AMMESSE = ("biscotti", "cereali", "yogurt", "bevande")
MAX_RISULTATI = 5

SCHEMA = """
CREATE TABLE prodotti (
    codice_a_barre TEXT PRIMARY KEY,
    nome TEXT, marca TEXT, categoria TEXT, nutriscore TEXT,
    energia_kcal REAL, grassi_g REAL, zuccheri_g REAL, sale_g REAL, proteine_g REAL,
    allergens_tags TEXT, traces_tags TEXT,
    ingredients_text_it TEXT, ingredients_text TEXT,
    testo_ricerca TEXT
)
"""


def _numero(valore) -> float | None:
    """Un valore nutrizionale assente o non numerico diventa NULL (mai stime)."""
    if isinstance(valore, bool) or not isinstance(valore, (int, float)):
        return None
    return float(valore)


def _tag_come_json(valore) -> str | None:
    """Campo assente -> NULL; presente (anche vuoto) -> testo JSON."""
    return None if valore is None else json.dumps(valore)


def _testo_o_none(valore) -> str | None:
    return valore if isinstance(valore, str) and valore.strip() else None


def _riga(p: dict) -> tuple:
    nome = _testo_o_none(p.get("product_name_it")) or _testo_o_none(p.get("product_name")) or ""
    brands = p.get("brands") or ""
    marca = brands.split(",")[0].strip() or None
    grado = str(p.get("nutriscore_grade") or "").lower()
    nutriscore = grado if grado in ("a", "b", "c", "d", "e") else None
    nutr = p.get("nutriments") or {}
    categoria = p.get("categoria")
    testo_ricerca = normalizza(f"{nome} {marca or ''} {categoria or ''}")
    return (
        str(p["code"]), nome, marca, categoria, nutriscore,
        _numero(nutr.get("energy-kcal_100g")), _numero(nutr.get("fat_100g")),
        _numero(nutr.get("sugars_100g")), _numero(nutr.get("salt_100g")),
        _numero(nutr.get("proteins_100g")),
        _tag_come_json(p.get("allergens_tags")), _tag_come_json(p.get("traces_tags")),
        _testo_o_none(p.get("ingredients_text_it")), _testo_o_none(p.get("ingredients_text")),
        testo_ricerca,
    )


def carica_nomi_allergeni(percorso: Path | None) -> dict[str, str]:
    """Dal dizionario di OFF: nome normalizzato (in ogni lingua) -> tag standard.

    File mancante o non valido: dizionario vuoto, senza eccezioni (decide il chiamante).
    """
    if percorso is None:
        return {}
    try:
        dati = json.loads(Path(percorso).read_text(encoding="utf-8"))
        nomi = {}
        for tag, per_lingua in dati["allergeni"].items():
            for nome in per_lingua.values():
                nomi[normalizza(nome)] = tag
        return nomi
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def traduci_tag(tags: list, nomi: dict[str, str]) -> list:
    """Aggiunge il tag standard per ogni tag non standard il cui testo e' ESATTAMENTE un nome
    del dizionario (es. «en:Fruits à coque» -> «en:nuts»). I tag originali restano."""
    risultato = list(tags)
    standard = set(nomi.values())
    for tag in tags:
        if not isinstance(tag, str) or tag in standard:
            continue
        testo = normalizza(tag.split(":", 1)[-1].replace("-", " "))
        trovato = nomi.get(testo)
        if trovato is not None and trovato not in risultato:
            risultato.append(trovato)
    return risultato


def _tradotti(valore, nomi_allergeni: dict | None):
    """Applica traduci_tag a una lista di tag; assente o non lista resta com'e'."""
    if nomi_allergeni and isinstance(valore, list):
        return traduci_tag(valore, nomi_allergeni)
    return valore


def carica_catalogo(percorso: Path, nomi_allergeni: dict | None = None) -> sqlite3.Connection:
    try:
        dati = json.loads(Path(percorso).read_text(encoding="utf-8"))
        prodotti = dati["prodotti"]
        for p in prodotti:
            for campo in ("allergens_tags", "traces_tags"):
                if campo in p:
                    p[campo] = _tradotti(p[campo], nomi_allergeni)
        righe = [_riga(p) for p in prodotti]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as errore:
        raise ErroreStrumento(
            "catalogo_non_disponibile", f"Catalogo dei prodotti non disponibile: {errore}"
        ) from errore
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    conn.executemany("INSERT OR REPLACE INTO prodotti VALUES (" + ",".join("?" * 15) + ")", righe)
    conn.commit()
    return conn


def prodotto(conn: sqlite3.Connection, codice_a_barre: str) -> dict | None:
    riga = conn.execute(
        "SELECT * FROM prodotti WHERE codice_a_barre = ?", (codice_a_barre,)
    ).fetchone()
    return dict(riga) if riga else None


def come_risultato(riga: dict) -> dict:
    return {
        "codice_a_barre": riga["codice_a_barre"],
        "nome": riga["nome"],
        "marca": riga["marca"],
        "categoria": riga["categoria"],
        "nutriscore": riga["nutriscore"],
        "valori_100g": {
            "energia_kcal": riga["energia_kcal"],
            "grassi_g": riga["grassi_g"],
            "zuccheri_g": riga["zuccheri_g"],
            "sale_g": riga["sale_g"],
            "proteine_g": riga["proteine_g"],
        },
    }


NOTA_CATEGORIA = "Nessun prodotto nella categoria «{categoria}»: ricerca ripetuta su tutte le categorie."


def cerca_prodotto(conn, nome: str | None, codice_a_barre: str | None, categoria: str | None) -> dict:
    nome = (nome or "").strip()
    codice = (codice_a_barre or "").strip()
    categoria_norm = normalizza(categoria) if categoria and categoria.strip() else None
    # Nome e codice insieme non vanno mai. Senza nessuno dei due basta la categoria
    # (2026-12-15): i modelli piccoli chiamano lo strumento con {"categoria": "biscotti"} e,
    # con l'errore, rinunciavano a cercare; ora ricevono i prodotti di quella categoria.
    if (nome and codice) or (not nome and not codice and not categoria_norm):
        raise ErroreStrumento(
            "parametri_non_validi",
            "Indica uno tra nome e codice_a_barre, oppure solo la categoria.",
        )
    if categoria_norm and categoria_norm not in CATEGORIE_AMMESSE:
        raise ErroreStrumento(
            "parametri_non_validi",
            f"Categoria sconosciuta. Valori ammessi: {', '.join(CATEGORIE_AMMESSE)}.",
        )

    condizioni, parametri = [], []
    if codice:
        condizioni.append("codice_a_barre = ?")
        parametri.append(codice)
        cercato = codice
    elif not nome:
        # Solo la categoria: la condizione sulla categoria la aggiunge il blocco più sotto.
        cercato = f"categoria {categoria_norm}"
    else:
        # Solo lettere e cifre: la punteggiatura fa da separatore. I dati di OFF scrivono
        # la stessa marca in modi diversi («Kellogg's», «KELLOGG S», «Kelloggs») e gli
        # apostrofi ' e ’ sono caratteri diversi: «kellogg» compare in tutte le varianti.
        parole = re.findall(r"[a-z0-9]+", normalizza(nome))
        if not parole:
            raise ErroreStrumento("parametri_non_validi", "Il nome indicato non contiene parole utili.")
        for parola in parole:
            condizioni.append("testo_ricerca LIKE ?")
            parametri.append(f"%{parola}%")
        cercato = nome

    def trova(con_categoria: bool) -> list[dict]:
        dove, valori = list(condizioni), list(parametri)
        if con_categoria:
            dove.append("categoria = ?")
            valori.append(categoria_norm)
        return [dict(r) for r in conn.execute(
            "SELECT * FROM prodotti WHERE " + " AND ".join(dove) + " ORDER BY nome", valori
        )]

    righe = trova(con_categoria=bool(categoria_norm))
    extra = {}
    # Il ripiego vale solo se c'è un nome o un codice (condizioni non vuote): con la sola
    # categoria, «ripetere su tutte le categorie» vorrebbe dire una query senza condizioni.
    if not righe and categoria_norm and condizioni:
        # Categoria sbagliata = falso «non è nel catalogo» (fase 2: «Fiocchi di Latte» cercati
        # tra i cereali): si ripete una volta sola su tutte le categorie, e lo si dice.
        righe = trova(con_categoria=False)
        extra = {"categoria_ignorata": categoria_norm, "nota": NOTA_CATEGORIA.format(categoria=categoria_norm)}
    if not righe:
        vuoto = {"esito": "vuoto", "motivo": f"Nessun prodotto del catalogo locale corrisponde a «{cercato}»"}
        if extra:
            vuoto["motivo"] += ", in nessuna categoria"
            vuoto["categoria_ignorata"] = categoria_norm
        return vuoto
    if len(righe) > MAX_RISULTATI:
        return {"esito": "troppe_corrispondenze", "numero": len(righe),
                "esempi": [r["nome"] + (f" · {r['marca']}" if r["marca"] else "")
                           for r in righe[:MAX_RISULTATI]],
                "motivo": "Precisa marca o nome", **extra}
    return {"esito": "ok", "prodotti": [come_risultato(r) for r in righe], **extra}
