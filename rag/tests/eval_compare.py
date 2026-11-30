"""Valutazione del retrieval con modelli di embedding diversi.

Per ogni modello crea (una volta sola) una collezione Chroma separata in
rag/data/chroma_eval/, quindi NON tocca l'indice usato dall'applicazione.

Metriche (su tests/eval_queries.json):
  - top-1 / top-3: la domanda pertinente ha un passaggio atteso (direttiva + pagina)
    al primo posto / tra i primi tre;
  - top-1 direttiva: il primo passaggio e' almeno nella direttiva giusta;
  - punteggio massimo sulle domande fuori tema (piu' basso = meglio) e separazione
    rispetto ai punteggi delle domande pertinenti.

Uso (dalla radice del repository, con LM Studio acceso e il modello caricato):
    python -m rag.tests.eval_compare --modello text-embedding-nomic-embed-text-v1.5@q8_0
    python -m rag.tests.eval_compare --modello text-embedding-bge-m3 --prefisso-doc "" --prefisso-query ""
    python -m rag.tests.eval_compare --modello ... --ricostruisci   # rifa' la collezione
    python -m rag.tests.eval_compare --collezione-produzione        # verifica l'indice di produzione (sola lettura)
    python -m rag.tests.eval_compare --collezione-produzione --domande rag/tests/eval_extra.json
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from pathlib import Path

import chromadb

from rag import config, vettori
from rag.ingest import BATCH_EMBEDDING, crea_chunk, estrai_paragrafi

CARTELLA_TEST = Path(__file__).resolve().parent
PERCORSO_DOMANDE = CARTELLA_TEST / "eval_queries.json"
CARTELLA_RISULTATI = CARTELLA_TEST / "eval_results"
PERCORSO_CHROMA_EVAL = config.CARTELLA_RAG / "data" / "chroma_eval"
K = 3


def nome_collezione(modello: str) -> str:
    """Nome valido per Chroma (lettere, cifre, . _ -), uno per modello."""
    return "eval_" + re.sub(r"[^a-zA-Z0-9._-]+", "_", modello).strip("._-")[:100]


def prefissi_predefiniti(modello: str) -> tuple[str, str]:
    if "nomic" in modello.lower():
        return "search_document: ", "search_query: "
    return "", ""


def prepara_collezione(client, modello: str, prefisso_doc: str, ricostruisci: bool):
    nome = nome_collezione(modello)
    if ricostruisci:
        try:
            client.delete_collection(nome)
        except Exception:
            pass
    coll = client.get_or_create_collection(nome, metadata={
        "hnsw:space": "cosine", "modello": modello, "prefisso_doc": prefisso_doc})
    chunk = crea_chunk(estrai_paragrafi())
    if coll.count() == len(chunk):
        print(f"Collezione '{nome}' gia' pronta ({coll.count()} chunk): tempo di costruzione non misurato.")
        return coll, None
    print(f"Indicizzo {len(chunk)} chunk nella collezione '{nome}' ...")
    inizio = time.time()
    for i in range(0, len(chunk), BATCH_EMBEDDING):
        lotto = chunk[i:i + BATCH_EMBEDDING]
        coll.upsert(ids=[c.id for c in lotto], documents=[c.testo for c in lotto],
                    metadatas=[c.metadati for c in lotto],
                    embeddings=vettori.calcola_embedding([c.testo for c in lotto], prefisso_doc, modello,
                                                         timeout=config.EMBEDDING_TIMEOUT_INGESTION))
    durata = round(time.time() - inizio, 1)
    print(f"  fatto in {durata:.0f} s")
    return coll, durata


def calibra_soglia(pertinenti: list[float], fuori_tema: list[float]) -> dict:
    """Sceglie la soglia sul punteggio del primo risultato, dai dati e non a occhio.

    Candidati: i punti medi tra punteggi consecutivi osservati. Si sceglie il candidato
    che minimizza gli errori (pertinenti scartate + fuori tema accettate); a parita',
    quello piu' lontano dal punteggio osservato piu' vicino (massimo margine).
    Una domanda passa se punteggio >= soglia.
    """
    valori = sorted(set(pertinenti) | set(fuori_tema))
    candidati = [(a + b) / 2 for a, b in zip(valori, valori[1:])] or valori

    def errori(s: float) -> tuple[int, int]:
        return sum(p < s for p in pertinenti), sum(f >= s for f in fuori_tema)

    def chiave(s: float):
        scartate, passate = errori(s)
        return (scartate + passate, -min(abs(s - v) for v in valori))

    migliore = min(candidati, key=chiave)
    scartate, passate = errori(migliore)
    return {"soglia": round(migliore, 3), "pertinenti_scartate": scartate,
            "fuori_tema_accettate": passate,
            "pertinenti_scartate_id": None, "fuori_tema_accettate_id": None}


def cerca(coll, modello: str, prefisso_query: str, domanda: str) -> list[dict]:
    vettore = vettori.calcola_embedding([domanda], prefisso_query, modello)[0]
    r = coll.query(query_embeddings=[vettore], n_results=K, include=["metadatas", "distances"])
    # "pagina" qui e' la pagina STAMPATA: le liste congelate indicano i numeri stampati sul documento
    return [{"direttiva": m["direttiva"], "pagina": m["pagina_stampata"], "sezione": m["sezione"],
             "punteggio": round(1 - d, 3)} for m, d in zip(r["metadatas"][0], r["distances"][0])]


def corretto(risultato: dict, attesi: list[dict]) -> bool:
    return any(risultato["direttiva"] == a["direttiva"] and risultato["pagina"] in a["pagine"] for a in attesi)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modello", default=config.EMBEDDING_MODEL, help="id del modello in LM Studio")
    parser.add_argument("--prefisso-doc", default=None, help="default: prefissi nomic se il modello e' nomic, altrimenti vuoto")
    parser.add_argument("--prefisso-query", default=None)
    parser.add_argument("--ricostruisci", action="store_true", help="ricrea la collezione di valutazione")
    parser.add_argument("--collezione-produzione", action="store_true",
                        help="valuta l'indice di produzione (sola lettura) con modello e prefissi del .env")
    parser.add_argument("--domande", type=Path, default=PERCORSO_DOMANDE,
                        help="file JSON delle domande (default: eval_queries.json, lista congelata). "
                             "Senza 'fuori_tema' non si calcolano margine e soglia.")
    parser.add_argument("--uscita", type=Path, default=None, help="file JSON dei risultati (default: in eval_results/)")
    args = parser.parse_args()

    domande = json.loads(args.domande.read_text(encoding="utf-8"))
    con_fuori_tema = bool(domande.get("fuori_tema"))
    print(f"Domande: {args.domande} ({len(domande.get('pertinenti', []))} pertinenti, "
          f"{len(domande.get('fuori_tema', []))} fuori tema)")
    if args.collezione_produzione:
        # sola lettura: nessuna ricostruzione, modello e prefissi quelli configurati per la produzione
        if args.ricostruisci or args.prefisso_doc is not None or args.prefisso_query is not None \
                or args.modello != config.EMBEDDING_MODEL:
            sys.exit("ERRORE: con --collezione-produzione si usano modello e prefissi del .env; "
                     "non indicare --modello, --prefisso-* o --ricostruisci.")
        pref_doc, pref_query = config.EMBEDDING_PREFISSO_DOC, config.EMBEDDING_PREFISSO_QUERY
        try:
            coll = vettori.collezione()  # get_collection: non crea e non modifica
        except Exception as errore:
            sys.exit(f"ERRORE: indice di produzione non disponibile: {errore}")
        if errore_modello := vettori.modello_incoerente(coll):
            sys.exit(f"ERRORE: {errore_modello}")
        tempo_costruzione = None
        print(f"Indice di produzione '{config.CHROMA_COLLECTION}' ({coll.count()} chunk, "
              f"modello registrato: {(coll.metadata or {}).get('modello')})")
    else:
        pref_doc, pref_query = prefissi_predefiniti(args.modello)
        pref_doc = pref_doc if args.prefisso_doc is None else args.prefisso_doc
        pref_query = pref_query if args.prefisso_query is None else args.prefisso_query
        client = chromadb.PersistentClient(path=str(PERCORSO_CHROMA_EVAL))
        try:
            coll, tempo_costruzione = prepara_collezione(client, args.modello, pref_doc, args.ricostruisci)
        except vettori.ErroreEmbedding as errore:
            sys.exit(f"ERRORE: {errore}")

    print(f"\nModello: {args.modello} | prefisso doc={pref_doc!r} query={pref_query!r}\n")
    print("Domande pertinenti (attesa -> primi 3 risultati: direttiva/pagina punteggio)")
    righe_p = []
    for q in domande.get("pertinenti", []):
        risultati = cerca(coll, args.modello, pref_query, q["domanda"])
        esiti = [corretto(r, q["attesi"]) for r in risultati]
        riga = {"id": q["id"], "domanda": q["domanda"], "risultati": risultati,
                "top1": esiti[0], "top3": any(esiti),
                "top1_direttiva": risultati[0]["direttiva"] in {a["direttiva"] for a in q["attesi"]}}
        righe_p.append(riga)
        attesa = " o ".join(f"d{a['direttiva']} p{','.join(map(str, a['pagine']))}" for a in q["attesi"])
        trovati = "  ".join(f"{'*' if e else ' '}d{r['direttiva']}/p{r['pagina']} {r['punteggio']:.2f}"
                            for r, e in zip(risultati, esiti))
        stato = "TOP1" if riga["top1"] else ("top3" if riga["top3"] else "MISS")
        print(f"  {q['id']} [{stato}] {q['domanda'][:55]:55} atteso {attesa:22} -> {trovati}")

    righe_f = []
    if con_fuori_tema:
        print("\nDomande fuori tema (punteggio massimo, piu' basso = meglio)")
    for q in domande.get("fuori_tema", []):
        risultati = cerca(coll, args.modello, pref_query, q["domanda"])
        righe_f.append({"id": q["id"], "domanda": q["domanda"], "risultati": risultati,
                        "max": risultati[0]["punteggio"]})
        print(f"  {q['id']} {q['domanda'][:55]:55} max {risultati[0]['punteggio']:.2f} "
              f"(d{risultati[0]['direttiva']}/p{risultati[0]['pagina']})")

    if not righe_p:  # file con sole domande fuori tema (es. eval_fuori_tema_extra.json)
        massimi = {r["id"]: r["max"] for r in righe_f}
        piu_alta = max(righe_f, key=lambda r: r["max"])
        sintesi = {
            "modello": args.modello, "prefisso_doc": pref_doc, "prefisso_query": pref_query,
            "domande": args.domande.name,
            "punteggio_max_fuori_tema": piu_alta["max"],
            "punteggio_medio_fuori_tema": round(statistics.mean(massimi.values()), 3),
            "punteggio_per_domanda": massimi,
            "fuori_tema_piu_alta": {"id": piu_alta["id"], "domanda": piu_alta["domanda"], "punteggio": piu_alta["max"]},
        }
        print(f"\n=== SINTESI ({args.modello}, {args.domande.name}): solo fuori tema\n"
              f"punteggio max {piu_alta['max']:.3f} ({piu_alta['id']}), medio {sintesi['punteggio_medio_fuori_tema']:.3f}")
        prefisso_file = "produzione_" if args.collezione_produzione else ""
        uscita = args.uscita or CARTELLA_RISULTATI / f"{prefisso_file}{nome_collezione(args.modello)}_{args.domande.stem}.json"
        uscita.parent.mkdir(parents=True, exist_ok=True)
        uscita.write_text(json.dumps({"sintesi": sintesi, "pertinenti": [], "fuori_tema": righe_f},
                                     ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nRisultati salvati in {uscita}")
        return

    n = len(righe_p)
    top1_pert = [r["risultati"][0]["punteggio"] for r in righe_p]
    sintesi = {
        "modello": args.modello, "prefisso_doc": pref_doc, "prefisso_query": pref_query,
        "domande": args.domande.name,
        "top1": sum(r["top1"] for r in righe_p) / n,
        "top3": sum(r["top3"] for r in righe_p) / n,
        "top1_direttiva": sum(r["top1_direttiva"] for r in righe_p) / n,
        "punteggio_top1_pertinenti_min": min(top1_pert),
        "punteggio_top1_pertinenti_medio": round(statistics.mean(top1_pert), 3),
        "punteggio_top1_per_domanda": {r["id"]: r["risultati"][0]["punteggio"] for r in righe_p},
        "tempo_costruzione_s": tempo_costruzione,
        "errori_top1": [{"id": r["id"], "domanda": r["domanda"], "in_top3": r["top3"],
                         "primo": f"d{r['risultati'][0]['direttiva']}/p{r['risultati'][0]['pagina']} "
                                  f"{r['risultati'][0]['sezione'][:50]}"}
                        for r in righe_p if not r["top1"]],
    }
    print(f"""
