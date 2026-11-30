"""Ingestion delle Linee guida CREA 2018: PDF -> pulizia -> chunk con metadati -> embedding -> ChromaDB.

Uso (dalla radice del repository):
    python -m rag.ingest --dry-run   # solo estrazione e chunking, stampa statistiche
    python -m rag.ingest             # costruisce l'indice solo se manca o e' incompleto (idempotente)
    python -m rag.ingest --reset     # ricostruisce l'indice da zero (es. dopo un cambio di modello)
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from . import config, vettori
from .direttive import DIRETTIVE, DOCUMENTO, direttiva_della_pagina, titolo_direttiva
from .tabelle import tabelle_pagina

DIMENSIONE_CHUNK = 900   # caratteri (obiettivo)
DIMENSIONE_MASSIMA = 1200
OVERLAP = 150
LUNGHEZZA_MIN_CHUNK = 80  # chunk piu' corti sono celle di tabella isolate: scartati
LUNGHEZZA_MAX_TITOLO = 150
DIMENSIONE_TITOLO_DIRETTIVA = 13.0  # i titoli dei capitoli sono in Calibri-Bold 13.9 pt
DIMENSIONE_PIE_PAGINA = 10.0        # numeri di pagina in Arial 9.1 pt
BATCH_EMBEDDING = 32
TENTATIVI_LOTTO = 3

# caratteri errati prodotti dal PDF (font simbolici usati al posto di cifre e punteggiatura)
SOSTITUZIONI = {"͘": ".", "ϰ": "4", "ϭ": "1", "Ͳ": "-", "­": "", " ": " "}


@dataclass
class Paragrafo:
    testo: str
    direttiva: int
    sezione: str
    pagina_pdf: int


@dataclass
class Chunk:
    testo: str
    direttiva: int
    sezione: str
    pagina_pdf: int
    indice: int = 0
    metadati: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"crea2018-d{self.direttiva:02d}-p{self.pagina_pdf:03d}-{self.indice:02d}"  # contratto: chunk_id stabile


# ---------------------------------------------------------------- pulizia

def pulisci(testo: str) -> str:
    for errato, giusto in SOSTITUZIONI.items():
        testo = testo.replace(errato, giusto)
    testo = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", testo)  # parole spezzate a fine riga
    testo = re.sub(r"(^|\n)\s*\$\s+", r"\1", testo)  # "$ tra i grassi...": richiamo di nota a inizio riga
    testo = re.sub(r"\s+", " ", testo)
    testo = re.sub(r"\s+([,.;:!?)])", r"\1", testo)
    testo = re.sub(r"(?<=\w)\$", "", testo)  # "Oli e Grassi$": segno di nota del PDF
    return testo.strip()


def normalizza_titolo(titolo: str) -> str:
    titolo = re.sub(r"\s+\d+\.?$", "", pulisci(titolo)).rstrip(" :")  # "... menopausa 1."
    titolo = re.sub(r"^(\d+)\s*\.\s*", r"\1. ", titolo)  # "1 .  Cereali" / "2.le" -> "1. Cereali" / "2. le"
    lettera_finale = re.search(r"\s([A-Z])$", titolo)    # "IL CASO BISFENOLO A": la "A" resta maiuscola
    lettere = [c for c in titolo if c.isalpha()]
    if lettere and sum(c.isupper() for c in lettere) / len(lettere) > 0.8:
        titolo = titolo[0] + titolo[1:].lower()  # MAIUSCOLO -> Maiuscola iniziale
        if lettera_finale:
            titolo = titolo[:-1] + lettera_finale.group(1)
    titolo = re.sub(r"^(\d+\. )(\w)", lambda m: m.group(1) + m.group(2).upper(), titolo)
    # parole spezzate a capo con uno spazio nel PDF: "de lla" -> "della", "ne gli" -> "negli"
    titolo = re.sub(r"\b(de|ne|su|da|co)\s+(ll[aeio]|gli)\b", r"\1\2", titolo, flags=re.IGNORECASE)
    return titolo


def _testo_span(span: dict) -> str:
    """I punti elenco usano font simbolici (Wingdings, Symbol): li convertiamo in '•'."""
    if span["text"].strip() and ("Wingdings" in span["font"] or "Symbol" in span["font"]):
        return "•"
    return span["text"]


def _riga_in_grassetto(spans: list[dict]) -> bool:
    utili = [s for s in spans if s["text"].strip()]
    return bool(utili) and all(s["flags"] & 16 or "Bold" in s["font"] for s in utili)


# Direttiva 10 ("Consigli speciali per..."): ogni fascia di popolazione (gravidanza, allattamento,
# menopausa, lattanti, bambini, adolescenti, anziani, sportivi) ha una propria sezione "Come comportarsi".
# Il titolo della fascia viene anteposto a queste sezioni generiche, altrimenti indistinguibili.
DIRETTIVE_CON_SOTTOCAPITOLI = {10}
SEZIONI_GENERICHE = {"come comportarsi"}


RE_TITOLO_INTERROTTO = re.compile(
    r"(\s(e|o|di|da|per|in|con|a|il|la|le|lo|gli|del|della|dei|delle|degli|al|alla|nelle|nei|su|tra|fra|che)"
    r"|,|^\d+\.?)\s*$", re.IGNORECASE)


def _titolo_interrotto(testo: str) -> bool:
    """Titolo che termina con una congiunzione, preposizione, virgola o solo con il numero: continua dopo."""
    return bool(RE_TITOLO_INTERROTTO.search(pulisci(testo)))


def _e_sottocapitolo_breve(titolo: str) -> bool:
    """Titolo di una sola parola, es. 'Allattamento', 'Menopausa', 'Lattanti'."""
    return bool(re.fullmatch(r"[A-ZÀ-Ü][a-zà-ü’']{3,}", titolo))


def _e_titolo_sezione(testo: str) -> bool:
    """Distingue un vero titolo dal testo in grassetto di tabelle e figure."""
    t = pulisci(testo)
    parole = [w for w in t.split() if any(c.isalpha() for c in w)]
    cifre = sum(c.isdigit() for c in t)
    return (10 <= len(t) <= LUNGHEZZA_MAX_TITOLO
            and "=" not in t
            and (t[0].isupper() or t[0].isdigit())
            and len(parole) >= 2
            and cifre <= len(t) * 0.15
            and not t.startswith(("Tabella", "Figura", "•", "Metodo ", "Alimento ")))


# ---------------------------------------------------------------- estrazione

def estrai_paragrafi(percorso_pdf=config.PERCORSO_PDF) -> list[Paragrafo]:
    """Legge il PDF e restituisce i paragrafi con direttiva, sezione e pagina."""
    documento = pymupdf.open(percorso_pdf)
    paragrafi: list[Paragrafo] = []
    memoria_tabelle: dict = {}  # intestazione dell'ultima tabella, per quelle che continuano
    sottocapitolo: str | None = None  # ultimo titolo in grassetto, se seguito subito da una sezione generica
    titolo_sospeso: list[str] = []    # righe di un titolo che continua nel blocco successivo
    for indice_pagina in range(documento.page_count):
        pagina_pdf = indice_pagina + 1
        direttiva = direttiva_della_pagina(pagina_pdf)
        if direttiva is None:
            continue
        if not paragrafi or paragrafi[-1].direttiva != direttiva:
            sezione = titolo_direttiva(direttiva)  # sezione iniziale = titolo del capitolo

        pagina = documento[indice_pagina]  # riferimento tenuto vivo: find_tables lo richiede
        tabelle, didascalie = tabelle_pagina(pagina, pagina_pdf, memoria_tabelle)
        da_emettere = list(tabelle)

        def emetti_tabella(tabella) -> None:
            if tabella in da_emettere:
                da_emettere.remove(tabella)
                if tabella.frasi:
                    # sezione = titolo della tabella; la prosa che segue resta nella sezione corrente
                    sezione_tabella = tabella.titolo if tabella.titolo != "Tabella" else sezione
                    paragrafi.append(Paragrafo(" ".join(tabella.frasi), direttiva, sezione_tabella, pagina_pdf))

        for blocco in pagina.get_text("dict")["blocks"]:
            righe_testo: list[str] = []
            titolo_in_corso: list[str] = titolo_sospeso[:]  # titolo iniziato nel blocco precedente
            titolo_sospeso.clear()

            def chiudi_titolo() -> None:
                nonlocal sezione, sottocapitolo
                if not titolo_in_corso:
                    return
                candidato = " ".join(titolo_in_corso)
                normalizzato = normalizza_titolo(candidato)
                if (direttiva in DIRETTIVE_CON_SOTTOCAPITOLI and sottocapitolo
                        and normalizzato.lower() in SEZIONI_GENERICHE):
                    # es. "Menopausa" seguito da "Come comportarsi" -> "Menopausa › Come comportarsi"
                    sezione = f"{sottocapitolo} › {normalizzato}"
                    sottocapitolo = None
                elif _e_titolo_sezione(candidato):
                    sezione = normalizzato
                    sottocapitolo = normalizzato
                else:  # grassetto troppo lungo o una parola sola: testo evidenziato, non un titolo
                    righe_testo.append(candidato)
                    # una parola sola ("Allattamento", "Menopausa") puo' essere un sottocapitolo
                    sottocapitolo = normalizzato if _e_sottocapitolo_breve(normalizzato) else None
                titolo_in_corso.clear()

            def chiudi_paragrafo() -> None:
                testo = pulisci("\n".join(righe_testo))
                # nessuna lunghezza minima qui: i blocchi corti sono celle di tabella o parole
                # di un paragrafo spezzato; il minimo vale sul chunk (LUNGHEZZA_MIN_CHUNK)
                if testo:
                    paragrafi.append(Paragrafo(testo, direttiva, sezione, pagina_pdf))
                righe_testo.clear()

            for riga in blocco.get("lines", []):
                spans = [s for s in riga["spans"]
                         if not (s["size"] < DIMENSIONE_PIE_PAGINA and s["text"].strip().isdigit())]
                testo_riga = "".join(_testo_span(s) for s in spans)
                if not testo_riga.strip():
                    continue
                centro = pymupdf.Rect(riga["bbox"]).tl + (pymupdf.Rect(riga["bbox"]).br - pymupdf.Rect(riga["bbox"]).tl) * 0.5
                if any(r.contains(centro) for r in didascalie):
                    continue  # didascalia: e' gia' il titolo delle righe della sua tabella
                tabella = next((t for t in tabelle if t.rect.contains(centro)), None)
                if tabella is not None:  # testo di tabella: il grassetto non diventa sezione
                    chiudi_titolo()
                    chiudi_paragrafo()
                    emetti_tabella(tabella)
                    continue
                if max(s["size"] for s in spans) > DIMENSIONE_TITOLO_DIRETTIVA:
                    continue  # titolo del capitolo: gia' noto da direttive.py
                if _riga_in_grassetto(spans):
                    if righe_testo:  # un titolo chiude il paragrafo precedente
                        chiudi_paragrafo()
                    titolo_in_corso.append(testo_riga)
                else:
                    chiudi_titolo()
                    righe_testo.append(testo_riga)
                    sottocapitolo = None  # testo normale: il titolo precedente non introduce piu' una sezione
            if titolo_in_corso and _titolo_interrotto(" ".join(titolo_in_corso)):
                # "Consumi fuori casa e" / "prodotti trasformati": il titolo continua nel blocco successivo
                titolo_sospeso.extend(titolo_in_corso)
                titolo_in_corso.clear()
            chiudi_titolo()
            chiudi_paragrafo()
        for tabella in list(da_emettere):  # tabelle senza testo riconosciuto nei blocchi
            emetti_tabella(tabella)
    return paragrafi


# ---------------------------------------------------------------- chunking

FINE_FRASE = re.compile(r"(?<=[.!?;])\s+(?=[A-ZÀ-Ü•\d])|\s+(?=•)")


def unisci(prima: str, dopo: str) -> str:
    """Concatena due pezzi ricomponendo parole spezzate e frasi divise su due blocchi."""
    prima, dopo = prima.strip(), dopo.strip()
    if not prima:
        return dopo
    if re.search(r"\w-$", prima) and dopo[:1].islower():
        return prima[:-1] + dopo                  # "ri-" + "schiano" -> "rischiano"
    return prima + " " + dopo


def _frasi_con_pagina(gruppo: list[Paragrafo]) -> list[tuple[str, int]]:
    """Unisce i paragrafi di una sezione e li divide in frasi, ognuna con la sua pagina."""
    testo, inizi = "", []  # inizi = (posizione nel testo, pagina) di ogni paragrafo
    for p in gruppo:
        prima = len(testo)
        testo = unisci(testo, p.testo)
        # posizione in cui inizia il nuovo paragrafo (tiene conto di spazi e trattini rimossi)
        inizi.append((max(0, prima - 1), p.pagina_pdf))

    def pagina_di(posizione: int) -> int:
        pagina = inizi[0][1]
        for inizio, pag in inizi:
            if inizio <= posizione:
                pagina = pag
        return pagina

    frasi, inizio = [], 0
    for separatore in FINE_FRASE.finditer(testo):
        frasi.append((testo[inizio:separatore.start()], pagina_di(inizio)))
        inizio = separatore.end()
    frasi.append((testo[inizio:], pagina_di(inizio)))
    # frasi lunghissime (tabelle senza punteggiatura) tagliate in modo netto
    risultato = []
    for frase, pagina in frasi:
        for i in range(0, len(frase), DIMENSIONE_MASSIMA):
            if frase[i:i + DIMENSIONE_MASSIMA].strip():
                risultato.append((frase[i:i + DIMENSIONE_MASSIMA].strip(), pagina))
    return risultato


def _raggruppa_per_sezione(paragrafi: list[Paragrafo]) -> list[list[Paragrafo]]:
    gruppi: list[list[Paragrafo]] = []
    for p in paragrafi:
        if gruppi and (gruppi[-1][-1].direttiva, gruppi[-1][-1].sezione) == (p.direttiva, p.sezione):
            gruppi[-1].append(p)
        else:
            gruppi.append([p])
    return gruppi


def crea_chunk(paragrafi: list[Paragrafo]) -> list[Chunk]:
    """Divide il testo in chunk di ~DIMENSIONE_CHUNK caratteri tagliando su fine frase.

    Un chunk non attraversa mai il confine tra due sezioni (e quindi tra due direttive),
    cosi' i metadati sono sempre esatti. Tra chunk consecutivi della stessa sezione
    si ripetono le ultime frasi (al massimo OVERLAP caratteri).
    """
    chunk: list[Chunk] = []
    for gruppo in _raggruppa_per_sezione(paragrafi):
        direttiva, sezione = gruppo[0].direttiva, gruppo[0].sezione
        frasi = _frasi_con_pagina(gruppo)
        attuali: list[tuple[str, int]] = []
        nuove = 0  # frasi non ancora presenti in un chunk precedente

        def chiudi() -> None:
            testo = " ".join(f for f, _ in attuali)
            if nuove and len(testo) >= LUNGHEZZA_MIN_CHUNK:
                chunk.append(Chunk(testo, direttiva, sezione, attuali[0][1]))

        for frase, pagina in frasi:
            lunghezza = sum(len(f) + 1 for f, _ in attuali)
            if attuali and nuove and lunghezza + len(frase) > DIMENSIONE_CHUNK:
                chiudi()
                # overlap: ultime frasi del chunk chiuso, al massimo OVERLAP caratteri
                coda: list[tuple[str, int]] = []
                for f in reversed(attuali):
                    if sum(len(x) for x, _ in coda) + len(f[0]) > OVERLAP:
                        break
                    coda.insert(0, f)
                attuali, nuove = coda, 0
            attuali.append((frase, pagina))
            nuove += 1
        chiudi()

    # indice progressivo per pagina -> id stabili e univoci
    contatori: Counter = Counter()
    for c in chunk:
        chiave = (c.direttiva, c.pagina_pdf)
        c.indice = contatori[chiave]
        contatori[chiave] += 1
        c.metadati = {
            "direttiva": c.direttiva,
            "titolo_direttiva": titolo_direttiva(c.direttiva),
            "sezione": c.sezione,
            "pagina": c.pagina_pdf,                 # pagina del file PDF (contratto)
            "pagina_stampata": c.pagina_pdf - 1,    # numero stampato sul documento
            "documento": DOCUMENTO,
        }
    return chunk


# ---------------------------------------------------------------- indicizzazione

def _carica_lotti(coll, chunk: list[Chunk]) -> None:
    """Calcola gli embedding e inserisce i chunk a lotti, con piu' tentativi per lotto."""
    for inizio in range(0, len(chunk), BATCH_EMBEDDING):
        lotto = chunk[inizio:inizio + BATCH_EMBEDDING]
        for tentativo in range(1, TENTATIVI_LOTTO + 1):
            try:
                vettori_lotto = vettori.embedding_documenti([c.testo for c in lotto])
                break
            except vettori.ErroreEmbedding as errore:
                if tentativo == TENTATIVI_LOTTO:
                    raise
                print(f"  lotto {inizio}: {errore} - nuovo tentativo {tentativo + 1}/{TENTATIVI_LOTTO}")
                time.sleep(5 * tentativo)
        coll.upsert(ids=[c.id for c in lotto], documents=[c.testo for c in lotto],
                    embeddings=vettori_lotto, metadatas=[c.metadati for c in lotto])
        print(f"  indicizzati {min(inizio + BATCH_EMBEDDING, len(chunk))}/{len(chunk)}")


