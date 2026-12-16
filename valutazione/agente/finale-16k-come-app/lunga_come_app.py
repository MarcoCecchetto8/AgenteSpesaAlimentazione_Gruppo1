"""Prova fuori dal repository: tc-09 con la cronologia COME LA MANDA L'APP (campo `strumenti`).
Riusa le funzioni di agente/script/esegui_casi.py senza modificarle."""
import json, sys
from pathlib import Path
import httpx
sys.stdout.reconfigure(encoding="utf-8")
RADICE = Path(sys.argv[1]); sys.path.insert(0, str(RADICE / "agente"))
from script import esegui_casi as ec
caso = next(c for c in json.loads(ec.PERCORSO_CASI.read_text(encoding="utf-8"))["casi"] if c["id"] == "tc-09")
uscita = []
with httpx.Client(timeout=httpx.Timeout(ec.TIMEOUT_TURNO_SECONDI, connect=ec.TIMEOUT_CONNESSIONE_SECONDI)) as client:
    messaggi = []
    for domanda in caso["messaggi"]:
        messaggi.append({"ruolo": "utente", "contenuto": domanda})
        t = ec.esegui_turno(client, ec.AGENTE_URL, "openai/gpt-oss-20b", "low", messaggi)
        strumenti = [{"nome": s["nome"], "argomenti": s.get("argomenti") or {}, "risultato_sintesi": s.get("sintesi")}
                     for s in t["strumenti"]]
        voce = {"ruolo": "assistente", "contenuto": t["testo"]}
        if strumenti: voce["strumenti"] = strumenti
        messaggi.append(voce)
        uscita.append({"domanda": domanda, "strumenti": [(s["nome"], s.get("argomenti"), s.get("esito"), s.get("sintesi")) for s in t["strumenti"]],
                       "testo": t["testo"], "errore": t.get("errore"), "durata_s": round(t["durata_s"], 1)})
        print(f"{domanda[:50]!r}: {[s['nome'] for s in t['strumenti']]} {round(t['durata_s'],1)}s", flush=True)
Path(sys.argv[2]).write_text(json.dumps(uscita, ensure_ascii=False, indent=1), encoding="utf-8")