=== SINTESI ({args.modello}, {args.domande.name})
top-1 corretto:          {sum(r['top1'] for r in righe_p)}/{n}  ({sintesi['top1']:.0%})
top-3 corretto:          {sum(r['top3'] for r in righe_p)}/{n}  ({sintesi['top3']:.0%})
top-1 direttiva giusta:  {sum(r['top1_direttiva'] for r in righe_p)}/{n}  ({sintesi['top1_direttiva']:.0%})
punteggio top-1 pertinenti: min {sintesi['punteggio_top1_pertinenti_min']:.2f}, medio {sintesi['punteggio_top1_pertinenti_medio']:.2f}
tempo di costruzione: {f'{tempo_costruzione} s' if tempo_costruzione is not None else 'non misurato (collezione già esistente)'}""")

    if con_fuori_tema:  # margine e soglia solo con le domande fuori tema (lista congelata)
        max_fuori = max(r["max"] for r in righe_f)
        sintesi.update({
            "punteggio_max_fuori_tema": max_fuori,
            "punteggio_medio_fuori_tema": round(statistics.mean(r["max"] for r in righe_f), 3),
            "pertinenti_sopra_max_fuori_tema": sum(p > max_fuori for p in top1_pert),
            "margine": round(min(top1_pert) - max_fuori, 3),
        })
        calibrazione = calibra_soglia(top1_pert, [r["max"] for r in righe_f])
        calibrazione["pertinenti_scartate_id"] = [r["id"] for r in righe_p
                                                  if r["risultati"][0]["punteggio"] < calibrazione["soglia"]]
        calibrazione["fuori_tema_accettate_id"] = [r["id"] for r in righe_f if r["max"] >= calibrazione["soglia"]]
        sintesi["soglia_calibrata"] = calibrazione
        print(f"""punteggio max fuori tema:   max {max_fuori:.2f}, medio {sintesi['punteggio_medio_fuori_tema']:.2f}
