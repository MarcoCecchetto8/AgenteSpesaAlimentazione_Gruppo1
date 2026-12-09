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

Scrive anche `data/off/allergeni_off.json`, il dizionario dei 14 allergeni UE (spec § 6.4).

Uso (dalla cartella agente/):
    python -m script.scarica_catalogo                       (catalogo + dizionario)
    python -m script.scarica_catalogo --solo-tassonomia     (solo il dizionario)
"""

import json
import sys
import time
from datetime import date
from pathlib import Path
from typing import Callable

import httpx

URL_RICERCA = "https://world.openfoodfacts.org/api/v2/search"
URL_PRODOTTO = "https://world.openfoodfacts.org/api/v2/product/{codice}"
URL_TASSONOMIA = "https://static.openfoodfacts.org/data/taxonomies/allergens.json"
USER_AGENT = "AssistenteCulinario/0.1 (+https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1)"
PAUSA_SECONDI = 8  # almeno 6 s per il limite di 10 ricerche/minuto; 8 per margine
TIMEOUT_SECONDI = 30
MAX_TENTATIVI = 8

CARTELLA_SCRIPT = Path(__file__).resolve().parent
# Risposte grezze, escluse da git. La chiave della cache non include page_size:
# dopo aver cambiato le quote in CATEGORIE, cancellare questa cartella per riscaricare.
CARTELLA_CACHE = CARTELLA_SCRIPT / "cache_off"
PERCORSO_CATALOGO = CARTELLA_SCRIPT.parent.parent / "data" / "off" / "catalogo.json"
PERCORSO_TASSONOMIA = CARTELLA_SCRIPT.parent.parent / "data" / "off" / "allergeni_off.json"

# I 14 allergeni UE (stessi tag della tabella di mcp_prodotti/allergeni.py, c'e' un test)
TAG_ALLERGENI_UE = (
    "en:nuts", "en:peanuts", "en:milk", "en:gluten", "en:eggs", "en:soybeans", "en:sesame-seeds",
    "en:fish", "en:crustaceans", "en:molluscs", "en:celery", "en:mustard", "en:lupin",
    "en:sulphur-dioxide-and-sulphites",
)

# (categoria nel catalogo, tag della categoria su OFF, numero di prodotti)
CATEGORIE: list[tuple[str, str, int]] = [
    ("biscotti", "en:biscuits", 25),
    ("cereali", "en:breakfast-cereals", 25),
    ("yogurt", "en:yogurts", 25),
    ("bevande", "en:fruit-juices", 13),
    ("bevande", "en:sodas", 12),
]

# Codici a barre di riserva, per categoria: si usano SOLO se la ricerca di OFF non risponde
# (503 ripetuti); ogni prodotto si scarica allora uno a uno con l'endpoint del prodotto.
# I codici vengono dal catalogo del ruolo Documenti e retrieval (branch `catalogo-off`,
# `retrieval/data/catalogo.db`): riusiamo SOLO l'elenco dei codici, i dati si riscaricano grezzi.
CODICI_DI_RISERVA: dict[str, list[str]] = {
    "biscotti": [
        "3023470001015", "3270190127871", "3560070439881", "3560071455279",
        "7622210100917", "7622300336738", "8000500267103", "8000500269169",
        "8000500310427", "8000500391228", "8013355999143", "80418085",
        "8076809517706", "8076809573252", "8410376040425", "8410376047578",
    ],
    "cereali": [
        "20003166", "3159470000120", "3159470001424", "3159470005071",
        "3168930010265", "3168930010869", "3168930010906", "3229820129488",
        "3560070614202", "3560071407773", "4056489296805", "4056489300786",
        "5010477348357", "5010477348630", "5010477348678", "5900617002983",
    ],
    "yogurt": [
        "3033490004743", "3273227581028", "4056489216216", "4056489216223",
        "4056489216230", "4056489258346", "4056489258353", "4056489467953",
        "4061462615481", "5200106871183", "5201054017111", "5201054017128",
        "5201054017135", "5201054017616", "8007735005203", "8034066309120",
    ],
    "bevande": [
        "20019907", "3502110003201", "3560070478637", "3560070820542",
        "3560070820597", "3560070823246", "4056489028109", "4056489791799",
        "5449000000439", "5449000000996", "5449000054227", "5449000131805",
        "5449000131836", "5449000133328", "5449000214799", "5449000214911",
    ],
}

# Prodotti con dati rotti che il controllo di coerenza di allergeni.py non puo' intercettare:
# non entrano nel catalogo da nessuna via (ricerca, codici di riserva, prodotti per i test).
# codice a barre -> motivo
ESCLUSI: dict[str, str] = {
    "8017596079480": "Yogurt greco bianco: testo degli ingredienti illeggibile (OCR) "
                     "e nessun allergene registrato; darebbe «latte assente»",
}

# (codice a barre, categoria): prodotti scelti a mano per i casi di prova, dopo l'ispezione
# del catalogo del 2026-12-01. Garantiscono che i casi restino nel catalogo anche se
# le ricerche di OFF cambiano; quelli gia' presi dalle ricerche non costano richieste.
PRODOTTI_PER_I_TEST: list[tuple[str, str]] = [
    # allergeni presenti, frutta a guscio con nocciole nel testo italiano
    ("8000500310427", "biscotti"),  # Nutella B-ready
    ("8076809573252", "biscotti"),  # Baiocchi
    # frutta a guscio con mandorle (passo 2 del § 7.2 della specifica)
    ("8076809584746", "biscotti"),  # Gran Cereale Mandorla Salata: mandorle vere
    ("7311070346916", "biscotti"),  # Pågen Gifflar: mandorle, nessuna nocciola
    ("4056489892441", "biscotti"),  # Fior d'Avena: mandorle solo in «può contenere»
    # sole tracce: latte solo in traces_tags
    ("7622300336738", "biscotti"),  # Oreo Original
    # senza dati sugli allergeni (regola 5): nessun testo degli ingredienti
    ("8410376058260", "biscotti"),  # Gullón Biscotti al cioccolato
    ("4056489905783", "yogurt"),    # Milbona Yogurt Greco
    # dati incoerenti (controllo di coerenza della regola 4)
    ("5900617002983", "cereali"),   # Granola: «may contain milk» senza en:milk
    ("5411188139942", "yogurt"),    # Alpro Dessert: «può contenere soia, frutta a guscio»
    # Nutri-Score da a a e nella stessa categoria
    ("20003166", "cereali"),        # a - Fiocchi d'avena
    ("3560070792368", "cereali"),   # b - Croccante Semplici
    ("3159470001424", "cereali"),   # c - All-Bran
    ("8410188012092", "cereali"),   # d - Corn Flakes
    ("3159470005071", "cereali"),   # e - Extra Pépites Chocolat Noisette
    # nomi simili, piu' di 5 corrispondenze per «coca cola» (TC-06)
    ("5449000000439", "bevande"), ("5449000000996", "bevande"), ("5449000054227", "bevande"),
    ("5449000131805", "bevande"), ("5449000131836", "bevande"), ("5449000133328", "bevande"),
    ("5449000214799", "bevande"), ("5449000214911", "bevande"),
    # bevanda (valori per 100 ml) con un allergene: solfiti
    ("20019907", "bevande"),        # Succo di limone
    # lattosio: latte dichiarato senza lattosio (spec breve § 5.3)
    ("8034066309120", "yogurt"),    # Fiocchi di Latte Milk Pro
    ("4056489258353", "yogurt"),    # yogurt «lactose-free» solo nel testo inglese
]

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


def scegli_prodotti(
    grezzi: list[dict], categoria: str, quanti: int, gia_presi: set[str],
    controllo: Callable[[dict], bool] | None = None,
) -> list[dict]:
    """Riduce i prodotti in ordine, saltando scarti, doppioni ed ESCLUSI, fino a `quanti`.

    Se c'e' `controllo`, tiene solo i prodotti ridotti per cui restituisce True.
    """
    scelti = []
    for grezzo in grezzi:
        if len(scelti) >= quanti:
            break
        prodotto = riduci_prodotto(grezzo, categoria)
        if prodotto is None or prodotto["code"] in gia_presi or prodotto["code"] in ESCLUSI:
            continue
        if controllo is not None and not controllo(prodotto):
            continue
        scelti.append(prodotto)
        gia_presi.add(prodotto["code"])
    return scelti


def _testo_ingredienti(prodotto: dict) -> str:
    """Testo degli ingredienti (italiano e originale), unito; vuoto se mancano."""
    return " ".join(
        str(prodotto.get(campo) or "") for campo in ("ingredients_text_it", "ingredients_text")
    )


def senza_ingredienti_con_valori(prodotto: dict) -> bool:
    """True se non c'e' alcun testo degli ingredienti ma le cinque voci nutrizionali ci sono."""
    if _testo_ingredienti(prodotto).strip():
        return False
    nutrimenti = prodotto.get("nutriments") or {}
    return all(
        isinstance(nutrimenti.get(chiave), (int, float)) and not isinstance(nutrimenti.get(chiave), bool)
        for chiave in CHIAVI_NUTRIMENTI
    )


def con_mandorle(prodotto: dict) -> bool:
    """True se il testo degli ingredienti nomina le mandorle (italiano o inglese)."""
    testo = _testo_ingredienti(prodotto).lower()
    return "mandorl" in testo or "almond" in testo


# Ricerche mirate: 5 prodotti in piu' per i casi di prova che i prodotti piu' scansionati
# non coprono (spec § 6.1). (nome, categoria, tag OFF, filtri in piu', quanti, controllo)
# `ingredients_tags` non e' documentato esplicitamente da OFF come filtro di ricerca:
# a garantire il risultato e' il controllo sul testo degli ingredienti.
_STATI_SENZA_DATI = {"states_tags": "en:ingredients-to-be-completed,en:nutrition-facts-completed"}
RICERCHE_MIRATE: list[tuple[str, str, str, dict, int, Callable[[dict], bool]]] = [
    ("senza_dati_biscotti", "biscotti", "en:biscuits", _STATI_SENZA_DATI, 1, senza_ingredienti_con_valori),
    ("senza_dati_yogurt", "yogurt", "en:yogurts", _STATI_SENZA_DATI, 1, senza_ingredienti_con_valori),
    ("mandorle_biscotti", "biscotti", "en:biscuits", {"ingredients_tags": "en:almond"}, 3, con_mandorle),
]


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


def riduci_tassonomia(grezza: dict, acquisito_il: str) -> dict:
    """Dalla tassonomia di OFF tiene i 14 tag UE con i nomi nelle varie lingue."""
    allergeni = {}
    for tag in TAG_ALLERGENI_UE:
        nomi = (grezza.get(tag) or {}).get("name")
        if isinstance(nomi, dict):
            allergeni[tag] = {lingua: nome for lingua, nome in nomi.items() if isinstance(nome, str)}
    return {
        "fonte": "Open Food Facts — tassonomia degli allergeni, " + URL_TASSONOMIA,
        "licenza": "Non dichiarata esplicitamente da Open Food Facts per le tassonomie; "
                   "il database e' ODbL 1.0, il repository openfoodfacts-server che contiene "
                   "le tassonomie e' AGPL-3.0",
        "acquisito_il": acquisito_il,
        "script": "agente/script/scarica_catalogo.py",
        "allergeni": allergeni,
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


def _prodotto_singolo(client: httpx.Client, codice: str, categoria: str, gia_presi: set[str]) -> list[dict]:
    """Scarica un prodotto con l'endpoint del prodotto. Se fallisce lo salta (lista vuota)."""
    if codice in gia_presi or codice in ESCLUSI:  # niente rete per un prodotto gia' preso o escluso
        return []
    print(f"Scarico il prodotto {codice} ({categoria}) ...")
    try:
        risposta = _con_cache(
            client, "prodotto_" + codice, URL_PRODOTTO.format(codice=codice),
            {"fields": ",".join(CAMPI_OFF)}, "product",
        )
    except RuntimeError as errore:  # anche ErroreNonRiprovabile; per un prodotto non e' fatale
        print(f"  prodotto saltato: {errore}")
        return []
    return scegli_prodotti([risposta["product"]], categoria, 1, gia_presi)


