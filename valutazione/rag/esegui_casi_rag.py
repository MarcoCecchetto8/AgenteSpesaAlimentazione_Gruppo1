"""Esegue i casi di prova del ruolo RAG (`valutazione/rag/casi.json`) con un modello vero.

Riusa senza modificarle le funzioni di `agente/script/esegui_casi.py` (stessa
chiamata a POST /chat, stesso formato Markdown) e scrive un file per giro:
`valutazione/rag/<id caso>-<modello>-giro<N>.md`. L'esito lo decide una persona.
Un file gia' esistente non viene toccato, salvo `--sovrascrivi`.

Uso (dalla radice del repository, agente gia' avviato e raggiungibile):
    python valutazione/rag/esegui_casi_rag.py --modello qwen/qwen3-4b-2507 --casi tc-01,tc-04 --giri 1,2
    python valutazione/rag/esegui_casi_rag.py --modello openai/gpt-oss-20b --livello low --file-casi casi-tc04b.json

Con docker-compose.yml la porta dell'agente non e' pubblicata sull'host: copiare
agente/script e valutazione/rag nel container `agente` (es. in /tmp/w/agente/script e
/tmp/w/valutazione/rag), eseguire lo script li' con `--agente http://localhost:8000`
e ricopiare i file .md prodotti.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import httpx

CARTELLA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARTELLA.parent.parent / "agente"))

from script.esegui_casi import (  # noqa: E402
    AGENTE_URL, TIMEOUT_CONNESSIONE_SECONDI, TIMEOUT_TURNO_SECONDI,
    esegui_caso, leggi_contesto, scrivi_markdown, slug,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Casi di prova RAG con un modello vero.")
    parser.add_argument("--modello", required=True)
    parser.add_argument("--livello", choices=["off", "low", "medium", "high"], default=None)
    parser.add_argument("--casi", default=None, help="id separati da virgola (default: tutti)")
    parser.add_argument("--giri", default="1", help="numeri dei giri, es. 1,2")
    parser.add_argument("--agente", default=AGENTE_URL)
    parser.add_argument("--sovrascrivi", action="store_true")
    parser.add_argument("--file-casi", default="casi.json",
                        help="file dei casi nella cartella dello script (default: casi.json)")
    a = parser.parse_args()

    casi = json.loads((CARTELLA / a.file_casi).read_text(encoding="utf-8"))["casi"]
    if a.casi:
        scelti = [c.strip() for c in a.casi.split(",")]
        casi = [c for c in casi if c["id"] in scelti]
    giri = [int(g) for g in a.giri.split(",")]
    timeout = httpx.Timeout(TIMEOUT_TURNO_SECONDI, connect=TIMEOUT_CONNESSIONE_SECONDI)
    with httpx.Client(timeout=timeout) as client:
        for caso in casi:
            for giro in giri:
                percorso = CARTELLA / f"{caso['id']}-{slug(a.modello)}-giro{giro}.md"
                if percorso.exists() and not a.sovrascrivi:
                    print(f"{percorso.name}: gia' presente, saltato")
                    continue
                try:
                    turni = esegui_caso(client, a.agente, a.modello, a.livello, caso)
                except httpx.HTTPError as errore:
                    print(f"{caso['id']} giro {giro}: agente non raggiungibile ({errore})")
                    continue
                testo = scrivi_markdown(caso, a.modello, a.livello, leggi_contesto(a.modello),
                                        turni, datetime.now())
                testo = testo.replace(f"— {a.modello}\n", f"— {a.modello} — giro {giro}\n", 1)
                percorso.write_text(testo, encoding="utf-8")
                strumenti = [s["nome"] for t in turni for s in t["strumenti"]]
                codici = [t["errore"]["codice"] for t in turni if t["errore"]]
                print(f"{percorso.name}: strumenti={strumenti or 'nessuno'} "
                      f"durata={sum(t['durata_s'] for t in turni):.1f}s errore={codici or 'nessuno'}")


if __name__ == "__main__":
    main()
