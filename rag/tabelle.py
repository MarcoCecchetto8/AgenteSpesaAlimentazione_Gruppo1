"""Riconoscimento delle tabelle del PDF e conversione delle righe in testo "colonna: valore".

Usa page.find_tables() di PyMuPDF. Per ogni tabella:
- il testo di ogni cella e' ricostruito dalle parole contenute nel riquadro della cella, in ordine
  di lettura (cosi' si conservano gli spazi e funziona anche con il testo ruotato);
- le tabelle con testo ruotato (dal basso verso l'alto) vengono trasposte;
- le righe iniziali senza dati formano l'intestazione; ogni colonna riceve l'intestazione che le sta
  sopra in senso geometrico, anche quando una cella d'intestazione copre piu' colonne;
- una tabella senza didascalia sulla pagina subito dopo un'altra tabella con lo stesso orientamento
  e' considerata la sua continuazione: ne eredita didascalia e intestazione;
- ogni riga diventa una frase "Tabella N.N – titolo breve — colonna: valore | colonna: valore.";
- le sotto-intestazioni scritte nelle celle (es. maschi/femmine) vengono riportate sulle righe successive;
- una tabella con celle spezzate (almeno il 30% di righe con prima colonna vuota e senza dati, es.
  Tabella 5.1) NON viene strutturata: e' inserita come testo lineare e segnalata nel log.
"""

from __future__ import annotations

import collections
import re
from dataclasses import dataclass, field

import pymupdf

MIN_RIGHE = 2
MIN_COLONNE = 2
LUNGHEZZA_MAX_INTESTAZIONE = 40      # celle d'intestazione oltre la prima riga: testi brevi
PAROLE_MAX_TITOLO = 8                # titolo breve: "Tabella N.N – " + al massimo 8 parole
SOGLIA_FRAMMENTI = 0.30              # righe frammento oltre questa quota: tabella spezzata -> testo lineare
DISTANZA_MAX_DIDASCALIA = 120        # punti tra didascalia e tabella

RE_TABELLA_CITATA = re.compile(r"Tabella\s+\d")
RE_DIDASCALIA = re.compile(r"^Tabella\s+\d+(\.\d+)?\s*[-–—.:]")
RE_NUMERO_TABELLA = re.compile(r"^Tabella\s+(\d+(?:\.\d+)?)\s*[-–—.:]?\s*")
RE_ETICHETTA_VALORE = re.compile(r"^([^\d]+?)\s+([\d.,]+)$")   # es. "maschi 2100"
PAROLE_VUOTE = {"e", "di", "da", "per", "in", "con", "a", "il", "la", "le", "i", "gli", "del", "della",
                "dei", "delle", "nelle", "nei", "al", "alla", "ai", "agli", "un", "una"}
RE_DATO = re.compile(r"^\s*[\d.,½/-]+\s*\*?\s*$|\d\s*(g|ml|kcal|mg|%|volt[ae])\b|^tracce$", re.IGNORECASE)


@dataclass
class Intestazione:
    celle: list[tuple[str, tuple[float, float]]]  # (testo, intervallo sull'asse delle colonne)
    ruotata: bool
    titolo: str
    pagina_pdf: int


@dataclass
class TabellaPagina:
    rect: pymupdf.Rect
    frasi: list[str] = field(default_factory=list)
    titolo: str = ""
    lineare: bool = False   # celle spezzate: inserita come testo lineare, non "colonna: valore"


def _pulisci(testo: str) -> str:
    testo = re.sub(r"(?<=\w)\$", "", testo)  # "Oli e Grassi$": segno di nota del PDF
    return re.sub(r"\s+", " ", testo.replace("Ͳ", "-").replace("͘", ".")).strip()


def _testo_cella(parole: list, bbox) -> str:
    if bbox is None:
        return ""
    r = pymupdf.Rect(bbox)
    dentro = [w for w in parole if r.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))]
    dentro.sort(key=lambda w: (w[5], w[6], w[7]))  # blocco, riga, parola: ordine di lettura
    testo = _pulisci(" ".join(w[4] for w in dentro))
    # i punti elenco dentro una cella diventano virgole: "•" spezzerebbe la riga in piu' frasi
    return re.sub(r"\s*•\s*", ", ", testo).strip(" ,")


def _ruotata(pagina: pymupdf.Page, rect: pymupdf.Rect) -> bool:
    direzioni = collections.Counter()
    for blocco in pagina.get_text("dict")["blocks"]:
        for riga in blocco.get("lines", []):
            if rect.contains(pymupdf.Rect(riga["bbox"]).tl):
                direzioni[tuple(round(x) for x in riga["dir"])] += 1
    return bool(direzioni) and direzioni.most_common(1)[0][0] != (1, 0)


def _intervallo(bbox, ruotata: bool) -> tuple[float, float]:
    return (bbox[1], bbox[3]) if ruotata else (bbox[0], bbox[2])