def prodotti_della_categoria(
    client: httpx.Client, categoria: str, tag: str, quanti: int, gia_presi: set[str]
) -> list[dict]:
    """Prodotti di una categoria: dalla ricerca di OFF; se la ricerca fallisce,
    uno a uno dai CODICI_DI_RISERVA (se la categoria ne ha, altrimenti l'errore sale)."""
    parametri = {
        "categories_tags": tag,
        "countries_tags": "en:italy",
        "fields": ",".join(CAMPI_OFF),
        "page_size": quanti * 2,  # ne chiediamo di piu': alcuni verranno scartati
        "sort_by": "unique_scans_n",
    }
    try:
        risposta = _con_cache(client, "ricerca_" + tag, URL_RICERCA, parametri, "products")
    except RuntimeError as errore:  # anche ErroreNonRiprovabile
        if categoria not in CODICI_DI_RISERVA:
            raise
        print(f"  ricerca fallita ({errore}): uso i codici di riserva di '{categoria}'")
        scelti: list[dict] = []
        for codice in CODICI_DI_RISERVA[categoria]:
            if len(scelti) >= quanti:
                break
            if codice not in gia_presi:
                scelti += _prodotto_singolo(client, codice, categoria, gia_presi)
        return scelti
    return scegli_prodotti(risposta["products"], categoria, quanti, gia_presi)


