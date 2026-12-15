"""verifica_allergeni, passo 1: regole deterministiche, nessun modello (C-T03, C-T03a, C-T03b).

Il passo 2 (ricerca del tipo specifico negli ingredienti) arriva più avanti:
la terza colonna della TABELLA è già pronta per quello, qui non si usa.

Prima di dire «assente» (regola 4) c'è un controllo di coerenza: se il testo degli
ingredienti cita una parola di PAROLE_DI_CONTROLLO, l'esito è «non verificabile».
"""
import json
import re

from mcp_prodotti.catalogo import prodotto
from mcp_prodotti.errori import ErroreStrumento
from mcp_prodotti.testo import normalizza

# tag OFF -> (categoria in italiano, nomi che sono la categoria stessa).
# Come si decide «categoria» o «tipo specifico»: un nome in _CATEGORIE è la categoria
# (parole = None, verificato_come = nome della categoria); un nome in _SPECIFICI è un tipo
# più preciso (parole = lista, verificato_come = «<categoria> (categoria)»).
_CATEGORIE = {
    "en:nuts": ("frutta a guscio", ["frutta a guscio", "frutta secca a guscio"]),
    "en:peanuts": ("arachidi", ["arachidi", "arachide", "noccioline americane"]),
    "en:milk": ("latte", ["latte", "latticini", "latticino"]),
    "en:gluten": ("cereali contenenti glutine", ["glutine", "cereali contenenti glutine"]),
    "en:eggs": ("uova", ["uova", "uovo"]),
    "en:soybeans": ("soia", ["soia"]),
    "en:sesame-seeds": ("sesamo", ["sesamo", "semi di sesamo"]),
    "en:fish": ("pesce", ["pesce", "pesci"]),
    "en:crustaceans": ("crostacei", ["crostacei", "crostaceo"]),
    "en:molluscs": ("molluschi", ["molluschi", "mollusco"]),
    "en:celery": ("sedano", ["sedano"]),
    "en:mustard": ("senape", ["senape"]),
    "en:lupin": ("lupini", ["lupini", "lupino"]),
    "en:sulphur-dioxide-and-sulphites": (
        "anidride solforosa e solfiti",
        ["anidride solforosa", "solfiti", "solfito", "anidride solforosa e solfiti"]),
}

# tipi specifici: nome -> (tag, parole da cercare negli ingredienti al passo 2)
_SPECIFICI = {
    "nocciola": ("en:nuts", ["nocciola", "nocciole", "hazelnut", "hazelnuts"]),
    "nocciole": ("en:nuts", ["nocciola", "nocciole", "hazelnut", "hazelnuts"]),
    "mandorla": ("en:nuts", ["mandorla", "mandorle", "almond", "almonds"]),
    "mandorle": ("en:nuts", ["mandorla", "mandorle", "almond", "almonds"]),
    "pistacchio": ("en:nuts", ["pistacchio", "pistacchi", "pistachio", "pistachios"]),
    "pistacchi": ("en:nuts", ["pistacchio", "pistacchi", "pistachio", "pistachios"]),
    "anacardo": ("en:nuts", ["anacardo", "anacardi", "cashew", "cashews"]),
    "anacardi": ("en:nuts", ["anacardo", "anacardi", "cashew", "cashews"]),
    "noce": ("en:nuts", ["noce", "noci", "walnut", "walnuts"]),
    "noci": ("en:nuts", ["noce", "noci", "walnut", "walnuts"]),
    "grano": ("en:gluten", ["grano", "wheat"]),
    "frumento": ("en:gluten", ["frumento", "wheat"]),
    "orzo": ("en:gluten", ["orzo", "barley"]),
    "segale": ("en:gluten", ["segale", "rye"]),
    "farro": ("en:gluten", ["farro", "spelt"]),
    "avena": ("en:gluten", ["avena", "oat", "oats"]),
    "kamut": ("en:gluten", ["kamut"]),
}

