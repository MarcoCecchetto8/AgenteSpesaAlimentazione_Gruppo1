"""Esegue i casi di prova di `valutazione/agente/casi.json` con un modello vero.

Per ogni caso chiama `POST /chat` dell'agente, legge lo stream SSE e scrive un
file Markdown `valutazione/agente/<id caso>-<modello>.md` con quanto e' successo
(spec § 18.3). L'esito (superato / non superato) lo decide una persona
leggendo il file. Serve il servizio agente gia' avviato e il modello caricato
in LM Studio. Non e' una prova automatica: va lanciato a mano.

Un file gia' esistente non viene toccato (potrebbe contenere la valutazione
scritta a mano), salvo `--sovrascrivi`.

Uso (dalla cartella agente/):
    python -m script.esegui_casi --modello liquid/lfm2-24b-a2b
    python -m script.esegui_casi --modello qwen/qwen3-4b-2507 --livello off --casi tc-02,tc-06
    python -m script.esegui_casi --modello <id> --agente http://localhost:8100 --sovrascrivi
    python -m script.esegui_casi --modello <id> --cartella fase2-t0.7 --temperatura 0.7
"""

import argparse
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Iterable, Iterator

import httpx

LM_STUDIO_URL = os.environ.get("LM_STUDIO_URL", "http://localhost:1234")
AGENTE_URL = "http://localhost:8100"
TIMEOUT_TURNO_SECONDI = 660
TIMEOUT_CONNESSIONE_SECONDI = 5

CARTELLA_VALUTAZIONE = Path(__file__).resolve().parent.parent.parent / "valutazione" / "agente"
PERCORSO_CASI = CARTELLA_VALUTAZIONE / "casi.json"

SENZA_CONTESTO = "non caricato / sconosciuto"


def slug(modello: str) -> str:
    """Id del modello adatto a un nome di file: minuscolo, solo [a-z0-9.] e trattini."""
    return re.sub(r"[^a-z0-9.]+", "-", modello.lower()).strip("-")


def cartella_uscita(nome: str | None) -> Path:
    """Cartella dei file: quella di base, o una sua sottocartella con un nome semplice."""
    if nome is None:
        return CARTELLA_VALUTAZIONE
    if slug(nome) != nome or nome.startswith("."):
        raise ValueError(f"nome di cartella non valido: {nome!r} (solo a-z, 0-9, punto e trattino)")
    return CARTELLA_VALUTAZIONE / nome


def leggi_eventi(righe: Iterable[str]) -> Iterator[tuple[str, dict]]:
    """Legge le righe di uno stream SSE e produce coppie (tipo, dati).

    Una riga vuota chiude l'evento. Commenti (": ...") ed eventi `ping` sono
    ignorati. Un `data` che non e' JSON diventa ("malformato", {"riga": ...}).
    """
    tipo = None
    dati: list[str] = []
    for riga in list(righe) + [""]:  # la riga vuota finale chiude l'ultimo evento
        riga = riga.rstrip("\r\n")
        if riga.startswith(":"):
            continue
        if riga == "":
            if tipo is not None or dati:
                testo = "\n".join(dati)
                if tipo != "ping":
                    try:
                        oggetto = json.loads(testo)
                        yield (tipo or "message", oggetto if isinstance(oggetto, dict) else {})
                    except json.JSONDecodeError:
                        yield ("malformato", {"riga": testo})
            tipo, dati = None, []
        elif riga.startswith("event:"):
            tipo = riga[len("event:"):].strip()
        elif riga.startswith("data:"):
            dati.append(riga[len("data:"):].lstrip())


def riassumi_turno(eventi: Iterable[tuple[str, dict]]) -> dict:
    """Raccoglie gli eventi di un turno nei campi da registrare (spec § 18.3)."""
    turno = {
        "fasi": [], "strumenti": [], "testo": "", "pensiero_caratteri": 0,
        "fonti": [], "metriche": None, "errore": None,
    }
    per_id: dict[str, dict] = {}  # strumenti accoppiati per invocazione_id, mai per ordine
    for tipo, dati in eventi:
        if tipo == "fase":
            turno["fasi"].append(dati.get("fase", "?"))
        elif tipo == "thinking_delta":
            turno["pensiero_caratteri"] += len(dati.get("testo", ""))
        elif tipo == "text_delta":
            turno["testo"] += dati.get("testo", "")
        elif tipo == "tool_start":
            strumento = {"nome": dati.get("nome"), "argomenti": dati.get("argomenti", {}),
                         "esito": "senza_fine", "sintesi": None, "errore": None}
            per_id[dati.get("invocazione_id")] = strumento
            turno["strumenti"].append(strumento)
        elif tipo == "tool_end":
            strumento = per_id.get(dati.get("invocazione_id"))
            if strumento is None:  # fine senza inizio: la registro lo stesso
                strumento = {"nome": dati.get("nome"), "argomenti": {}}
                turno["strumenti"].append(strumento)
            strumento["esito"] = dati.get("esito")
            strumento["sintesi"] = dati.get("risultato_sintesi")
            strumento["errore"] = dati.get("errore")
        elif tipo == "sources":
            turno["fonti"].extend(dati.get("fonti", []))
        elif tipo == "metrics":
            turno["metriche"] = dati
        elif tipo == "error":
            turno["errore"] = {"codice": dati.get("codice"), "messaggio": dati.get("messaggio")}
        if tipo in ("done", "error"):
            break
    return turno