def _sovrapposizione(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Frazione dell'intervallo piu' corto coperta dall'altro."""
    comune = min(a[1], b[1]) - max(a[0], b[0])
    return max(0.0, comune) / max(1e-6, min(a[1] - a[0], b[1] - b[0]))


def _griglia(pagina, tab, parole, ruotata):
    """Griglia logica di (testo, bbox): righe = record, colonne = campi."""
    g = [[(_testo_cella(parole, c), c) for c in riga.cells] for riga in tab.rows]
    if ruotata:  # testo dal basso verso l'alto: la prima colonna logica e' l'ultima riga fisica
        n = len(g)
        g = [[g[n - 1 - c][r] for c in range(n)] for r in range(len(g[0]))]
    return [riga for riga in g if any(t for t, _ in riga)]


def _riga_di_dati(riga) -> bool:
    return any(RE_DATO.search(t) for t, _ in riga[1:] if t)


def _intervalli_colonne(g, ruotata) -> list[tuple[float, float]]:
    intervalli = []
    for j in range(len(g[0])):
        estremi = [_intervallo(b, ruotata) for _, b in (riga[j] for riga in g) if b is not None]
        intervalli.append((min(e[0] for e in estremi), max(e[1] for e in estremi)) if estremi else (0.0, 0.0))
    return intervalli


def _nomi_colonne(intest: Intestazione, intervalli) -> list[str]:
    # una cella d'intestazione che copre (quasi) tutte le colonne e' un titolo, non un nome di colonna
    validi = [iv for iv in intervalli if iv[1] > iv[0]]
    celle = [(t, ivh) for t, ivh in intest.celle
             if len(validi) < 3 or sum(_sovrapposizione(iv, ivh) > 0.5 for iv in validi) < 0.9 * len(validi)]
    nomi = []
    for iv in intervalli:
        parti = [t for t, ivh in celle if t and _sovrapposizione(iv, ivh) > 0.5]
        nomi.append(" ".join(dict.fromkeys(parti)))
    return nomi


def _titolo_breve(didascalia: str) -> str:
    """'Tabella 1.2 – Chilocalorie apportate da ... attivita'' -> 'Tabella 1.2 – <al massimo 8 parole>'.

    Ci si ferma prima alla prima virgola che arriva dopo almeno 4 parole; le parole vuote finali vengono tolte.
    """
    m = RE_NUMERO_TABELLA.match(didascalia)
    if not m:
        return "Tabella"
    parole: list[str] = []
    for parola in didascalia[m.end():].split():
        parole.append(parola)
        if len(parole) >= PAROLE_MAX_TITOLO or (parola.endswith(",") and len(parole) >= 4):
            break
    while parole and parole[-1].strip(",.;:").lower() in PAROLE_VUOTE:
        parole.pop()
    resto = " ".join(parole).rstrip(",.;:")
    return f"Tabella {m.group(1)} – {resto}" if resto else f"Tabella {m.group(1)}"


def _testo_lineare(parole: list, rect: pymupdf.Rect) -> str:
    dentro = [w for w in parole if rect.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))]
    dentro.sort(key=lambda w: (w[5], w[6], w[7]))
    return re.sub(r"\s*•\s*", ", ", _pulisci(" ".join(w[4] for w in dentro))).strip(" ,")


def _quota_frammenti(dati) -> float:
    """Quota di righe con prima colonna vuota e nessun dato: celle su piu' righe spezzate."""
    if not dati:
        return 0.0
    return sum(1 for riga in dati if not riga[0][0] and not _riga_di_dati(riga)) / len(dati)


def _etichette_sottocolonne(logiche: list[list[str]]) -> list[list[str]]:
    """Riporta le sotto-intestazioni scritte dentro le celle (es. 'maschi 2100', 'femmine 1900') sulle
    righe successive che hanno valori nelle stesse colonne (es. '2500 | 2000' -> 'maschi 2500 | femmine 2000').
    Si applica solo alle righe con almeno due valori in colonne etichettate."""
    etichette: dict[int, str] = {}
    risultato = []
    for testi in logiche:
        testi = list(testi)
        for j, t in enumerate(testi[1:], start=1):
            m = RE_ETICHETTA_VALORE.match(t)
            if m:
                etichette[j] = m.group(1).strip()
        colonne = [j for j in etichette if j < len(testi) and RE_DATO.fullmatch(testi[j].strip() or "x")]
        if len(colonne) >= 2:
            for j in colonne:
                testi[j] = f"{etichette[j]} {testi[j]}"
        risultato.append(testi)
    return risultato


def _didascalie(pagina) -> list[tuple[str, pymupdf.Rect]]:
    risultato = []
    for blocco in pagina.get_text("dict")["blocks"]:
        # span di una riga uniti senza spazio ("1" + "." + "2"), righe unite con uno spazio
        testo = _pulisci(" ".join("".join(s["text"] for s in r["spans"]) for r in blocco.get("lines", [])))
        if RE_DIDASCALIA.match(testo):
            risultato.append((testo, pymupdf.Rect(blocco["bbox"])))
    return risultato


