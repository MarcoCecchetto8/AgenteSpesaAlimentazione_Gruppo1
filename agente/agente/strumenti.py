"""Client MCP, esiti e sintesi degli strumenti (COM-03, COM-06, spec § 10.1).

Una sessione MCP per richiesta verso ciascun server; il grafo vede solo la classe
`Strumenti` (elenco per il modello + `esegui`). Gli errori degli strumenti non
sollevano mai eccezioni: diventano un `EsitoStrumento` con esito "errore".
"""
import asyncio
import json
import logging
import re
import unicodedata
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from typing import AsyncIterator, Literal

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from agente.config import Config
from agente.fonti import etichetta

log = logging.getLogger(__name__)

TIMEOUT_APERTURA_S = 5      # apertura + initialize + list_tools di un server
MAX_SINTESI = 300           # caratteri di `risultato_sintesi`

# Strumenti attesi da ciascun server: se il server non risponde, finiscono in `non_disponibili`.
ATTESI_PRODOTTI = ["cerca_prodotto", "verifica_allergeni", "confronta_prodotti"]
ATTESI_LINEE_GUIDA = ["cerca_linee_guida"]


@dataclass
class EsitoStrumento:
    esito: Literal["ok", "vuoto", "errore"]
    per_modello: str              # testo che torna al modello
    sintesi: str | None           # `risultato_sintesi` per l'app (None se errore)
    errore: str | None            # messaggio se esito == "errore"
    passaggi: list[dict] = field(default_factory=list)  # risultati di cerca_linee_guida


# Promemoria in fondo ai risultati per il modello (spec § 5.12); l'app non li vede.
PROMEMORIA_NUMERI = ("Se nella risposta usi numeri, riportali come sono scritti in questi passaggi: "
                     "non calcolare e non convertire (per esempio minuti in passi). "
                     "Cita i passaggi che usi con [direttiva N, pag. P].")
PROMEMORIA_PATOLOGIA = ("L'utente ha nominato una patologia: rispondi solo con i dati degli strumenti e, "
                        "per la patologia, rinvia al medico o a un dietista, senza consigli alimentari.")

PROMEMORIA_ALLERGENE = ("Un prodotto con un allergene presente o in tracce non è adatto a chi ha "
                        "dichiarato quell'allergene: non consigliarlo e non presentarlo come sicuro.")

# In fondo a ogni risultato (spec rifiniture § 5.15): gpt-oss-20b copiava il JSON e scriveva in inglese.
PROMEMORIA_LINGUA = ("Rispondi all'utente in italiano, con frasi e tabelle Markdown, "
                     "senza copiare il risultato così com'è.")

# Minuscole e senza accenti. Allergie, intolleranze e celiachia non ci sono: le gestisce verifica_allergeni.
PAROLE_PATOLOGIE = ("gastrite", "reflusso", "ulcera", "colite", "diabete", "diabetico", "diabetica",
                    "ipertensione", "iperteso", "ipertesa", "colesterolo alto", "ipercolesterolemia",
                    "pressione alta",
                    "intestino irritabile", "colon irritabile", "insufficienza renale", "gotta")
_RE_PATOLOGIE = re.compile(r"\b(?:" + "|".join(PAROLE_PATOLOGIE) + r")\b")


def schema_openai(nome: str, descrizione: str, input_schema: dict) -> dict:
    """Strumento MCP nel formato `tools` dell'API compatibile con OpenAI."""
    return {"type": "function",
            "function": {"name": nome, "description": descrizione, "parameters": input_schema}}


# --- Testo per il modello -------------------------------------------------
# Righe di testo in italiano, non JSON: con il JSON gpt-oss-20b incollava il risultato
# nella risposta (spec rifiniture § 5.15). I numeri restano scritti come nei dati.

UNITA_VALORI = "per 100 g (per 100 ml nelle bevande)"
VALORI = {"energia_kcal": ("energia", "kcal"), "grassi_g": ("grassi", "g"), "zuccheri_g": ("zuccheri", "g"),
          "sale_g": ("sale", "g"), "proteine_g": ("proteine", "g")}   # campo -> (nome, unità)