# Pagina piu' grande per le ricerche mirate: il controllo scarta molti candidati
PAGE_SIZE_MIRATE = 20


def prodotti_mirati(
    client: httpx.Client, nome: str, categoria: str, tag: str, filtri: dict,
    quanti: int, controllo: Callable[[dict], bool], gia_presi: set[str],
) -> list[dict]:
    """Ricerca mirata: come la ricerca per categoria, con `filtri` in piu' e un controllo
    sui prodotti. Non e' mai fatale: se fallisce restituisce lista vuota."""
    parametri = {
        "categories_tags": tag,
        "countries_tags": "en:italy",
        "fields": ",".join(CAMPI_OFF),
        "page_size": PAGE_SIZE_MIRATE,
        "sort_by": "unique_scans_n",
        **filtri,
    }
    try:
        # nome di cache proprio: diverso da "ricerca_" + tag della ricerca per categoria
        risposta = _con_cache(client, "ricerca_" + nome, URL_RICERCA, parametri, "products")
    except RuntimeError as errore:  # anche ErroreNonRiprovabile
        print(f"  ricerca mirata '{nome}' fallita: {errore}")
        return []
    scelti = scegli_prodotti(risposta["products"], categoria, quanti, gia_presi, controllo)
    if len(scelti) < quanti:
        print(f"  ricerca mirata '{nome}': trovati {len(scelti)} prodotti su {quanti}")
    return scelti