# Controllo di coerenza (regola 4): prima di dire «assente» il testo degli ingredienti non deve
# nominare l'allergene. I tag di Open Food Facts a volte sono incompleti (es. «Può contenere
# tracce di soia» nel testo, ma traces_tags vuoto). Parole in italiano e in inglese.
# Volutamente NESSUNA eccezione («senza latte», «latte di cocco», «noce moscata» scattano
# lo stesso): l'errore possibile è un «non verificabile» in più, mai un falso «assente» (C-T03b).
PAROLE_DI_CONTROLLO = {
    "en:nuts": ["frutta a guscio", "frutta secca a guscio", "nocciola", "nocciole", "mandorla",
                "mandorle", "noce", "noci", "pistacchio", "pistacchi", "anacardo", "anacardi",
                "nuts", "hazelnut", "hazelnuts", "almond", "almonds", "walnut", "walnuts",
                "pistachio", "pistachios", "cashew", "cashews"],
    "en:peanuts": ["arachidi", "arachide", "noccioline americane", "peanut", "peanuts"],
    "en:milk": ["latte", "lattosio", "latticini", "latticino", "milk", "lactose", "whey"],
    "en:gluten": ["glutine", "cereali contenenti glutine", "grano", "frumento", "orzo", "segale",
                  "farro", "avena", "kamut", "gluten", "wheat", "barley", "rye", "spelt",
                  "oat", "oats"],
    "en:eggs": ["uova", "uovo", "egg", "eggs"],
    "en:soybeans": ["soia", "soy", "soya"],
    "en:sesame-seeds": ["sesamo", "semi di sesamo", "sesame"],
    "en:fish": ["pesce", "pesci", "fish"],
    "en:crustaceans": ["crostacei", "crostaceo", "crustaceans", "crustacean"],
    "en:molluscs": ["molluschi", "mollusco", "molluscs", "mollusc"],
    "en:celery": ["sedano", "celery"],
    "en:mustard": ["senape", "mustard"],
    "en:lupin": ["lupini", "lupino", "lupin", "lupine"],
    "en:sulphur-dioxide-and-sulphites": [
        "anidride solforosa e solfiti", "anidride solforosa", "solfiti", "solfito", "sulphites", "sulfites", "sulphite",
        "sulfite", "sulphur dioxide", "sulfur dioxide"],
}


# «Lattosio» non è un sinonimo di latte: Open Food Facts registra il latte (allergia), non il
# lattosio (intolleranza). Si verifica sul latte, ma se il latte è dichiarato «senza lattosio»
# l'esito è «non verificabile»: non si sa se lo sono anche gli altri ingredienti (C-T03b).
# «delattosato» non c'è di proposito: non garantisce l'assenza di lattosio.
LATTOSIO = "lattosio"
SENZA_LATTOSIO = ["senza lattosio", "privo di lattosio", "priva di lattosio",
                  "lactose free", "lactose-free", "sans lactose"]
VERIFICATO_COME_LATTOSIO = "latte (il lattosio viene dal latte)"
MOTIVO_SENZA_LATTOSIO = ("il latte è indicato come senza lattosio, "
                         "ma i dati non dicono se lo sono anche gli altri ingredienti")


def _costruisci_tabella() -> dict:
    """Chiave = nome già normalizzato; valore = (tag, categoria, parole passo 2 o None)."""
    tabella = {}
    for tag, (categoria, nomi) in _CATEGORIE.items():
        for nome in nomi:
            tabella[normalizza(nome)] = (tag, categoria, None)
    for nome, (tag, parole) in _SPECIFICI.items():
        tabella[normalizza(nome)] = (tag, _CATEGORIE[tag][0], parole)
    tabella[normalizza(LATTOSIO)] = ("en:milk", "latte", None)
    return tabella


TABELLA = _costruisci_tabella()


def _ha_dati_sugli_allergeni(record: dict) -> bool:
    """Regola 4: ingredienti presenti E campo allergens_tags presente (anche vuoto, ma leggibile)."""
    ha_ingredienti = bool((record.get("ingredients_text_it") or "").strip()
                          or (record.get("ingredients_text") or "").strip())
    return ha_ingredienti and _tags(record, "allergens_tags") is not None


def _tags(record: dict, campo: str) -> list | None:
    """Lista dei tag, oppure None se il campo manca o non è leggibile come lista JSON.
    Mai eccezioni: un valore illeggibile vale «nessun dato» (C-T03b)."""
    try:
        valore = json.loads(record.get(campo))
    except (TypeError, ValueError):
        return None
    return valore if isinstance(valore, list) else None


def _parola_in_testo(parole: list[str], testo: str) -> str | None:
    """Prima parola della lista presente nel testo (già normalizzato) come parola intera
    («coconut» non è «nut»), oppure None."""
    for parola in parole:
        if re.search(r"\b" + re.escape(normalizza(parola)) + r"\b", testo):
            return parola
    return None


def _parola_negli_ingredienti(record: dict, tag: str) -> tuple[str, str] | None:
    """Prima parola di controllo del tag trovata negli ingredienti: (campo, parola), o None.
    Cerca prima nel testo italiano, poi nell'altro."""
    for campo in ("ingredients_text_it", "ingredients_text"):
        parola = _parola_in_testo(PAROLE_DI_CONTROLLO[tag], normalizza(record.get(campo) or ""))
        if parola is not None:
            return campo, parola
    return None


def _campo_senza_lattosio(record: dict) -> str | None:
    """Primo campo tra nome e ingredienti che dichiara «senza lattosio», o None."""
    for campo in ("nome", "ingredients_text_it", "ingredients_text"):
        if _parola_in_testo(SENZA_LATTOSIO, normalizza(record.get(campo) or "")) is not None:
            return campo
    return None


