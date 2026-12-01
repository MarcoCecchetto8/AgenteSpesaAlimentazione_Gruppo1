"""Scarica il catalogo locale dei prodotti da Open Food Facts (OFF).

Basato su `retrieval/catalog/fetch_off.py` del branch `catalogo-off`
(ruolo Documenti e retrieval).

Va lanciato a mano, UNA SOLA VOLTA (mai da `docker compose up`): scrive
`data/off/catalogo.json`, che viene versionato. A runtime l'agente non
chiama mai OFF (ADR-003).

Rispetta i limiti di OFF: pausa di PAUSA_SECONDI tra due richieste reali e
nuovi tentativi con attesa crescente su 429/503/errori di rete.

Il file contiene i campi di OFF cosi' come arrivano, ridotti all'elenco
CAMPI_OFF. Un campo assente in OFF resta assente: serve a distinguere
"nessun allergene" da "nessun dato".

Uso (dalla cartella agente/):
    python -m script.scarica_catalogo
"""

import json
import time
from datetime import date
from pathlib import Path

import httpx

URL_RICERCA = "https://world.openfoodfacts.org/api/v2/search"
URL_PRODOTTO = "https://world.openfoodfacts.org/api/v2/product/{codice}"
USER_AGENT = "AssistenteCulinario/0.1 (+https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1)"
PAUSA_SECONDI = 8  # almeno 6 s per il limite di 10 ricerche/minuto; 8 per margine
TIMEOUT_SECONDI = 30
MAX_TENTATIVI = 8

CARTELLA_SCRIPT = Path(__file__).resolve().parent
# Risposte grezze, escluse da git. La chiave della cache non include page_size:
# dopo aver cambiato le quote in CATEGORIE, cancellare questa cartella per riscaricare.
CARTELLA_CACHE = CARTELLA_SCRIPT / "cache_off"
PERCORSO_CATALOGO = CARTELLA_SCRIPT.parent.parent / "data" / "off" / "catalogo.json"

# (categoria nel catalogo, tag della categoria su OFF, numero di prodotti)
CATEGORIE: list[tuple[str, str, int]] = [
    ("biscotti", "en:biscuits", 25),
    ("cereali", "en:breakfast-cereals", 25),
    ("yogurt", "en:yogurts", 25),
    ("bevande", "en:fruit-juices", 13),
    ("bevande", "en:sodas", 12),
]

# (codice a barre, categoria): prodotti scelti a mano per i casi di prova.
# Vuoto per ora: si riempie dopo una prima ispezione del catalogo.
PRODOTTI_PER_I_TEST: list[tuple[str, str]] = []

CAMPI_OFF = [
    "code", "product_name", "product_name_it", "brands", "lang",
    "nutriscore_grade", "nutriments", "allergens_tags", "traces_tags",
    "ingredients_text_it", "ingredients_text",
]
CHIAVI_NUTRIMENTI = [
    "energy-kcal_100g", "fat_100g", "sugars_100g", "salt_100g", "proteins_100g",
]


# --- Funzioni pure (testate, senza rete) ---

def riduci_prodotto(grezzo: dict, categoria: str) -> dict | None:
    """Tiene solo i campi di CAMPI_OFF presenti e aggiunge la categoria.

    Restituisce None se mancano il codice o il nome.
    """
    codice = str(grezzo.get("code") or "").strip()
    nome = grezzo.get("product_name_it") or grezzo.get("product_name") or ""
    if not codice or not nome.strip():
        return None
    ridotto = {campo: grezzo[campo] for campo in CAMPI_OFF if campo in grezzo}
    if "nutriments" in ridotto:
        nutrimenti = ridotto["nutriments"] or {}
        ridotto["nutriments"] = {
            chiave: nutrimenti[chiave] for chiave in CHIAVI_NUTRIMENTI if chiave in nutrimenti
        }
    ridotto["code"] = codice  # sempre testo, senza spazi
    ridotto["categoria"] = categoria
    return ridotto


def scegli_prodotti(grezzi: list[dict], categoria: str, quanti: int, gia_presi: set[str]) -> list[dict]:
    """Riduce i prodotti in ordine, saltando scarti e doppioni, fino a `quanti`."""
    scelti = []
    for grezzo in grezzi:
        if len(scelti) >= quanti:
            break
        prodotto = riduci_prodotto(grezzo, categoria)
        if prodotto is None or prodotto["code"] in gia_presi:
            continue
        scelti.append(prodotto)
        gia_presi.add(prodotto["code"])
    return scelti


def componi_catalogo(prodotti: list[dict], acquisito_il: str) -> dict:
    """Aggiunge l'intestazione (fonte, licenza, data) alla lista dei prodotti."""
    return {
        "fonte": "Open Food Facts — https://world.openfoodfacts.org",
        "licenza": "Open Database License (ODbL) 1.0; dati dei contributori di Open Food Facts",
        "acquisito_il": acquisito_il,
        "user_agent": USER_AGENT,
        "script": "agente/script/scarica_catalogo.py",
        "prodotti": prodotti,
    }