def _intestazione(p: dict) -> str:
    """«Skyr · Danone · codice a barre 3033490004743»; la marca solo se c'è."""
    parti = [p["nome"]] + ([p["marca"]] if p.get("marca") else []) + [f"codice a barre {p['codice_a_barre']}"]
    return " · ".join(parti)


def _righe_prodotto(p: dict) -> list[str]:
    """Due righe per prodotto: chi è, poi i valori per 100 g."""
    nutriscore = p["nutriscore"].upper() if p.get("nutriscore") else "non disponibile"
    valori = ", ".join(f"{nome} (dato assente)" if p["valori_100g"][campo] is None
                       else f"{nome} {p['valori_100g'][campo]} {unita}"
                       for campo, (nome, unita) in VALORI.items())
    return [f"- {_intestazione(p)} · categoria {p.get('categoria') or 'non indicata'} · Nutri-Score {nutriscore}",
            f"  valori {UNITA_VALORI}: {valori}"]


def _testo_ricerca(dati: dict) -> list[str] | None:
    righe = []
    if dati.get("categoria_ignorata"):
        righe.append(dati.get("nota") or f"Nessun prodotto nella categoria «{dati['categoria_ignorata']}»: "
                                          "ricerca ripetuta su tutte le categorie.")
    if dati["esito"] == "vuoto":
        return righe + [dati["motivo"] + "."]
    if dati["esito"] == "troppe_corrispondenze":
        righe.append(f"Prodotti trovati: {dati['numero']}, troppi da elencare. {dati['motivo']}. Alcuni esempi:")
        return righe + [f"- {esempio}" for esempio in dati["esempi"]]
    if dati["esito"] == "ok":
        righe.append(f"Prodotti trovati: {len(dati['prodotti'])}.")
        return righe + [riga for p in dati["prodotti"] for riga in _righe_prodotto(p)]
    return None


def _testo_allergeni(dati: dict) -> list[str] | None:
    if dati["esito"] != "ok":
        return None
    righe = [f"Verifica degli allergeni di {_intestazione(dati)}"]
    for a in dati["allergeni"]:
        dettagli = "; ".join(f"{etichetta} {a[campo]}" for campo, etichetta in
                             (("verificato_come", "verificato come"), ("campo", "campo"), ("motivo", "motivo:"))
                             if a.get(campo))
        riga = f"- {a['richiesto']}: {a['esito']}" + (f" ({dettagli})" if dettagli else "")
        righe.append(riga + (f". Spiegazione: {a['spiegazione']}" if a.get("spiegazione") else ""))
    return righe


def _chi(codice: str, nomi: dict) -> str:
    """«Skyr (3033490004743)»: il codice tra parentesi non si attacca ad altre cifre (`codici_visti`)."""
    return f"{nomi[codice]} ({codice})"


def _esclusi(esclusi: list[dict], nomi: dict) -> str:
    if not esclusi:
        return ""
    return "; esclusi: " + ", ".join(f"{_chi(e['codice_a_barre'], nomi)} per {e['motivo']}" for e in esclusi)


def _testo_confronto(dati: dict) -> list[str] | None:
    if dati["esito"] != "ok":
        return None
    nomi = {p["codice_a_barre"]: p["nome"] for p in dati["prodotti"]}
    righe = [f"Prodotti confrontati: {len(dati['prodotti'])}."]
    righe += [riga for p in dati["prodotti"] for riga in _righe_prodotto(p)]
    righe.append(f"Confronto calcolato dallo strumento, valori {dati['unita']}:")
    for campo, (nome, unita) in VALORI.items():
        c = dati["confronto"][campo]
        if c["minimo"] is None:
            riga = f"- {nome}: non confrontabile, servono almeno due valori"
        else:
            minimo, massimo = c["minimo"], c["massimo"]
            riga = (f"- {nome}: minimo {_chi(minimo['codice_a_barre'], nomi)} con {minimo['valore']} {unita}, "
                    f"massimo {_chi(massimo['codice_a_barre'], nomi)} con {massimo['valore']} {unita}, "
                    f"differenza {c['differenza']} {unita}")
        righe.append(riga + _esclusi(c["esclusi"], nomi))
    ns = dati["confronto"]["nutriscore"]
    ordine = ", ".join(_chi(codice, nomi) for codice in ns["ordine"]) or "nessuno"
    righe.append(f"- Nutri-Score dal migliore al peggiore: {ordine}" + _esclusi(ns["esclusi"], nomi))
    return righe