FILE_PIPELINE = ("ingest.py", "tabelle.py", "direttive.py")


def impronta_sorgenti(percorso_pdf=config.PERCORSO_PDF) -> str:
    """SHA-256 del PDF e dei file che determinano i chunk: se non cambia, i chunk sono gli stessi."""
    h = hashlib.sha256(Path(percorso_pdf).read_bytes())
    for nome in FILE_PIPELINE:
        # fine riga normalizzati: lo stesso codice con CRLF (Windows) o LF (Docker) da' la stessa impronta
        h.update((Path(__file__).resolve().parent / nome).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def indice_aggiornato_rapido(client, impronta: str) -> bool:
    """Controllo senza estrarre il PDF: stesso modello, stessa impronta e numero di chunk registrato."""
    try:
        coll = client.get_collection(config.CHROMA_COLLECTION)
    except Exception:
        return False
    meta = coll.metadata or {}
    return (meta.get("modello") == config.EMBEDDING_MODEL and meta.get("impronta") == impronta
            and meta.get("n_chunk") == coll.count() and coll.count() > 0)


def stato_indice(client, chunk: list[Chunk], impronta: str | None = None) -> str:
    """Confronta l'indice di produzione con i chunk attesi, senza modificarlo.

    Restituisce:
      "assente"             collezione inesistente o vuota
      "modello_sconosciuto" collezione con dati ma senza il nome del modello (creata da versioni precedenti)
      "modello_diverso"     creata con un modello diverso da quello configurato
      "incompleto"          stesso modello, ma gli id non coincidono con quelli attesi
                            (ingestion interrotta, oppure PDF o chunking cambiati)
      "sorgenti_cambiate"   stesso modello, ma l'indice registra un'impronta delle sorgenti diversa:
                            PDF o codice della pipeline cambiati, anche se gli id coincidono
                            (es. cambiano solo testo o metadati di sezione)
      "aggiornato"          stesso modello e stessi id: non serve fare nulla
    """
    try:
        coll = client.get_collection(config.CHROMA_COLLECTION)
    except Exception:
        return "assente"
    if coll.count() == 0:
        return "assente"
    modello = (coll.metadata or {}).get("modello")
    if not modello:
        return "modello_sconosciuto"
    if modello != config.EMBEDDING_MODEL:
        return "modello_diverso"
    registrata = (coll.metadata or {}).get("impronta")
    if impronta and registrata and registrata != impronta:
        return "sorgenti_cambiate"
    # indici senza impronta (versioni precedenti): si confrontano gli id dei chunk
    presenti = set(coll.get(include=[])["ids"])
    return "aggiornato" if presenti == {c.id for c in chunk} else "incompleto"


def indicizza(chunk: list[Chunk], reset: bool, impronta: str | None = None) -> str:
    """Porta l'indice di produzione allo stato atteso; restituisce lo stato trovato.

    - indice aggiornato (stesso modello, stessi chunk): non fa nulla e non chiama LM Studio;
    - indice assente o incompleto con lo stesso modello: lo costruisce;
    - indice di un altro modello o di modello sconosciuto: si ferma, serve --reset esplicito;
    - reset: lo ricostruisce sempre.
    La costruzione avviene in una collezione temporanea che sostituisce quella esistente solo
    a costruzione completata: se l'ingestion fallisce, il vecchio indice resta intatto.
    """
    client = vettori.client_chroma()
    nome = config.CHROMA_COLLECTION
    stato = stato_indice(client, chunk, impronta)

    if not reset:
        if stato == "aggiornato":
            if impronta:  # registra l'impronta: ai prossimi avvii basta il controllo rapido
                coll = client.get_collection(nome)
                coll.modify(metadata={**_metadati_senza_spazio(coll), "impronta": impronta, "n_chunk": len(chunk)})
            print(f"Indice '{nome}' gia' aggiornato ({len(chunk)} chunk, modello {config.EMBEDDING_MODEL}): "
                  "nessuna operazione. Usare --reset per ricostruirlo.")
            return stato
        if stato == "modello_sconosciuto":
            sys.exit("ERRORE: l'indice esistente non indica con quale modello e' stato creato: "
                     "usare --reset per ricrearlo.")
        if stato == "modello_diverso":
            sys.exit(f"ERRORE: {vettori.modello_incoerente(client.get_collection(nome))}")
        print(f"Indice '{nome}' {stato}: costruzione in corso.")

    _ricostruisci(client, chunk, impronta)
    return stato


def _metadati_senza_spazio(coll) -> dict:
    # Chroma non accetta "hnsw:space" in modify(): la metrica resta quella fissata alla creazione
    return {k: v for k, v in (coll.metadata or {}).items() if not k.startswith("hnsw:")}


def _ricostruisci(client, chunk: list[Chunk], impronta: str | None = None) -> None:
    """Costruisce l'indice in una collezione temporanea e poi la sostituisce a quella di produzione."""
    nome = config.CHROMA_COLLECTION
    metadati = {"hnsw:space": "cosine", "modello": config.EMBEDDING_MODEL, "n_chunk": len(chunk)}
    if impronta:
        metadati["impronta"] = impronta
    temporanea = f"{nome}_in_costruzione"
    try:
        client.delete_collection(temporanea)  # residuo di un'ingestion interrotta
    except Exception:
        pass
    coll = client.create_collection(temporanea, metadata=metadati)
    try:
        _carica_lotti(coll, chunk)
    except BaseException:
        client.delete_collection(temporanea)
        print(f"Ingestion interrotta: l'indice esistente '{nome}' non e' stato modificato.")
        raise
    if coll.count() != len(chunk):
        client.delete_collection(temporanea)
        sys.exit(f"ERRORE: indicizzati {coll.count()} chunk su {len(chunk)}: indice esistente non modificato.")
    try:
        client.delete_collection(nome)
    except Exception:
        pass  # non esisteva
    coll.modify(name=nome)
    print(f"Collezione '{nome}' sostituita: {coll.count()} chunk, modello {config.EMBEDDING_MODEL}")


def stampa_statistiche(chunk: list[Chunk]) -> None:
    lunghezze = [len(c.testo) for c in chunk]
    print(f"{len(chunk)} chunk, lunghezza min/media/max: "
          f"{min(lunghezze)}/{sum(lunghezze) // len(lunghezze)}/{max(lunghezze)}")
    for numero in DIRETTIVE:
        sezioni = list(dict.fromkeys(c.sezione for c in chunk if c.direttiva == numero))
        print(f"  direttiva {numero:2d}: {sum(c.direttiva == numero for c in chunk):3d} chunk, "
              f"{len(sezioni)} sezioni")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reset", action="store_true",
                        help="ricostruisce l'indice anche se e' gia' aggiornato (necessario per cambiare modello)")
    parser.add_argument("--dry-run", action="store_true", help="non calcola embedding, mostra solo i chunk")
    args = parser.parse_args()

    if not config.PERCORSO_PDF.exists():
        sys.exit(f"PDF non trovato: {config.PERCORSO_PDF} (vedi README per il download)")
    impronta = impronta_sorgenti()
    if not args.dry_run and not args.reset:
        try:
            if indice_aggiornato_rapido(vettori.client_chroma(), impronta):
                print(f"Indice '{config.CHROMA_COLLECTION}' gia' aggiornato (stesse sorgenti, modello "
                      f"{config.EMBEDDING_MODEL}): nessuna operazione. Usare --reset per ricostruirlo.")
                return
        except Exception as errore:  # Chroma non raggiungibile: lo segnalera' indicizza()
            print(f"Controllo rapido non riuscito ({errore}): verifica completa.")
    chunk = crea_chunk(estrai_paragrafi())
    stampa_statistiche(chunk)
    if args.dry_run:
        return
    try:
        indicizza(chunk, reset=args.reset, impronta=impronta)
    except vettori.ErroreEmbedding as errore:
        sys.exit(f"ERRORE: {errore}\nAvvia LM Studio, carica il modello di embedding e avvia il server.")


if __name__ == "__main__":
    main()
