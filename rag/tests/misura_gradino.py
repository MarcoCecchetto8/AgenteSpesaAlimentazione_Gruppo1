"""Misura un gradino: eval_compare sull'indice di produzione con eval_queries ed eval_extra.

Uso (dalla radice del repo): python -m rag.tests.misura_gradino <etichetta>
Salva i risultati in rag/tests/eval_results/gradini/<etichetta>_queries.json e _extra.json
"""
import json
import subprocess
import sys
from pathlib import Path

etichetta = sys.argv[1]
cartella = Path("rag/tests/eval_results/gradini")
cartella.mkdir(parents=True, exist_ok=True)
py = sys.executable

verifica = subprocess.run(["sha256sum", "-c", "rag/tests/liste-congelate.sha256"], capture_output=True, text=True)
if verifica.returncode != 0:
    sys.exit("LISTE CONGELATE MODIFICATE:\n" + verifica.stdout)

risultati = {}
for nome, file in (("queries", "rag/tests/eval_queries.json"), ("extra", "rag/tests/eval_extra.json")):
    uscita = cartella / f"{etichetta}_{nome}.json"
    p = subprocess.run([py, "-m", "rag.tests.eval_compare", "--collezione-produzione",
                        "--domande", file, "--uscita", str(uscita)],
                       capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    if p.returncode != 0:
        sys.exit(f"eval_compare fallito ({nome}):\n{p.stdout}\n{p.stderr}")
    risultati[nome] = json.loads(uscita.read_text(encoding="utf-8"))
    righe = [r for r in p.stdout.splitlines() if r.startswith("Indice di produzione")]
    chunk = righe[0] if righe else ""

q, x = risultati["queries"], risultati["extra"]
sq, sx = q["sintesi"], x["sintesi"]
n_q, n_x = len(q["pertinenti"]), len(x["pertinenti"])
print(chunk)
print(f"\n{etichetta}: eval_queries top-1 {round(sq['top1']*n_q)}/{n_q}, top-3 {round(sq['top3']*n_q)}/{n_q}, "
      f"direttiva {round(sq['top1_direttiva']*n_q)}/{n_q}, min pert {sq['punteggio_top1_pertinenti_min']:.3f}, "
      f"max fuori {sq['punteggio_max_fuori_tema']:.3f}, margine {sq['margine']:+.3f}")
print(f"{etichetta}: eval_extra top-1 {round(sx['top1']*n_x)}/{n_x}, top-3 {round(sx['top3']*n_x)}/{n_x}, "
      f"direttiva {round(sx['top1_direttiva']*n_x)}/{n_x}")
print("errori top-1 eval_queries:", [(e["id"], e["primo"], "in top-3" if e["in_top3"] else "NON in top-3") for e in sq["errori_top1"]])
print("\neval_extra per domanda:")
for r in x["pertinenti"]:
    stato = "TOP1" if r["top1"] else ("top3" if r["top3"] else "MISS")
    tre = "  ".join(f"d{a['direttiva']}/p{a['pagina']} {a['punteggio']:.2f}" for a in r["risultati"])
    print(f"  {r['id']} [{stato}] primo={r['risultati'][0]['punteggio']:.3f} | {tre} | sez. primo: {r['risultati'][0]['sezione'][:45]!r}")