TESTI_PRODOTTI = {"cerca_prodotto": _testo_ricerca, "verifica_allergeni": _testo_allergeni,
                  "confronta_prodotti": _testo_confronto}


def per_modello(nome: str, dati: dict) -> str:
    """Risultato per il modello: righe di testo; JSON compatto solo per forme inattese."""
    if nome == "cerca_linee_guida":
        if dati.get("esito") == "vuoto":
            return dati.get("motivo") or "Nessun passaggio pertinente."
        righe = [f"{etichetta(r['direttiva'], r['pagina'])} {r['sezione']} — {r['testo']}"
                 for r in dati.get("risultati", [])]
        return "\n".join(righe + [PROMEMORIA_NUMERI])
    try:
        righe = TESTI_PRODOTTI[nome](dati)
    except (KeyError, TypeError, AttributeError):   # strumento o forma inattesi: mai un crash
        righe = None
    testo = "\n".join(righe) if righe else json.dumps(dati, ensure_ascii=False, separators=(",", ":"))
    if nome == "verifica_allergeni" and dati.get("esito") == "ok" and any(
            a.get("esito") in ("presente", "tracce") for a in dati.get("allergeni", [])):
        testo += "\n" + PROMEMORIA_ALLERGENE
    return testo


def _normalizza(testo: str) -> str:
    """Minuscole e senza accenti («diabètico» -> «diabetico»)."""
    scomposto = unicodedata.normalize("NFD", testo.lower())
    return "".join(c for c in scomposto if not unicodedata.combining(c))


def nomina_patologia(messaggi: list[dict]) -> bool:
    """Vero se un messaggio dell'utente (anche di turni precedenti) nomina una patologia dell'elenco."""
    return any(m.get("role") == "user" and isinstance(m.get("content"), str)
               and _RE_PATOLOGIE.search(_normalizza(m["content"]))
               for m in messaggi)


def con_promemoria(esito: EsitoStrumento, testo: str) -> EsitoStrumento:
    """Copia dell'esito con il promemoria in fondo al testo per il modello; il resto resta com'è."""
    return replace(esito, per_modello=esito.per_modello + "\n" + testo)


# --- Sintesi per l'app ------------------------------------------------------

def _tronca(testo: str) -> str:
    return testo if len(testo) <= MAX_SINTESI else testo[:MAX_SINTESI - 1] + "…"


def _riga_prodotto(p: dict) -> str:
    parti = [p["nome"]] + ([p["marca"]] if p.get("marca") else []) + [p["codice_a_barre"]]
    return " · ".join(parti)


def sintesi(nome: str, dati: dict, argomenti: dict | None = None) -> str:
    """`risultato_sintesi` (spec § 10.1). `argomenti` serve solo per citare la ricerca nei casi vuoto/troppe."""
    argomenti = argomenti or {}
    esito = dati.get("esito")
    if nome == "cerca_prodotto" and dati.get("categoria_ignorata"):
        # Ricerca ripetuta dal server su tutte le categorie: si dice, come per le linee guida.
        resto = {k: v for k, v in dati.items() if k != "categoria_ignorata"}
        return _tronca(f"categoria {dati['categoria_ignorata']}: nessun prodotto; "
                       f"su tutte: {sintesi(nome, resto, argomenti)}")
    if nome == "cerca_prodotto":
        cercato = argomenti.get("nome") or argomenti.get("codice_a_barre") or ""
        if esito == "vuoto":
            return _tronca(f"nessun prodotto per «{cercato}»" if cercato else "nessun prodotto")
        if esito == "troppe_corrispondenze":
            return _tronca(f"{dati['numero']} corrispondenze per «{cercato}»: serve precisare")
        prodotti = dati["prodotti"]
        return _tronca(f"{len(prodotti)} prodotti: " + "; ".join(_riga_prodotto(p) for p in prodotti))
    if nome == "verifica_allergeni":
        voci = "; ".join(f"{a['richiesto']} → {a['esito']}" for a in dati["allergeni"])
        return _tronca(f"{dati['nome']} · {dati['codice_a_barre']}: {voci}")
    if nome == "confronta_prodotti":
        prodotti = dati["prodotti"]
        elenco = "; ".join(f"{p['nome']} · {p['codice_a_barre']}" for p in prodotti)
        return _tronca(f"confronto di {len(prodotti)} prodotti: {elenco}")
    if nome == "cerca_linee_guida":
        if esito == "vuoto":
            return "nessun passaggio pertinente"
        risultati = dati["risultati"]
        elenco = ", ".join(f"dir. {r['direttiva']} p. {r['pagina']}" for r in risultati)
        parola = "passaggio" if len(risultati) == 1 else "passaggi"
        return _tronca(f"{len(risultati)} {parola}: {elenco}")
    return _tronca("risultato ricevuto")