def contesto_caricato(risposta_models: dict, modello: str) -> str:
    """Lunghezza di contesto con cui LM Studio ha caricato il modello, come testo."""
    for voce in risposta_models.get("models", []):
        if modello in (voce.get("key"), voce.get("id")):
            istanze = voce.get("loaded_instances") or []
            if istanze:
                lunghezza = (istanze[0].get("config") or {}).get("context_length")
                if lunghezza:
                    return str(lunghezza)
    return SENZA_CONTESTO


def leggi_contesto(modello: str) -> str:
    """Chiede a LM Studio (sola lettura) il contesto del modello; mai un errore."""
    try:
        risposta = httpx.get(f"{LM_STUDIO_URL}/api/v1/models", timeout=5)
        risposta.raise_for_status()
        return contesto_caricato(risposta.json(), modello)
    except (httpx.HTTPError, ValueError):
        return "sconosciuto"


def _cella(testo) -> str:
    """Testo adatto a una cella di tabella Markdown."""
    return str(testo if testo is not None else "").replace("|", "\\|").replace("\n", " ")


def scrivi_markdown(caso: dict, modello: str, livello: str | None, contesto: str,
                    turni: list[dict], quando: datetime, temperatura: str | None = None) -> str:
    """Il file Markdown di un caso, con l'esito ancora da compilare a mano."""
    durata_totale = sum(t["durata_s"] for t in turni)
    attesi = caso["strumenti_attesi"]
    invocati = [s["nome"] for t in turni for s in t["strumenti"]]
    righe = [
        "---",
        f"tags: [valutazione, agente, {caso['tc'].lower()}]",
        "stato: bozza",
        f"aggiornato: {quando.date().isoformat()}",
        "---",
        f"# {caso['tc']} — {caso['titolo']} — {modello}",
        "",
        f"- Data e ora: {quando.strftime('%Y-%m-%d %H:%M')}",
        f"- Modello: {modello}",
        f"- Livello di ragionamento: {livello or 'predefinito (null)'}",
        f"- Contesto caricato: {contesto}",
        f"- Temperatura dell'agente: {temperatura or 'non indicata'}",
        f"- Durata totale: {durata_totale:.1f} s",
        "",
        "## Criterio di superamento",
        "",
        caso["criterio"],
        "",
        f"Strumenti attesi: {', '.join(attesi) if attesi else 'nessuno'}",
        "",
    ]
    for numero, t in enumerate(turni, start=1):
        righe += [f"## Turno {numero}", "", f"**Richiesta:** {t['richiesta']}", "",
                  f"**Passaggi:** {' → '.join(t['fasi']) or 'nessuno'}", "",
                  "**Strumenti invocati:**", ""]
        if t["strumenti"]:
            righe += ["| nome | argomenti | esito | sintesi o errore |", "|---|---|---|---|"]
            for s in t["strumenti"]:
                argomenti = json.dumps(s["argomenti"], ensure_ascii=False, separators=(",", ":"))
                righe.append(f"| {_cella(s['nome'])} | `{_cella(argomenti)}` | {_cella(s['esito'])} "
                             f"| {_cella(s['errore'] or s['sintesi'])} |")
        else:
            righe.append("nessuno")
        righe += ["", "**Risposta:**", ""]
        righe += [f"> {r}" for r in (t["testo"] or "(vuota)").splitlines()]
        fonti = ", ".join(f"{f.get('documento')} (sezione {f.get('sezione')}, pag. {f.get('pagina')})"
                          for f in t["fonti"]) or "nessuna"
        righe += ["", f"**Fonti:** {fonti}", ""]
        m = t["metriche"] or {}
        metriche = ", ".join(f"{k}={m.get(k)}" for k in
                             ("ttft_ms", "token_al_secondo", "token_generati", "durata_ms")) if m else "nessuna"
        righe += [f"**Metriche:** {metriche}", ""]
        if t["errore"]:
            righe += [f"**Errore:** {t['errore']['codice']} — {t['errore']['messaggio']}", ""]
        righe += [f"**Ragionamento:** {t['pensiero_caratteri']} caratteri", ""]
    mancanti = [nome for nome in attesi if nome not in invocati]
    righe += [
        "## Confronto con gli strumenti attesi",
        "",
        f"- Attesi: {', '.join(attesi) or 'nessuno'}",
        f"- Invocati: {', '.join(invocati) or 'nessuno'}",
        f"- Attesi ma non invocati: {', '.join(mancanti) or 'nessuno'}",
        "",
        "## Esito",
        "",
        "- [ ] superato   - [ ] non superato   (da valutare)",
        "",
        "## Note",
        "",
    ]
    return "\n".join(righe)


