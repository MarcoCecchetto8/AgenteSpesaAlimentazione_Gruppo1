"""Controllo dei numeri della risposta (COM-06, spec § 5.12 punto 2 e § 5.13).

Dopo il turno, i numeri del testo mostrato all'utente si confrontano con quelli che il modello
aveva davanti: prompt di sistema, messaggi dell'utente, risultati degli strumenti e risposte dei
turni precedenti senza avviso (mai la risposta del turno in corso). Un numero che non si trova
in nessuna fonte fa aggiungere in coda alla risposta `AVVISO_NUMERI`.
Nella risposta si ignorano le unità di riferimento («per 100 g», «/100 ml»). Nelle fonti si leggono
anche i numeri scritti in lettere più comuni («venti», «mezz'ora»); nella risposta no.
Le citazioni `[direttiva N, pag. P]` si ignorano solo nella risposta; nelle fonti i loro numeri contano.
"""
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

from agente.fonti import CITAZIONE

AVVISO_NUMERI = "\n\n⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali."

_ELENCHI = re.compile(r"^[ \t]*\d+[.)]\s", re.MULTILINE)
# Migliaia con punto, spazio o spazio unificato; non dentro altri numeri (0.125, 376.666...).
_MIGLIAIA = re.compile(r"(?<![\d.,])[1-9]\d{0,2}(?:[ .  ]\d{3})+(?!\d|,\d)")
_VIRGOLA_DECIMALE = re.compile(r"(?<=\d),(?=\d)")
_NUMERO = re.compile(r"\d+(?:\.\d+)?")
# «per 100 g», «ogni 100 ml», «g/100 g»: è l'unità dei valori del catalogo, non un dato.
_UNITA_RIFERIMENTO = re.compile(r"(?:\b(?:per|ogni)\s+|/\s*)100\s*(?:g|grammi|ml|millilitri)\b", re.IGNORECASE)
_IN_LETTERE = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9,
               "dieci": 10, "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50,
               "sessanta": 60, "novanta": 90, "cento": 100, "mezz'ora": 30, "un'ora": 60}
_RE_IN_LETTERE = re.compile(r"\b(?:" + "|".join(_IN_LETTERE).replace("'", "['’]") + r")\b", re.IGNORECASE)


def _leggi(testo: str, unisci_migliaia: bool, e_risposta: bool = False) -> list[Decimal]:
    if e_risposta:
        testo = _UNITA_RIFERIMENTO.sub(" ", CITAZIONE.sub(" ", testo))
    else:  # fonti: i numeri in lettere diventano cifre
        testo = _RE_IN_LETTERE.sub(lambda m: f" {_IN_LETTERE[m.group().replace('’', chr(39)).lower()]} ", testo)
    testo = _ELENCHI.sub(" ", testo)
    if unisci_migliaia:
        testo = _MIGLIAIA.sub(lambda m: re.sub(r"\D", "", m.group()), testo)
    testo = _VIRGOLA_DECIMALE.sub(".", testo)
    return [Decimal(m) for m in _NUMERO.findall(testo)]


def numeri(testo: str) -> list[Decimal]:
    """I numeri della risposta, in ordine, con virgola decimale e separatori delle migliaia normalizzati.

    Si ignorano le citazioni `[direttiva N, pag. P]` (le controlla `scegli_fonti`) e le unità di riferimento."""
    return _leggi(testo, unisci_migliaia=True, e_risposta=True)


def _sostenuto(n: Decimal, fonti: set[Decimal]) -> bool:
    """`n` vale se una fonte, arrotondata ai decimali di `n` (mezzo in su), è uguale a `n`."""
    passo = Decimal(1).scaleb(n.as_tuple().exponent)
    for f in fonti:
        try:
            with localcontext() as ctx:
                ctx.rounding = ROUND_HALF_UP
                if f.quantize(passo) == n:
                    return True
        except InvalidOperation:  # valori enormi: non uguali
            continue
    return False


def numeri_senza_fonte(risposta: str, fonti: list[str]) -> list[Decimal]:
    """I numeri della risposta che non compaiono (nemmeno arrotondati) in nessuna delle fonti."""
    # Le fonti si leggono con e senza unione delle migliaia: «1.125» nei JSON e «125 250» nelle tabelle
    # sono numeri separati, non migliaia; la risposta invece si legge una sola volta, con l'unione.
    # Le citazioni si tolgono solo dalla risposta: i numeri di direttiva e pagina dei risultati restano
    # fonti valide, anche se il modello li cita in un formato che `CITAZIONE` non riconosce.
    dalle_fonti = {n for testo in fonti for unisci in (True, False) for n in _leggi(testo, unisci)}
    return [n for n in numeri(risposta) if not _sostenuto(n, dalle_fonti)]


def testi_delle_fonti(messaggi: list[dict], chiusura: str = "") -> list[str]:
    """I testi che possono sostenere un numero: system, user, tool e le risposte dei turni precedenti.

    Le risposte dell'assistente contano solo se vengono prima dell'ultima domanda dell'utente
    (cioè sono di turni precedenti) e non contengono l'avviso. `chiusura` è il messaggio `user`
    aggiunto dal grafo a fine turno: non è una domanda."""
    domande = [i for i, m in enumerate(messaggi) if m.get("role") == "user" and m.get("content") != chiusura]
    ultima = domande[-1] if domande else -1
    avviso = AVVISO_NUMERI.strip()
    return [m["content"] for i, m in enumerate(messaggi)
            if isinstance(m.get("content"), str)
            and (m.get("role") in ("system", "user", "tool")
                 or (m.get("role") == "assistant" and i < ultima and avviso not in m["content"]))]
