"""Misura un gradino sull'indice di produzione con le tre liste congelate.

- eval_queries.json: 15 pertinenti + 9 fuori tema (top-1, top-3, direttiva, margine)
- eval_extra.json: 8 pertinenti sulle tabelle
- eval_fuori_tema_extra.json: 8 fuori tema "vicine" (G01-G08)
Riporta anche il margine combinato: minimo dei pertinenti di eval_queries contro il massimo di
tutte le fuori tema (eval_queries + G01-G08), con la domanda fuori tema piu' alta.

Uso (dalla radice del repo): python -m rag.tests.misura_gradino <etichetta>
Salva i risultati in rag/tests/eval_results/gradini/<etichetta>_{queries,extra,fuori_extra}.json
"""
import json
import os
import subprocess
import sys
from pathlib import Path

LISTE = (("queries", "rag/tests/eval_queries.json"),
         ("extra", "rag/tests/eval_extra.json"),
         ("fuori_extra", "rag/tests/eval_fuori_tema_extra.json"))


def main() -> None:
    etichetta = sys.argv[1]
    cartella = Path("rag/tests/eval_results/gradini")
    cartella.mkdir(parents=True, exist_ok=True)

    verifica = subprocess.run(["sha256sum", "-c", "rag/tests/liste-congelate.sha256"], capture_output=True, text=True)
    if verifica.returncode != 0:
        sys.exit("LISTE CONGELATE MODIFICATE:\n" + verifica.stdout)

    risultati, indice = {}, ""
    for nome, file in LISTE:
        uscita = cartella / f"{etichetta}_{nome}.json"
        p = subprocess.run([sys.executable, "-m", "rag.tests.eval_compare", "--collezione-produzione",
                            "--domande", file, "--uscita", str(uscita)],
                           capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if p.returncode != 0:
            sys.exit(f"eval_compare fallito ({nome}):\n{p.stdout}\n{p.stderr}")
        risultati[nome] = json.loads(uscita.read_text(encoding="utf-8"))
        indice = next((r for r in p.stdout.splitlines() if r.startswith("Indice di produzione")), indice)

    q, x, g = risultati["queries"], risultati["extra"], risultati["fuori_extra"]
    sq, sx = q["sintesi"], x["sintesi"]
    n_q, n_x = len(q["pertinenti"]), len(x["pertinenti"])
    fuori = [(f["id"], f["domanda"], f["max"]) for f in q["fuori_tema"] + g["fuori_tema"]]
    piu_alta = max(fuori, key=lambda f: f[2])
    min_pert = sq["punteggio_top1_pertinenti_min"]

    print(indice)
    print(f"\n{etichetta}: eval_queries top-1 {round(sq['top1'] * n_q)}/{n_q}, top-3 {round(sq['top3'] * n_q)}/{n_q}, "
          f"direttiva {round(sq['top1_direttiva'] * n_q)}/{n_q}, min pert {min_pert:.3f}, "
          f"max fuori {sq['punteggio_max_fuori_tema']:.3f}, margine {sq['margine']:+.3f}")
    print(f"{etichetta}: fuori tema extra G: max {g['sintesi']['punteggio_max_fuori_tema']:.3f} "
          f"({g['sintesi']['fuori_tema_piu_alta']['id']}), medio {g['sintesi']['punteggio_medio_fuori_tema']:.3f}")
    print(f"{etichetta}: margine COMBINATO (min pert eval_queries - max fuori eval_queries+G): "
          f"{min_pert - piu_alta[2]:+.3f}; fuori tema piu' alta: {piu_alta[0]} {piu_alta[2]:.3f} «{piu_alta[1]}»")
    print(f"{etichetta}: eval_extra top-1 {round(sx['top1'] * n_x)}/{n_x}, top-3 {round(sx['top3'] * n_x)}/{n_x}, "
          f"direttiva {round(sx['top1_direttiva'] * n_x)}/{n_x}")
    print("errori top-1 eval_queries:", [(e["id"], e["primo"], "in top-3" if e["in_top3"] else "NON in top-3")
                                         for e in sq["errori_top1"]])
    print("\neval_extra per domanda:")
    for r in x["pertinenti"]:
        stato = "TOP1" if r["top1"] else ("top3" if r["top3"] else "MISS")
        tre = "  ".join(f"d{a['direttiva']}/p{a['pagina']} {a['punteggio']:.2f}" for a in r["risultati"])
        print(f"  {r['id']} [{stato}] primo={r['risultati'][0]['punteggio']:.3f} | {tre}")
    print("\nfuori tema G per domanda:", {f["id"]: f["max"] for f in g["fuori_tema"]})


if __name__ == "__main__":
    main()
