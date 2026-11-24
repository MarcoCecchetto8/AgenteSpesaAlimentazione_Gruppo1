"""Crea il catalogo locale dei prodotti a partire da Open Food Facts.

Lo script va eseguito UNA SOLA VOLTA: il database risultante (data/catalogo.db)
viene salvato nel repository e gli strumenti dell'agente interrogano solo quello.

Rispetta i limiti di Open Food Facts (10 ricerche/minuto per IP) attendendo
PAUSA_SECONDI tra una richiesta e l'altra e gestendo le risposte HTTP 429.

Uso:
    python retrieval/catalog/fetch_off.py
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path

import requests

URL_RICERCA = "https://world.openfoodfacts.org/api/v2/search"
USER_AGENT = os.getenv("OFF_USER_AGENT", "ProgettoScuolaITS-Gruppo1/1.0 (progetto didattico)")
PAUSA_SECONDI = 7  # 10 ricerche/minuto -> almeno 6 s; 7 per margine (l'aula condivide l'IP)
TIMEOUT_SECONDI = 30
MAX_TENTATIVI = 8

CARTELLA_DATI = Path(__file__).resolve().parent.parent / "data"
PERCORSO_DB = Path(os.getenv("CATALOGO_DB", CARTELLA_DATI / "catalogo.db"))
# risposte grezze salvate su disco: se lo script si interrompe, al riavvio non si riscarica
CARTELLA_CACHE = CARTELLA_DATI / "cache_off"

# (categoria nel nostro catalogo, tag della categoria su Open Food Facts, numero di prodotti)
CATEGORIE: list[tuple[str, str, int]] = [
    ("biscotti", "en:biscuits", 16),
    ("cereali_colazione", "en:breakfast-cereals", 16),
    ("yogurt", "en:yogurts", 16),
    ("bevande", "en:fruit-juices", 8),
    ("bevande", "en:sodas", 8),
]

CAMPI = ",".join([
    "code", "product_name", "product_name_it", "brands", "nutriscore_grade",
    "nutriments", "allergens_tags", "traces_tags",
    "ingredients_text_it", "ingredients_text",
])

SCHEMA = """
CREATE TABLE IF NOT EXISTS prodotti (
    codice_a_barre TEXT PRIMARY KEY,
    nome           TEXT NOT NULL,
    marca          TEXT,
    categoria      TEXT NOT NULL,
    nutriscore     TEXT,     -- a..e, NULL se assente
    energia_kcal   REAL,     -- valori per 100 g, NULL se assenti
    grassi         REAL,
    zuccheri       REAL,
    sale           REAL,
    proteine       REAL,
    allergeni      TEXT,     -- JSON (lista di tag) oppure NULL = dato non disponibile
    tracce         TEXT,     -- JSON (lista di tag) oppure NULL = dato non disponibile
    ingredienti    TEXT
);
"""


def cerca_categoria(sessione: requests.Session, tag: str, quanti: int) -> list[dict]:
    """Restituisce i prodotti di una categoria, dalla cache se gia' scaricati."""
    cache = CARTELLA_CACHE / (tag.replace(":", "_") + ".json")
    if cache.exists():
        print("  (dalla cache)")
        return json.loads(cache.read_text(encoding="utf-8"))
    prodotti = _scarica_categoria(sessione, tag, quanti)
    CARTELLA_CACHE.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(prodotti, ensure_ascii=False), encoding="utf-8")
    time.sleep(PAUSA_SECONDI)  # pausa solo dopo una richiesta reale
    return prodotti


def _scarica_categoria(sessione: requests.Session, tag: str, quanti: int) -> list[dict]:
    """Scarica i prodotti piu' diffusi in Italia per una categoria, con retry su 429/503/errori."""
    parametri = {
        "categories_tags": tag,
        "countries_tags": "en:italy",
        "fields": CAMPI,
        "page_size": quanti * 2,  # ne chiediamo di piu': alcuni verranno scartati
        "sort_by": "unique_scans_n",
    }
    for tentativo in range(1, MAX_TENTATIVI + 1):
        try:
            risposta = sessione.get(URL_RICERCA, params=parametri, timeout=TIMEOUT_SECONDI)
        except requests.RequestException as errore:
            print(f"  errore di rete ({errore}), tentativo {tentativo}/{MAX_TENTATIVI}")
        else:
            if risposta.status_code == 200:
                return risposta.json().get("products", [])
            print(f"  HTTP {risposta.status_code}, tentativo {tentativo}/{MAX_TENTATIVI}")
        time.sleep(min(PAUSA_SECONDI * 2 * tentativo, 60))  # attesa crescente
    raise RuntimeError(f"Impossibile scaricare la categoria {tag}")