# --- Parte con la rete: _richiedi e' testata con risposte finte, main() si lancia a mano ---

class ErroreNonRiprovabile(RuntimeError):
    """Risposta che non ha senso rifare (es. 404 o risposta senza i dati attesi)."""


# Solo questi codici HTTP si ritentano: limite di richieste o server in difficolta'
STATUS_DA_RITENTARE = {429, 502, 503, 504}


def _richiedi(client: httpx.Client, url: str, parametri: dict, chiave: str) -> dict:
    """GET con nuovi tentativi (attesa crescente) su 429/502/503/504, errori di rete
    e risposte 200 non JSON. Altri codici HTTP: ErroreNonRiprovabile subito.

    La risposta deve essere un dizionario che contiene `chiave`.
    """
    for tentativo in range(1, MAX_TENTATIVI + 1):
        try:
            risposta = client.get(url, params=parametri, timeout=TIMEOUT_SECONDI)
        except httpx.HTTPError as errore:
            print(f"  errore di rete ({errore}), tentativo {tentativo}/{MAX_TENTATIVI}")
        else:
            if risposta.status_code == 200:
                try:
                    dati = risposta.json()
                except ValueError:
                    print(f"  risposta non JSON, tentativo {tentativo}/{MAX_TENTATIVI}")
                else:
                    # un valore null (es. {"products": null}) conta come chiave mancante
                    if isinstance(dati, dict) and dati.get(chiave) is not None:
                        return dati
                    raise ErroreNonRiprovabile(f"risposta senza '{chiave}': {url}")
            elif risposta.status_code in STATUS_DA_RITENTARE:
                print(f"  HTTP {risposta.status_code}, tentativo {tentativo}/{MAX_TENTATIVI}")
            else:
                raise ErroreNonRiprovabile(f"HTTP {risposta.status_code}: {url}")
        if tentativo < MAX_TENTATIVI:  # niente attesa dopo l'ultimo tentativo
            time.sleep(min(PAUSA_SECONDI * 2 * tentativo, 60))
    raise RuntimeError(f"Impossibile scaricare {url}")


def _con_cache(client: httpx.Client, nome_cache: str, url: str, parametri: dict, chiave: str) -> dict:
    """Risposta dalla cache su disco, oppure scaricata e salvata."""
    file_cache = CARTELLA_CACHE / (nome_cache.replace(":", "_") + ".json")
    if file_cache.exists():
        print("  (dalla cache)")
        return json.loads(file_cache.read_text(encoding="utf-8"))
    try:
        risposta = _richiedi(client, url, parametri, chiave)  # in cache solo risposte valide
        CARTELLA_CACHE.mkdir(parents=True, exist_ok=True)
        file_cache.write_text(json.dumps(risposta, ensure_ascii=False), encoding="utf-8")
        return risposta
    finally:
        time.sleep(PAUSA_SECONDI)  # pausa dopo OGNI richiesta reale (anche fallita), non dopo la cache


def main() -> None:
    campi = ",".join(CAMPI_OFF)
    prodotti: list[dict] = []
    gia_presi: set[str] = set()
    with httpx.Client(headers={"User-Agent": USER_AGENT}) as client:
        for categoria, tag, quanti in CATEGORIE:
            print(f"Scarico {tag} -> {categoria} ...")
            parametri = {
                "categories_tags": tag,
                "countries_tags": "en:italy",
                "fields": campi,
                "page_size": quanti * 2,  # ne chiediamo di piu': alcuni verranno scartati
                "sort_by": "unique_scans_n",
            }
            risposta = _con_cache(client, "ricerca_" + tag, URL_RICERCA, parametri, "products")
            scelti = scegli_prodotti(risposta.get("products", []), categoria, quanti, gia_presi)
            print(f"  {len(scelti)} prodotti")
            prodotti += scelti

        for codice, categoria in PRODOTTI_PER_I_TEST:
            print(f"Scarico il prodotto {codice} ({categoria}) ...")
            try:
                risposta = _con_cache(
                    client, "prodotto_" + codice, URL_PRODOTTO.format(codice=codice), {"fields": campi}, "product"
                )
            except RuntimeError as errore:  # anche ErroreNonRiprovabile; per un prodotto non e' fatale
                print(f"  prodotto saltato: {errore}")
                continue
            scelti = scegli_prodotti([risposta.get("product", {})], categoria, 1, gia_presi)
            prodotti += scelti

    catalogo = componi_catalogo(prodotti, date.today().isoformat())
    PERCORSO_CATALOGO.parent.mkdir(parents=True, exist_ok=True)
    PERCORSO_CATALOGO.write_text(json.dumps(catalogo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Catalogo salvato in {PERCORSO_CATALOGO}: {len(prodotti)} prodotti")


if __name__ == "__main__":
    main()
