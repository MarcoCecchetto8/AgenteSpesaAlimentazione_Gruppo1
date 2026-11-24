"""Struttura del documento CREA 2018: direttive (capitoli) e relative pagine.

Il PDF non ha segnalibri, quindi gli intervalli di pagine sono ricavati a mano
dall'indice del documento. Le pagine sono quelle del FILE PDF (1 = prima pagina);
il numero stampato sul documento e' pagina_pdf - 1.
"""

from __future__ import annotations

FONTE = "Linee guida per una sana alimentazione - CREA, revisione 2018"
URL_FONTE = "https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf"

# numero -> (titolo, prima pagina PDF, ultima pagina PDF)
DIRETTIVE: dict[int, tuple[str, int, int]] = {
    0: ("Introduzione", 16, 18),
    1: ("Controlla il peso e mantieniti sempre attivo", 22, 37),
    2: ("Più frutta e verdura", 40, 50),
    3: ("Più cereali integrali e legumi", 52, 60),
    4: ("Bevi ogni giorno acqua in abbondanza", 62, 72),
    5: ("Grassi: scegli quali e limita la quantità", 76, 90),
    6: ("Zuccheri, dolci e bevande zuccherate: meno è meglio", 92, 100),
    7: ("Il sale? Meno è meglio", 102, 110),
    8: ("Bevande alcoliche: il meno possibile", 112, 122),
    9: ("Varia la tua alimentazione: come e perché", 126, 144),
    10: ("Consigli speciali per...", 146, 182),
    11: ("Attenti alle diete e all'uso degli integratori senza basi scientifiche", 184, 202),
    12: ("La sicurezza degli alimenti dipende anche da te", 204, 222),
    13: ("Sostenibilità delle diete: tutti possiamo contribuire", 224, 230),
}


def direttiva_della_pagina(pagina_pdf: int) -> int | None:
    """Restituisce il numero di direttiva a cui appartiene la pagina, None se esclusa."""
    for numero, (_, inizio, fine) in DIRETTIVE.items():
        if inizio <= pagina_pdf <= fine:
            return numero
    return None


def titolo_direttiva(numero: int) -> str:
    return DIRETTIVE[numero][0]


def direttiva_valida(numero: int) -> bool:
    return numero in DIRETTIVE