def _numero(valore) -> float | None:
    try:
        return round(float(valore), 2)
    except (TypeError, ValueError):
        return None


def _lista_tag(prodotto: dict, campo: str, ha_ingredienti: bool) -> str | None:
    """Restituisce i tag come JSON, oppure None se il dato non e' affidabile.

    Una lista vuota viene considerata "nessun allergene dichiarato" SOLO se il prodotto
    ha la lista ingredienti; altrimenti non sappiamo nulla -> None ("non verificabile").
    """
    if campo not in prodotto:
        return None
    tag = prodotto[campo] or []
    if not tag and not ha_ingredienti:
        return None
    return json.dumps(tag, ensure_ascii=False)


def normalizza(prodotto: dict, categoria: str) -> dict | None:
    """Converte un prodotto OFF nel formato del catalogo; None se inutilizzabile."""
    codice = (prodotto.get("code") or "").strip()
    nome = (prodotto.get("product_name_it") or prodotto.get("product_name") or "").strip()
    if not codice or not nome:
        return None
    n = prodotto.get("nutriments") or {}
    ingredienti = (prodotto.get("ingredients_text_it") or prodotto.get("ingredients_text") or "").strip()
    nutriscore = (prodotto.get("nutriscore_grade") or "").lower()
    return {
        "codice_a_barre": codice,
        "nome": nome,
        "marca": (prodotto.get("brands") or "").split(",")[0].strip() or None,
        "categoria": categoria,
        "nutriscore": nutriscore if nutriscore in {"a", "b", "c", "d", "e"} else None,
        "energia_kcal": _numero(n.get("energy-kcal_100g")),
        "grassi": _numero(n.get("fat_100g")),
        "zuccheri": _numero(n.get("sugars_100g")),
        "sale": _numero(n.get("salt_100g")),
        "proteine": _numero(n.get("proteins_100g")),
        "allergeni": _lista_tag(prodotto, "allergens_tags", bool(ingredienti)),
        "tracce": _lista_tag(prodotto, "traces_tags", bool(ingredienti)),
        "ingredienti": ingredienti or None,
    }


def main() -> None:
    PERCORSO_DB.parent.mkdir(parents=True, exist_ok=True)
    sessione = requests.Session()
    sessione.headers["User-Agent"] = USER_AGENT

    catalogo: dict[str, dict] = {}
    for categoria, tag, quanti in CATEGORIE:
        print(f"Scarico {tag} -> {categoria} ...")
        presi = 0
        for grezzo in cerca_categoria(sessione, tag, quanti):
            prodotto = normalizza(grezzo, categoria)
            # preferiamo prodotti con Nutri-Score e valori nutrizionali
            if prodotto is None or prodotto["codice_a_barre"] in catalogo:
                continue
            if prodotto["nutriscore"] is None or prodotto["energia_kcal"] is None:
                continue
            catalogo[prodotto["codice_a_barre"]] = prodotto
            presi += 1
            if presi >= quanti:
                break
        print(f"  {presi} prodotti")

    with sqlite3.connect(PERCORSO_DB) as conn:
        conn.executescript("DROP TABLE IF EXISTS prodotti;" + SCHEMA)
        colonne = list(next(iter(catalogo.values())).keys())
        conn.executemany(
            f"INSERT INTO prodotti ({', '.join(colonne)}) VALUES ({', '.join('?' * len(colonne))})",
            [tuple(p[c] for c in colonne) for p in catalogo.values()],
        )
    print(f"Catalogo salvato in {PERCORSO_DB}: {len(catalogo)} prodotti")


if __name__ == "__main__":
    main()