pertinenti con top-1 > max fuori tema (separabili con una soglia): {sintesi['pertinenti_sopra_max_fuori_tema']}/{n}
margine (min pertinenti - max fuori tema): {sintesi['margine']:+.3f}
soglia calibrata: {calibrazione['soglia']} -> pertinenti scartate {calibrazione['pertinenti_scartate']} {calibrazione['pertinenti_scartate_id']}, fuori tema accettate {calibrazione['fuori_tema_accettate']} {calibrazione['fuori_tema_accettate_id']}""")
    else:
        print("(nessuna domanda fuori tema nel file: margine e soglia non calcolati)")

    CARTELLA_RISULTATI.mkdir(exist_ok=True)
    prefisso_file = "produzione_" if args.collezione_produzione else ""
    suffisso = "" if args.domande.resolve() == PERCORSO_DOMANDE.resolve() else f"_{args.domande.stem}"
    uscita = args.uscita or CARTELLA_RISULTATI / f"{prefisso_file}{nome_collezione(args.modello)}{suffisso}.json"
    uscita.parent.mkdir(parents=True, exist_ok=True)
    uscita.write_text(json.dumps({"sintesi": sintesi, "pertinenti": righe_p, "fuori_tema": righe_f},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRisultati salvati in {uscita}")


if __name__ == "__main__":
    main()