# --- Esiti ----------------------------------------------------------------

def _errore(codice: str, messaggio: str, testo_errore: str) -> EsitoStrumento:
    """Esito di errore: al modello «Errore codice: messaggio», all'app `errore`."""
    return EsitoStrumento("errore", f"Errore {codice}: {messaggio}", None, testo_errore, [])


def interpreta(nome: str, testo: str, is_error: bool, argomenti: dict | None = None) -> EsitoStrumento:
    """Tabella esiti del § 10.1: ok / vuoto / errore (testo JSON o libero, anche dell'SDK)."""
    try:
        dati = json.loads(testo)
    except ValueError:
        dati = None
    if not isinstance(dati, dict):
        dati = None

    if is_error:
        if dati is not None and dati.get("messaggio"):
            messaggio = str(dati["messaggio"])[:300]
            return _errore(dati.get("codice") or "errore_strumento", messaggio, messaggio)
        libero = testo.strip()[:300]
        return _errore("errore_strumento", libero, libero)

    esito = dati.get("esito") if dati is not None else None
    if esito not in ("ok", "vuoto", "troppe_corrispondenze"):
        return _errore("risposta_non_leggibile", "La risposta dello strumento non è leggibile.",
                       "risposta dello strumento non leggibile")
    passaggi = dati.get("risultati", []) if nome == "cerca_linee_guida" and esito == "ok" else []
    return EsitoStrumento("ok" if esito == "ok" else "vuoto", per_modello(nome, dati),
                          sintesi(nome, dati, argomenti), None, passaggi)


# --- Codici a barre: solo da cerca_prodotto o dall'utente (prompt, COM-06) -------

# Strumento -> argomento con i codici. Un codice che non compare nei messaggi dell'utente,
# nei risultati degli strumenti o nelle risposte dei turni precedenti è stato inventato
# dal modello (fase 2 del Task 14): la chiamata non parte e il modello riceve un errore
# che gli dice come correggersi.
ARGOMENTO_CODICI = {"verifica_allergeni": "codice_a_barre", "confronta_prodotti": "codici_a_barre"}
ERRORE_CODICE = "codice a barre non ottenuto da cerca_prodotto né dall'utente"


def _cifre(testo: str) -> str:
    return re.sub(r"\D", "", testo)


def codici_visti(messaggi: list[dict]) -> set[str]:
    """Sequenze di cifre scritte dall'utente, restituite dagli strumenti o nelle risposte già date.

    Escluse le chiamate del modello (assistant con tool_calls, testo compreso) e il prompt.
    Spazi, trattini e punti tra due cifre si ignorano: «8076 8095 73252» vale «8076809573252».
    """
    visti: set[str] = set()
    for m in messaggi:
        ruolo = m.get("role")
        if ruolo not in ("user", "tool", "assistant") or (ruolo == "assistant" and m.get("tool_calls")):
            continue
        testo = m.get("content")
        if isinstance(testo, str):
            visti.update(re.findall(r"\d+", re.sub(r"(?<=\d)[ \-.](?=\d)", "", testo)))
    return visti


