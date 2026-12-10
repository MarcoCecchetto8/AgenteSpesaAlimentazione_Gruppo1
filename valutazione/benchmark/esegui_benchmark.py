"""Esegue le 20 domande di `domande.json` contro l'agente e salva i risultati grezzi in JSON.

Pensato per girare DENTRO il container dell'agente (che ha httpx e raggiunge l'agente
su localhost:8000), accanto a una copia di `agente/script/esegui_casi.py`, da cui
riusa la lettura dello stream SSE:

    docker cp valutazione/benchmark/. <container-agente>:/tmp/bench/
    docker cp agente/script/esegui_casi.py <container-agente>:/tmp/bench/
    docker exec <container-agente> python /tmp/bench/esegui_benchmark.py \
        --modello google/gemma-4-e2b --livello medium --uscita /tmp/bench/ris-medium.json

Il punteggio NON è calcolato qui: lo decide una persona (o un revisore) leggendo le
risposte. Lo script segnala solo strumenti attesi mancanti e parole chiave assenti.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esegui_casi import leggi_eventi, riassumi_turno  # noqa: E402


def turno(client, agente, modello, livello, messaggi):
    corpo = {"versione": "0.1", "modello": modello, "livello_ragionamento": livello,
             "messaggi": messaggi}
    inizio = time.monotonic()
    with client.stream("POST", f"{agente}/chat", json=corpo) as risposta:
        t = riassumi_turno(leggi_eventi(risposta.iter_lines()))
    t["durata_s"] = round(time.monotonic() - inizio, 1)
    t["richiesta"] = messaggi[-1]["contenuto"]
    return t


def controlli(caso, turni):
    invocati = [s["nome"] for t in turni for s in t["strumenti"]]
    testo = "\n".join(t["testo"] for t in turni)
    return {
        "invocati": invocati,
        "attesi_mancanti": [n for n in caso["strumenti_attesi"] if n not in invocati],
        "parole_mancanti": [p for p in caso.get("parole_chiave", [])
                            if not re.search(p, testo, re.IGNORECASE)],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modello", required=True)
    p.add_argument("--livello", default=None)
    p.add_argument("--agente", default="http://localhost:8000")
    p.add_argument("--casi", default=None)
    p.add_argument("--uscita", required=True)
    a = p.parse_args()

    casi = json.loads((Path(__file__).resolve().parent / "domande.json")
                      .read_text(encoding="utf-8"))["casi"]
    if a.casi:
        scelti = a.casi.split(",")
        casi = [c for c in casi if c["id"] in scelti]
    risultati = []
    with httpx.Client(timeout=httpx.Timeout(660, connect=5)) as client:
        for caso in casi:
            messaggi, turni = [], []
            try:
                for domanda in caso["messaggi"]:
                    messaggi.append({"ruolo": "utente", "contenuto": domanda})
                    t = turno(client, a.agente, a.modello, a.livello, messaggi)
                    turni.append(t)
                    messaggi.append({"ruolo": "assistente", "contenuto": t["testo"]})
            except httpx.HTTPError as errore:
                turni.append({"errore": {"codice": "http", "messaggio": str(errore)},
                              "strumenti": [], "testo": "", "durata_s": 0})
            r = {"id": caso["id"], "turni": turni, "controlli": controlli(caso, turni)}
            risultati.append(r)
            print(f"{caso['id']}: {r['controlli']} "
                  f"{sum(t['durata_s'] for t in turni):.1f}s", flush=True)
            Path(a.uscita).write_text(json.dumps(
                {"modello": a.modello, "livello": a.livello, "risultati": risultati},
                ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
