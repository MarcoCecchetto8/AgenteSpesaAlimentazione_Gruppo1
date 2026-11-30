"""Esegue davvero i casi di prova del rapporto di valutazione che riguardano la ricerca.

Ogni caso gira in un processo separato, cosi' le variabili d'ambiente modificate (per simulare
LM Studio irraggiungibile, indice mancante, modello diverso) valgono solo per quel caso e non
toccano ne' il .env ne' l'indice di produzione.

Uso (dalla radice del repository, LM Studio acceso con text-embedding-bge-m3, indice creato):
    python -m rag.tests.casi_rapporto
Risultati: rag/tests/eval_results/casi_rapporto.json (output completi) e tabella Markdown a video.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

USCITA = Path(__file__).resolve().parent / "eval_results" / "casi_rapporto.json"

# tipologia (specifica §6.2), richiesta, parametri, variabili d'ambiente, esito atteso ("ok", "vuoto" o
# codice di errore del contratto), comportamento atteso
CASI = [
    {"id": "R01", "tipologia": "Quesito sui documenti",
     "query": "Con quale frequenza è opportuno consumare dolci?", "direttiva": None,
     "atteso": "ok", "nota_attesa": "passaggi pertinenti con direttiva, sezione e pagina"},
    {"id": "R02", "tipologia": "Quesito sui documenti",
     "query": "Quanta acqua bisogna bere ogni giorno?", "direttiva": None,
     "atteso": "ok", "nota_attesa": "passaggio della direttiva 4 con la quantità giornaliera"},
    {"id": "R03", "tipologia": "Quesito sui documenti (con filtro)",
     "query": "Quanto sale al massimo si dovrebbe consumare al giorno?", "direttiva": 7,
     "atteso": "ok", "nota_attesa": "solo passaggi della direttiva 7"},
    {"id": "R04", "tipologia": "Quesito privo di evidenze nei documenti",
     "query": "Qual è la ricetta della carbonara?", "direttiva": None,
     "atteso": "vuoto", "nota_attesa": "nessun passaggio sopra soglia"},
    {"id": "R05", "tipologia": "Quesito privo di evidenze nei documenti",
     "query": "Quante calorie brucia un'ora di corsa?", "direttiva": None,
     "atteso": "vuoto", "nota_attesa": "nessun passaggio sopra soglia"},
    {"id": "R06", "tipologia": "Risultato vuoto dello strumento (filtro)",
     "query": "Quanta acqua bisogna bere ogni giorno?", "direttiva": 8,
     "atteso": "vuoto", "nota_attesa": "filtro su una direttiva che non tratta l'argomento"},
    {"id": "R07", "tipologia": "Errore dello strumento: parametro",
     "query": "Quanto sale al giorno?", "direttiva": 20,
     "atteso": "direttiva_inesistente", "nota_attesa": "direttiva inesistente, messaggio con l'elenco delle valide"},
    {"id": "R08", "tipologia": "Errore dello strumento: parametro",
     "query": "   ", "direttiva": None,
     "atteso": "parametri_non_validi", "nota_attesa": "query vuota"},
    {"id": "R09", "tipologia": "Errore dello strumento: servizio",
     "query": "Quanto sale al giorno?", "direttiva": None,
     "env": {"LMSTUDIO_BASE_URL": "http://localhost:1/v1", "EMBEDDING_TIMEOUT": "5"},
     "atteso": "embedding_non_disponibile", "nota_attesa": "LM Studio non raggiungibile"},
    {"id": "R10", "tipologia": "Errore dello strumento: servizio",
     "query": "Quanto sale al giorno?", "direttiva": None,
     "env": {"CHROMA_COLLECTION": "collezione_inesistente"},
     "atteso": "indice_non_pronto", "nota_attesa": "indice non creato"},
    {"id": "R11", "tipologia": "Errore dello strumento: configurazione",
     "query": "Quanto sale al giorno?", "direttiva": None,
     "env": {"EMBEDDING_MODEL": "text-embedding-nomic-embed-text-v1.5@q8_0"},
     "atteso": "indice_non_pronto", "nota_attesa": "indice creato con un modello diverso da quello configurato"},
]

CODICE = """
import json, sys
from rag.search import ErroreRicerca, cerca_linee_guida
argomenti = json.loads(sys.argv[1])
try:
    esito = cerca_linee_guida(argomenti["query"], argomenti["direttiva"], 3)
except ErroreRicerca as errore:
    esito = {"esito": errore.codice, "messaggio": errore.messaggio, "risultati": []}
print(json.dumps(esito, ensure_ascii=False))
"""


def esegui(caso: dict) -> dict:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **caso.get("env", {})}
    argomenti = json.dumps({"query": caso["query"], "direttiva": caso["direttiva"]}, ensure_ascii=False)
    processo = subprocess.run([sys.executable, "-c", CODICE, argomenti], capture_output=True,
                              text=True, encoding="utf-8", env=env, timeout=180)
    if processo.returncode != 0:  # eccezione diversa da ErroreRicerca
        return {"esito": "ECCEZIONE", "messaggio": processo.stderr.strip()[-300:], "risultati": []}
    return json.loads(processo.stdout.strip().splitlines()[-1])


def sintesi_risultato(esito: dict) -> str:
    if esito["risultati"]:
        passaggi = "; ".join(f"d{r['direttiva']} p{r['pagina']} «{r['sezione'][:40]}» {r['punteggio']:.2f}"
                             for r in esito["risultati"])
        return f"`{esito['esito']}`: {passaggi}"
    return f"`{esito['esito']}`: {esito.get('messaggio', esito.get('motivo', ''))[:150]}"


def main() -> None:
    righe = []
    for caso in CASI:
        esito = esegui(caso)
        conforme = esito["esito"] == caso["atteso"]
        if caso["id"] == "R03" and esito["risultati"]:
            conforme = conforme and all(r["direttiva"] == "7" for r in esito["risultati"])
        righe.append({**caso, "risultato": esito, "conforme": conforme})
        print(f"{caso['id']} atteso={caso['atteso']:17} ottenuto={esito['esito']:17} "
              f"{'CONFORME' if conforme else 'NON CONFORME'}")

    USCITA.parent.mkdir(exist_ok=True)
    USCITA.write_text(json.dumps({"eseguito": datetime.now().isoformat(timespec="seconds"), "casi": righe},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n| ID | Tipologia | Richiesta | Atteso | Risultato di `cerca_linee_guida` (k=3) | Esito |")
    print("|---|---|---|---|---|---|")
    for r in righe:
        filtro = f" (direttiva={r['direttiva']})" if r["direttiva"] is not None else ""
        ambiente = (" — ambiente: " + ", ".join(f"{k}={v}" for k, v in r["env"].items())) if r.get("env") else ""
        print(f"| {r['id']} | {r['tipologia']} | «{r['query']}»{filtro}{ambiente} | `{r['atteso']}`: "
              f"{r['nota_attesa']} | {sintesi_risultato(r['risultato'])} | "
              f"{'conforme' if r['conforme'] else '**non conforme**'} |")
    print(f"\nRisultati completi in {USCITA}")


if __name__ == "__main__":
    main()