def codici_non_visti(nome: str, argomenti: dict, visti: set[str]) -> list[str]:
    """Codici degli argomenti che non compaiono tra quelli visti (anche quelli senza cifre).

    Argomenti mancanti o del tipo sbagliato li giudica lo strumento, con i suoi errori.
    """
    campo = ARGOMENTO_CODICI.get(nome)
    valore = argomenti.get(campo) if campo else None
    if campo == "codice_a_barre":
        codici = [valore] if isinstance(valore, str) else []
    else:
        codici = valore if isinstance(valore, list) else []
    mancanti = []
    for codice in codici:
        cifre = _cifre(str(codice))
        if not cifre or cifre not in visti:
            mancanti.append(cifre or str(codice).strip())
    return mancanti


def codice_non_ottenuto(codici: list[str]) -> EsitoStrumento:
    elenco = ", ".join(codici)
    return _errore("codice_non_ottenuto",
                   f"Il codice a barre {elenco} non viene da cerca_prodotto né dall'utente: non inventarlo. "
                   "Cerca prima il prodotto per nome con cerca_prodotto e usa il codice che restituisce.",
                   ERRORE_CODICE)


ANNUNCIO_RICERCA_ALLARGATA = ("Nessun passaggio pertinente nella direttiva {direttiva}: "
                              "ricerca ripetuta su tutte le linee guida.")


def allarga_ricerca(direttiva: str, seconda: EsitoStrumento) -> EsitoStrumento:
    """Esito della ricerca ripetuta senza filtro: dice al modello e all'app che il filtro non trovava nulla."""
    if seconda.esito == "errore":
        return seconda
    annuncio = ANNUNCIO_RICERCA_ALLARGATA.format(direttiva=direttiva)
    return EsitoStrumento(
        seconda.esito, annuncio + "\n" + seconda.per_modello,
        _tronca(f"direttiva {direttiva}: nessun passaggio; su tutte: {seconda.sintesi}"),
        None, seconda.passaggi)


# --- Strumenti usati dal grafo -------------------------------------------------

class Strumenti:
    """Strumenti offerti al modello per una richiesta (sessioni MCP già aperte)."""

    def __init__(self, tools_openai: list[dict], non_disponibili: list[str],
                 sessioni: dict[str, ClientSession] | None = None, timeout_s: float = 30):
        self.tools_openai = tools_openai
        self.non_disponibili = non_disponibili
        self._sessioni = sessioni or {}   # nome strumento -> sessione del suo server
        self._timeout_s = timeout_s

    async def esegui(self, nome: str, argomenti_json: str) -> EsitoStrumento:
        """Esegue una chiamata; non solleva mai eccezioni per errori dello strumento."""
        try:
            argomenti = json.loads(argomenti_json)
        except ValueError:
            argomenti = None
        if not isinstance(argomenti, dict):
            return _errore("argomenti_non_validi",
                           "Argomenti non validi: devono essere un oggetto JSON.", "argomenti non validi")
        esito = await self._chiama(nome, argomenti)
        if nome == "cerca_linee_guida" and esito.esito == "vuoto" and argomenti.get("direttiva") is not None:
            # Filtro sbagliato = falso «le linee guida non lo dicono»: si ripete una volta sola senza filtro.
            direttiva = str(argomenti["direttiva"])
            senza_filtro = {k: v for k, v in argomenti.items() if k != "direttiva"}
            seconda = await self._chiama(nome, senza_filtro)
            log.info("cerca_linee_guida: nessun passaggio con la direttiva %s, "
                     "ricerca ripetuta senza filtro (esito %s)", direttiva, seconda.esito)
            return allarga_ricerca(direttiva, seconda)
        return esito

    async def _chiama(self, nome: str, argomenti: dict) -> EsitoStrumento:
        """Una chiamata allo strumento sulla sua sessione MCP, con tutti i casi d'errore."""
        sessione = self._sessioni.get(nome)
        if sessione is None:
            return _errore("strumento_non_disponibile",
                           f"Lo strumento {nome} non è disponibile.", "strumento non disponibile")
        try:
            risultato = await asyncio.wait_for(sessione.call_tool(nome, argomenti), self._timeout_s)
        except asyncio.TimeoutError:
            return _errore("timeout_strumento", "Lo strumento non ha risposto in tempo.",
                           "lo strumento non ha risposto in tempo")
        except Exception as eccezione:
            log.warning("Chiamata a %s fallita: %s", nome, type(eccezione).__name__)
            log.debug("Dettaglio", exc_info=True)
            return _errore("errore_strumento", "Lo strumento non è raggiungibile.",
                           "lo strumento non è raggiungibile")
        testo = "".join(c.text for c in risultato.content if getattr(c, "type", "") == "text")
        try:
            return interpreta(nome, testo, bool(risultato.isError), argomenti)
        except (KeyError, TypeError, ValueError, AttributeError) as eccezione:
            # Risultato con forma inattesa (es. campo mancante): errore dichiarato, mai un crash (COM-06).
            log.warning("Risultato di %s non leggibile: %s", nome, type(eccezione).__name__)
            log.debug("Dettaglio", exc_info=True)
            return _errore("risposta_non_leggibile", "La risposta dello strumento non è leggibile.",
                           "risposta dello strumento non leggibile")


