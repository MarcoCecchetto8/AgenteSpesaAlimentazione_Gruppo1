"""Test di pulizia e chunking."""

import re

import pytest

from rag import config
from rag.direttive import DIRETTIVE, direttiva_della_pagina
from rag.ingest import (DIMENSIONE_MASSIMA, Paragrafo, _e_titolo_sezione, crea_chunk,
                              estrai_paragrafi, normalizza_titolo, pulisci, unisci)


def test_pulizia_caratteri_errati():
    assert pulisci("1͘ CEREALI") == "1. CEREALI"
    assert pulisci("ϰ. BEVI  ACQUA\n") == "4. BEVI ACQUA"


def test_unisci_parole_spezzate():
    assert unisci("le calorie ri-", "schiano di") == "le calorie rischiano di"
    assert unisci("fine frase.", "Nuova frase") == "fine frase. Nuova frase"


def test_titoli_sezione():
    assert _e_titolo_sezione("5. Attenzione alle bevande zuccherate")
    assert not _e_titolo_sezione("Tabella 6.1 - Zuccheri")
    assert not _e_titolo_sezione("maschi")
    assert not _e_titolo_sezione("grave 16 - 16,9 17-18,4 18,5-24,9")
    assert normalizza_titolo("COME COMPORTARSI ") == "Come comportarsi"


def test_pagine_direttive():
    assert direttiva_della_pagina(92) == 6
    assert direttiva_della_pagina(5) is None  # pagine dei crediti escluse


def test_chunk_non_attraversa_le_sezioni():
    frase = "Questa e' una frase di prova abbastanza lunga da riempire il chunk. "
    paragrafi = [Paragrafo(frase * 20, 6, "Sezione A", 92), Paragrafo(frase * 3, 6, "Sezione B", 93)]
    chunk = crea_chunk(paragrafi)
    assert {c.sezione for c in chunk} == {"Sezione A", "Sezione B"}
    assert all(len(c.testo) <= DIMENSIONE_MASSIMA for c in chunk)
    assert chunk[-1].sezione == "Sezione B" and chunk[-1].pagina_pdf == 93
    assert len({c.id for c in chunk}) == len(chunk)


@pytest.fixture(scope="module")
def chunk_reali():
    if not config.PERCORSO_PDF.exists():
        pytest.skip("PDF CREA non scaricato")
    return crea_chunk(estrai_paragrafi())  # ~3 minuti: find_tables e' lento, una sola estrazione


def test_pdf_reale(chunk_reali):
    chunk = chunk_reali
    assert len(chunk) > 500
    assert {c.direttiva for c in chunk} == set(DIRETTIVE)
    assert len({c.id for c in chunk}) == len(chunk)
    campi = {"direttiva", "titolo_direttiva", "sezione", "pagina", "pagina_stampata", "documento"}
    assert all(set(c.metadati) == campi for c in chunk)
    assert not any("͘" in c.testo for c in chunk)


def test_tabelle_righe_colonna_valore(chunk_reali):
    testo = " ".join(c.testo for c in chunk_reali)
    assert "Alimenti: Pane | Peso dell’unità di misura g: 50 (1 fetta media) | Contenuto di Sale g: 0.75." in testo
    assert "Età: 4-6 anni | Assunzione adeguata di acqua (ml/die): 1600." in testo
    assert "Energia kcal: 83 | Camminare velocemente minuti: 21" in testo


def test_sottointestazioni_maschi_femmine(chunk_reali):
    testo = " ".join(c.testo for c in chunk_reali)
    assert "Età: 15-17 anni | Assunzione adeguata di acqua (ml/die): maschi 2500 | "            "Assunzione adeguata di acqua (ml/die): femmine 2000." in testo
    assert "Età: Gravidanza | Assunzione adeguata di acqua (ml/die): 2350." in testo


def test_prefisso_e_sezione_brevi(chunk_reali):
    righe_sale = [c for c in chunk_reali if "Alimenti: Prosciutto crudo" in c.testo]
    assert righe_sale and all(c.sezione == "Tabella 7.2 – Contenuto di sale in alcuni alimenti conservati"
                              for c in righe_sale)
    assert all("Tabella 7.2 – Contenuto di sale in alcuni alimenti conservati — Alimenti: Prosciutto crudo"
               in c.testo for c in righe_sale)
    # la didascalia lunga non si ripete sulle righe (la stessa frase puo' comparire nella prosa)
    righe_12 = [c for c in chunk_reali if c.sezione.startswith("Tabella 1.2")]
    assert righe_12 and not any("smaltirle svolgendo" in c.testo for c in righe_12)


def test_tabella_spezzata_come_testo_lineare(chunk_reali):
    oli = [c for c in chunk_reali if c.sezione.startswith("Tabella 5.1")]
    assert oli, "la Tabella 5.1 deve esserci, come testo lineare"
    testo = " ".join(c.testo for c in oli)
    assert "non superiore al 2%" in testo
    assert "Tipo di olio:" not in testo.split(":", 1)[1]  # nessuna coppia colonna: valore


def test_didascalia_sulla_tabella_giusta(chunk_reali):
    frasi = [f for c in chunk_reali for f in c.testo.split(". ")]
    assert all(f.startswith("Tabella 7.2") for f in frasi if "Alimenti: Prosciutto crudo" in f)
    assert all(f.startswith("Tabella 7.1") for f in frasi if "Alimenti: Pane |" in f)


def test_intestazioni_di_tabella_non_diventano_sezioni(chunk_reali):
    sezioni = {c.sezione for c in chunk_reali}
    for intestazione in ("Tipo di olio Acidità Caratteristiche", "Quantità Energia Camminare velocemente",
                         "Contenuto di Sale", "Età Assunzione adeguata di acqua",
                         "Dieta Caratteristiche principali Razionale"):
        assert intestazione not in sezioni


def test_sottocapitoli_direttiva_10(chunk_reali):
    sezioni_d10 = {c.sezione for c in chunk_reali if c.direttiva == 10}
    assert "Come comportarsi" not in sezioni_d10
    for sottocapitolo in ("Età fertile, concepimento, gravidanza", "Allattamento", "Menopausa", "Lattanti",
                          "Bambini fino all’età scolare", "Gli adolescenti", "Gli anziani", "Gli sportivi e gli atleti"):
        assert f"{sottocapitolo} › Come comportarsi" in sezioni_d10
    # le altre direttive non cambiano
    assert not any("›" in c.sezione for c in chunk_reali if c.direttiva != 10)


def test_normalizzazione_titoli_gradino_4():
    assert normalizza_titolo("6.     Misurazione de lla composizione corporea") == "6. Misurazione della composizione corporea"
    assert normalizza_titolo("IL CASO BISFENOLO A") == "Il caso bisfenolo A"
    assert normalizza_titolo("2.LE ETA’ DELLA CRESCITA") == "2. Le eta’ della crescita"
    assert pulisci("Oli e Grassi$ olio") == "Oli e Grassi olio"
    assert pulisci("della dieta\"\n$ tra i grassi") == "della dieta\" tra i grassi"


def test_titoli_uniti_e_senza_simboli(chunk_reali):
    sezioni = {c.sezione for c in chunk_reali}
    assert "Consumi fuori casa e prodotti trasformati" in sezioni
    assert "ATTENZIONE: MAI per bambini, adolescenti, allattamento e gravidanza" in sezioni
    assert "6. Misurazione della composizione corporea" in sezioni
    assert not any(re.search(r"\s(e|di|per|a)$", s) for s in sezioni)
    assert not any("$" in c.testo or "$" in c.sezione for c in chunk_reali)