def _distanza(a: pymupdf.Rect, b: pymupdf.Rect) -> float:
    dx = max(0.0, max(a.x0, b.x0) - min(a.x1, b.x1))
    dy = max(0.0, max(a.y0, b.y0) - min(a.y1, b.y1))
    return (dx * dx + dy * dy) ** 0.5


def tabelle_pagina(pagina: pymupdf.Page, pagina_pdf: int,
                   memoria: dict) -> tuple[list[TabellaPagina], list[pymupdf.Rect]]:
    """Restituisce le tabelle della pagina e i riquadri delle didascalie usate (da non ripetere nel testo).

    `memoria` conserva l'ultima intestazione vista, per le tabelle che continuano sulla pagina successiva.
    """
    # find_tables costa secondi per pagina: lo si usa solo dove una tabella e' plausibile, cioe' su
    # pagine che citano "Tabella N" o che seguono una pagina con tabella (continuazione). Evita anche
    # falsi positivi come i riquadri "Come comportarsi" (es. pagina PDF 52).
    precedente_memoria: Intestazione | None = memoria.get("intestazione")
    if not RE_TABELLA_CITATA.search(pagina.get_text()) and not (
            precedente_memoria is not None and pagina_pdf - precedente_memoria.pagina_pdf == 1):
        return [], []
    parole = pagina.get_text("words")
    didascalie = _didascalie(pagina)
    usate: list[pymupdf.Rect] = []
    risultato = []
    trovate = pagina.find_tables().tables
    for tab in trovate:
        if tab.row_count < MIN_RIGHE or tab.col_count < MIN_COLONNE:
            continue  # tabella degenere: resta testo normale
        rect = pymupdf.Rect(tab.bbox)
        ruotata = _ruotata(pagina, rect)
        g = _griglia(pagina, tab, parole, ruotata)
        if len(g) < MIN_RIGHE:
            continue

        libere = [(d, r) for d, r in didascalie if r not in usate]
        vicine = [(d, r) for d, r in libere if _distanza(r, rect) <= DISTANZA_MAX_DIDASCALIA]
        if not vicine and len(libere) == 1 and len(trovate) == 1:
            vicine = libere  # unica didascalia e unica tabella sulla pagina (es. tabelle ruotate)
        precedente: Intestazione | None = memoria.get("intestazione")
        continuazione = (not vicine and precedente is not None and precedente.ruotata == ruotata
                         and pagina_pdf - precedente.pagina_pdf in (0, 1))

        if continuazione:
            intest = Intestazione(precedente.celle, ruotata, precedente.titolo, pagina_pdf)
            dati = g
        else:
            n_intest = 0
            for i, riga in enumerate(g):
                if _riga_di_dati(riga):
                    break
                if i > 0 and any(len(t) > LUNGHEZZA_MAX_INTESTAZIONE for t, _ in riga):
                    break
                n_intest = i + 1
            if n_intest == len(g):  # nessuna riga di dati riconosciuta: solo la prima e' intestazione
                n_intest = 1
            celle = [(t, _intervallo(b, ruotata)) for riga in g[:n_intest] for t, b in riga if t and b is not None]
            titolo = "Tabella"
            if vicine:
                didascalia, r = min(vicine, key=lambda x: _distanza(x[1], rect))
                usate.append(r)
                titolo = _titolo_breve(didascalia)
            intest = Intestazione(celle, ruotata, titolo, pagina_pdf)
            dati = g[n_intest:]
        memoria["intestazione"] = intest

        quota = _quota_frammenti(dati)
        if quota >= SOGLIA_FRAMMENTI:
            print(f"  [tabelle] pagina PDF {pagina_pdf}: {intest.titolo} ha celle spezzate "
                  f"({quota:.0%} righe frammento): inserita come testo lineare")
            lineare = _testo_lineare(parole, rect)
            risultato.append(TabellaPagina(rect, [f"{intest.titolo}: {lineare}"] if lineare else [],
                                           intest.titolo, lineare=True))
            continue

        nomi = _nomi_colonne(intest, _intervalli_colonne(g, ruotata))
        logiche: list[list[str]] = []
        for riga in dati:
            testi = [t for t, _ in riga]
            if logiche and not testi[0] and not _riga_di_dati(riga):
                logiche[-1] = [f"{a} {b}".strip() for a, b in zip(logiche[-1], testi)]
            else:
                logiche.append(testi)
        logiche = _etichette_sottocolonne(logiche)
        tabella = TabellaPagina(rect, titolo=intest.titolo)
        for testi in logiche:
            coppie = [f"{nome}: {valore}" if nome and nome != valore else valore
                      for nome, valore in zip(nomi, testi) if valore]
            if coppie:
                tabella.frasi.append(f"{intest.titolo} — " + " | ".join(coppie).rstrip(". ") + ".")
        risultato.append(tabella)
    return risultato, usate
