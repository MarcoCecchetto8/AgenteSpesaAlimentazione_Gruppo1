"""Test di pulizia e chunking."""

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


@pytest.mark.skipif(not config.PERCORSO_PDF.exists(), reason="PDF CREA non scaricato")
def test_pdf_reale():
    chunk = crea_chunk(estrai_paragrafi())
    assert len(chunk) > 500
    assert {c.direttiva for c in chunk} == set(DIRETTIVE)
    assert len({c.id for c in chunk}) == len(chunk)
    campi = {"direttiva", "titolo_direttiva", "sezione", "pagina", "pagina_pdf", "fonte"}
    assert all(set(c.metadati) == campi for c in chunk)
    assert not any("͘" in c.testo for c in chunk)
