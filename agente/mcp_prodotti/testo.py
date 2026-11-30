"""Normalizzazione del testo per la ricerca: minuscolo, senza accenti, spazi singoli."""
import unicodedata


def normalizza(testo: str) -> str:
    scomposto = unicodedata.normalize("NFD", testo.lower())
    senza_accenti = "".join(c for c in scomposto if not unicodedata.combining(c))
    return " ".join(senza_accenti.split())