# --- Apertura delle sessioni ---------------------------------------------------

async def _tieni_sessione(url: str, risultato: asyncio.Future, fermati: asyncio.Event) -> None:
    """Task di un server: apre la sessione, la tiene aperta fino a `fermati`, poi la chiude.

    Apertura e chiusura avvengono nello stesso task perché il trasporto usa gli scope di
    cancellazione di anyio, che vanno chiusi dal task che li ha aperti.
    In `risultato` finisce (sessione, strumenti) oppure None se il server non risponde.
    """
    try:
        async with streamable_http_client(url) as (lettura, scrittura, _):
            async with ClientSession(lettura, scrittura) as sessione:
                async with asyncio.timeout(TIMEOUT_APERTURA_S):
                    await sessione.initialize()
                    elenco = await sessione.list_tools()
                risultato.set_result((sessione, elenco.tools))
                await fermati.wait()
    except Exception as eccezione:  # server spento, timeout, protocollo: si va avanti senza
        log.warning("Server MCP %s non disponibile: %s", url, type(eccezione).__name__)
        log.debug("Dettaglio", exc_info=True)
    finally:
        if not risultato.done():
            risultato.set_result(None)


@asynccontextmanager
async def apri_strumenti(config: Config) -> AsyncIterator[Strumenti]:
    """Apre in parallelo le sessioni dei due server; all'uscita le chiude tutte. Non solleva se un server è giù."""
    server = [(config.mcp_prodotti_url, ATTESI_PRODOTTI), (config.mcp_linee_guida_url, ATTESI_LINEE_GUIDA)]
    fermati = asyncio.Event()
    risultati = [asyncio.get_running_loop().create_future() for _ in server]
    task = [asyncio.create_task(_tieni_sessione(url, ris, fermati))
            for (url, _), ris in zip(server, risultati)]
    try:
        tools_openai: list[dict] = []
        non_disponibili: list[str] = []
        sessioni: dict[str, ClientSession] = {}
        for (_, attesi), ris in zip(server, risultati):
            aperto = await ris
            if aperto is None:
                non_disponibili += attesi
                continue
            sessione, elenco = aperto
            for tool in elenco:
                tools_openai.append(schema_openai(tool.name, tool.description or "", tool.inputSchema))
                sessioni[tool.name] = sessione
            non_disponibili += [n for n in attesi if n not in sessioni]
        yield Strumenti(tools_openai, non_disponibili, sessioni, config.timeout_strumento_s)
    finally:
        # Ogni task chiude la propria sessione appena riceve `fermati`; un server giù non blocca l'altro.
        fermati.set()
        try:
            await asyncio.wait_for(asyncio.gather(*task, return_exceptions=True), TIMEOUT_APERTURA_S)
        except asyncio.TimeoutError:
            log.warning("Chiusura delle sessioni MCP troppo lenta: si prosegue")