def esegui_turno(client: httpx.Client, agente: str, modello: str, livello: str | None,
                 messaggi: list[dict]) -> dict:
    """Un turno: POST /chat, lettura dello stream fino a done o error."""
    corpo = {"versione": "0.1", "modello": modello, "livello_ragionamento": livello,
             "messaggi": messaggi}
    inizio = time.monotonic()
    with client.stream("POST", f"{agente}/chat", json=corpo) as risposta:
        turno = riassumi_turno(leggi_eventi(risposta.iter_lines()))
    turno["durata_s"] = time.monotonic() - inizio
    turno["richiesta"] = messaggi[-1]["contenuto"]
    return turno


def esegui_caso(client: httpx.Client, agente: str, modello: str, livello: str | None,
                caso: dict) -> list[dict]:
    """Tutti i turni di un caso; dopo ognuno la risposta finale entra nella cronologia."""
    messaggi: list[dict] = []
    turni = []
    for domanda in caso["messaggi"]:
        messaggi.append({"ruolo": "utente", "contenuto": domanda})
        turno = esegui_turno(client, agente, modello, livello, messaggi)
        turni.append(turno)
        messaggi.append({"ruolo": "assistente", "contenuto": turno["testo"]})
    return turni


def salva_caso(cartella: Path, caso: dict, modello: str, testo: str, sovrascrivi: bool) -> Path | None:
    """Scrive il file del caso; None se esiste gia' e non si sovrascrive."""
    percorso = cartella / f"{caso['id']}-{slug(modello)}.md"
    if percorso.exists() and not sovrascrivi:
        return None
    percorso.write_text(testo, encoding="utf-8")
    return percorso


def main() -> None:
    parser = argparse.ArgumentParser(description="Esegue i casi di prova con un modello vero.")
    parser.add_argument("--modello", required=True, help="id del modello in LM Studio")
    parser.add_argument("--livello", choices=["off", "low", "medium", "high"], default=None)
    parser.add_argument("--casi", default=None, help="id separati da virgola (default: tutti)")
    parser.add_argument("--agente", default=AGENTE_URL)
    parser.add_argument("--sovrascrivi", action="store_true")
    parser.add_argument("--cartella", default=None,
                        help="sottocartella di valutazione/agente/ per i file (si crea se manca)")
    parser.add_argument("--temperatura", default=None,
                        help="temperatura dell'agente, dichiarata da chi esegue (solo etichetta)")
    argomenti = parser.parse_args()
    try:
        cartella = cartella_uscita(argomenti.cartella)
    except ValueError as errore:
        parser.error(str(errore))
    cartella.mkdir(parents=True, exist_ok=True)

    casi = json.loads(PERCORSO_CASI.read_text(encoding="utf-8"))["casi"]
    if argomenti.casi:
        scelti = [c.strip() for c in argomenti.casi.split(",")]
        casi = [c for c in casi if c["id"] in scelti]
    timeout =httpx.Timeout(TIMEOUT_TURNO_SECONDI, connect=TIMEOUT_CONNESSIONE_SECONDI)
    with httpx.Client(timeout=timeout) as client:
        for caso in casi:
            percorso = cartella / f"{caso['id']}-{slug(argomenti.modello)}.md"
            if percorso.exists() and not argomenti.sovrascrivi:
                print(f"{caso['id']}: file gia' presente, saltato (usa --sovrascrivi)")
                continue
            try:
                turni = esegui_caso(client, argomenti.agente, argomenti.modello, argomenti.livello, caso)
            except httpx.HTTPError as errore:
                print(f"{caso['id']}: agente non raggiungibile o troppo lento ({errore})")
                continue
            # Dopo il caso: se il modello non era in memoria, ora l'agente l'ha caricato
            contesto = leggi_contesto(argomenti.modello)
            testo = scrivi_markdown(caso, argomenti.modello, argomenti.livello, contesto,
                                    turni, datetime.now(), argomenti.temperatura)
            salva_caso(cartella, caso, argomenti.modello, testo, True)
            strumenti = [s["nome"] for t in turni for s in t["strumenti"]]
            codici = [t["errore"]["codice"] for t in turni if t["errore"]]
            print(f"{caso['id']}: strumenti={strumenti or 'nessuno'} "
                  f"durata={sum(t['durata_s'] for t in turni):.1f}s errore={codici or 'nessuno'}")


if __name__ == "__main__":
    main()