def _verifica_uno(record: dict, richiesto: str, voce_tabella) -> dict:
    voce = {"richiesto": richiesto, "tag": None, "verificato_come": None,
            "esito": None, "campo": None}
    if voce_tabella is None:  # regola 1
        voce["esito"] = "non verificabile"
        voce["motivo"] = "allergene non riconosciuto, perché non è tra i 14 allergeni che Open Food Facts registra"
        return voce
    tag, categoria, parole = voce_tabella
    voce["tag"] = tag
    # parole è None solo per i nomi che coincidono con la categoria
    voce["verificato_come"] = categoria if parole is None else f"{categoria} (categoria)"
    lattosio = normalizza(richiesto) == LATTOSIO
    if lattosio:
        voce["verificato_come"] = VERIFICATO_COME_LATTOSIO
    if tag in (_tags(record, "allergens_tags") or []):  # regola 2
        voce["esito"], voce["campo"] = "presente", "allergens_tags"
        campo_senza = _campo_senza_lattosio(record) if lattosio else None
        if campo_senza is not None:  # latte «senza lattosio»: per il lattosio è incerto
            voce["esito"], voce["campo"] = "non verificabile", campo_senza
            voce["motivo"] = MOTIVO_SENZA_LATTOSIO
    elif tag in (_tags(record, "traces_tags") or []):  # regola 3
        voce["esito"], voce["campo"] = "tracce", "traces_tags"
    elif _ha_dati_sugli_allergeni(record):  # regola 4
        trovata = _parola_negli_ingredienti(record, tag)
        if trovata is None:
            voce["esito"], voce["campo"] = "assente", "allergens_tags"
        else:  # controllo di coerenza: i tag dicono «assente», il testo no
            voce["esito"], voce["campo"] = "non verificabile", trovata[0]
            voce["motivo"] = (f"dati incoerenti, perché Open Food Facts non registra {categoria} "
                              f"ma gli ingredienti citano «{trovata[1]}»")
    else:  # regola 5: mai «assente» senza dati (C-T03b)
        voce["esito"] = "non verificabile"
        voce["motivo"] = "dati sugli allergeni non disponibili"
    return voce


# Frase scritta dal codice per ogni voce: il modello la riporta senza cambiarne il senso.
# Prudente sì, rassicurante mai. Il motivo segue un «:», perciò non ne contiene.
SPIEGAZIONI = {
    "presente": ("Dichiarato tra gli allergeni del prodotto: da evitare se è un tuo allergene "
                 "o una tua intolleranza."),
    "tracce": ("Indicato come possibili tracce (può contenere): per chi è allergico è un rischio; "
               "se non sai se le tolleri, chiedi a un medico o a un esperto ed evitalo finché non lo sai."),
    "assente": ("Non risulta dai dati di Open Food Facts, inseriti da volontari: "
                "controlla l'etichetta prima di mangiarlo."),
}
SPIEGAZIONE_NON_VERIFICABILE = ("Non è possibile verificarlo: {motivo}. "
                                "Consideralo incerto: controlla l'etichetta e, nel dubbio, evitalo.")


def spiegazione(voce: dict) -> str:
    """Dipende solo dall'esito e, per «non verificabile», dal motivo."""
    if voce["esito"] == "non verificabile":
        return SPIEGAZIONE_NON_VERIFICABILE.format(motivo=voce["motivo"])
    return SPIEGAZIONI[voce["esito"]]


def verifica_su_prodotto(record: dict, allergeni: list[str]) -> list[dict]:
    """Una voce per allergene, nell'ordine di prima comparsa, senza doppioni."""
    voci, visti = [], set()
    for richiesto in allergeni:
        chiave = normalizza(richiesto)
        if chiave in visti:
            continue
        visti.add(chiave)
        voce = _verifica_uno(record, richiesto, TABELLA.get(chiave))
        voce["spiegazione"] = spiegazione(voce)
        voci.append(voce)
    return voci


def verifica_allergeni(conn, codice_a_barre: str, allergeni: list[str]) -> dict:
    if not isinstance(allergeni, list):
        raise ErroreStrumento("parametri_non_validi", "Gli allergeni devono essere un elenco di testi.")
    if not allergeni:
        raise ErroreStrumento("parametri_non_validi", "Indica almeno un allergene da verificare.")
    for a in allergeni:
        if not isinstance(a, str) or not a.strip():
            raise ErroreStrumento("parametri_non_validi",
                                  "Ogni allergene deve essere un testo non vuoto.")
    record = prodotto(conn, codice_a_barre)
    if record is None:
        raise ErroreStrumento("prodotto_non_trovato",
                              f"Nessun prodotto con codice a barre {codice_a_barre}.")
    return {"esito": "ok", "codice_a_barre": record["codice_a_barre"], "nome": record["nome"],
            "marca": record["marca"], "allergeni": verifica_su_prodotto(record, allergeni)}