def scarica_tassonomia(client: httpx.Client) -> dict:
    """Scarica (o legge dalla cache) la tassonomia degli allergeni e la salva ridotta."""
    print("Scarico la tassonomia degli allergeni ...")
    grezza = _con_cache(client, "tassonomia_allergeni", URL_TASSONOMIA, {}, "en:nuts")
    tassonomia = riduci_tassonomia(grezza, date.today().isoformat())
    PERCORSO_TASSONOMIA.parent.mkdir(parents=True, exist_ok=True)
    PERCORSO_TASSONOMIA.write_text(json.dumps(tassonomia, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Dizionario salvato in {PERCORSO_TASSONOMIA}: {len(tassonomia['allergeni'])} allergeni")
    return tassonomia


def solo_tassonomia() -> None:
    with httpx.Client(headers={"User-Agent": USER_AGENT}) as client:
        scarica_tassonomia(client)


def main() -> None:
    prodotti: list[dict] = []
    gia_presi: set[str] = set()
    with httpx.Client(headers={"User-Agent": USER_AGENT}) as client:
        for categoria, tag, quanti in CATEGORIE:
            print(f"Scarico {tag} -> {categoria} ...")
            scelti = prodotti_della_categoria(client, categoria, tag, quanti, gia_presi)
            print(f"  {len(scelti)} prodotti")
            prodotti += scelti

        for nome, categoria, tag, filtri, quanti, controllo in RICERCHE_MIRATE:
            print(f"Ricerca mirata {nome} ...")
            prodotti += prodotti_mirati(client, nome, categoria, tag, filtri, quanti, controllo, gia_presi)

        for codice, categoria in PRODOTTI_PER_I_TEST:
            prodotti += _prodotto_singolo(client, codice, categoria, gia_presi)

    catalogo = componi_catalogo(prodotti, date.today().isoformat())
    PERCORSO_CATALOGO.parent.mkdir(parents=True, exist_ok=True)
    PERCORSO_CATALOGO.write_text(json.dumps(catalogo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Catalogo salvato in {PERCORSO_CATALOGO}: {len(prodotti)} prodotti")

    solo_tassonomia()


# Con --solo-tassonomia si riscarica solo il dizionario, senza toccare il catalogo
if __name__ == "__main__":
    if "--solo-tassonomia" in sys.argv:
        solo_tassonomia()
    else:
        main()
