"""Controllo dei numeri della risposta (COM-06, spec § 5.12 punto 2).

Dopo il turno, i numeri del testo mostrato all'utente si confrontano con quelli che il modello
aveva davanti: prompt di sistema, messaggi dell'utente e risultati degli strumenti. Un numero
che non si trova in nessuna fonte fa aggiungere in coda alla risposta `AVVISO_NUMERI`.
I numeri scritti in lettere non si leggono (falso allarme accettato).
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


def _leggi(testo: str, unisci_migliaia: bool, togli_citazioni: bool = False) -> list[Decimal]:
    if togli_citazioni:
        testo = CITAZIONE.sub(" ", testo)
    testo = _ELENCHI.sub(" ", testo)
    if unisci_migliaia:
        testo = _MIGLIAIA.sub(lambda m: re.sub(r"\D", "", m.group()), testo)
    testo = _VIRGOLA_DECIMALE.sub(".", testo)
    return [Decimal(m) for m in _NUMERO.findall(testo)]


def numeri(testo: str) -> list[Decimal]:
    """I numeri della risposta, in ordine, con virgola decimale e separatori delle migliaia normalizzati.

    Le citazioni `[direttiva N, pag. P]` si ignorano: le controlla `scegli_fonti`."""
    return _leggi(testo, unisci_migliaia=True, togli_citazioni=True)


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


def testi_delle_fonti(messaggi: list[dict]) -> list[str]:
    """I contenuti di testo dei messaggi system, user e tool; mai quelli dell'assistente."""
    return [m["content"] for m in messaggi
            if m.get("role") in ("system", "user", "tool") and isinstance(m.get("content"), str)]
