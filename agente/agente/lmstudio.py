"""Client di LM Studio e lettura dello stream del modello (spec § 8.2 e § 9, COM-01).

Riferimento: `app/backend/src/ponte.rs`, che legge già lo stream di LM Studio.
- `converti_modelli` e `traduci_livello`: elenco dei modelli e livello di pensiero;
- `LMStudio`: stato e caricamento del modello (API nativa) e avvio della chat
  (API compatibile con OpenAI);
- `leggi_stream`: dai pezzi del modello agli eventi per l'app.
"""
import inspect
import logging
import re
import time
from dataclasses import dataclass
from typing import AsyncIterator, Awaitable, Callable

import httpx
import openai

from agente.errori import ErroreAgente

log = logging.getLogger(__name__)

# Oltre questa lunghezza il testo senza chiamate a strumento è la risposta finale (§ 9.4).
LIMITE_BUFFER = 200

# ---------------------------------------------------------------------------
# Elenco dei modelli (§ 8.2) e livello di ragionamento (§ 9.3)
# ---------------------------------------------------------------------------


def _converti_modello(m: dict) -> dict:
    """Un modello di LM Studio nel formato dell'app; ValueError se è malformato."""
    chiave = m.get("key")
    if not isinstance(chiave, str) or not chiave:
        raise ValueError("chiave mancante")
    nome = m.get("display_name")
    if nome is None:
        nome = chiave  # display_name mancante o null: si usa la chiave
    if not isinstance(nome, str):
        raise ValueError("display_name non è una stringa")
    istanze = m.get("loaded_instances") or []
    if not isinstance(istanze, list):
        raise ValueError("loaded_instances non è una lista")
    capacita = m.get("capabilities") or {}
    if not isinstance(capacita, dict):
        raise ValueError("capabilities non è un oggetto")
    strumenti = capacita.get("trained_for_tool_use")
    if strumenti is None:
        strumenti = False  # mancante o null: falso
    if not isinstance(strumenti, bool):
        raise ValueError("trained_for_tool_use non è un booleano")

    # Ragionamento: solo se LM Studio dà sia i livelli sia il predefinito.
    ragionamento = None
    r = capacita.get("reasoning")
    if isinstance(r, dict):
        livelli = r.get("allowed_options")
        predefinito = r.get("default")
        if (isinstance(livelli, list) and all(isinstance(x, str) for x in livelli)
                and isinstance(predefinito, str)):
            ragionamento = {"livelli": livelli, "predefinito": predefinito}

    return {
        "id": chiave,
        "nome": nome,
        "caricato": len(istanze) > 0,
        "supporta_strumenti": strumenti,
        "ragionamento": ragionamento,
    }


def converti_modelli(risposta_lmstudio: dict) -> list[dict]:
    """Da `GET /api/v1/models` all'elenco per l'app: solo gli LLM.

    Un modello malformato si scarta con una riga di log: inoltrarlo farebbe
    fallire l'intero elenco nell'app.
    """
    modelli = risposta_lmstudio.get("models")
    if not isinstance(modelli, list):
        return []
    risultato = []
    for m in modelli:
        if isinstance(m, dict) and m.get("type") != "llm":
            continue  # embedding e altri tipi
        try:
            if not isinstance(m, dict):
                raise ValueError("non è un oggetto")
            risultato.append(_converti_modello(m))
        except ValueError as e:
            log.warning("Modello di LM Studio scartato (%s)", e)
    return risultato


def traduci_livello(livello: str | None) -> str | None:
    """Livello dell'app → `reasoning_effort` di LM Studio; None = campo omesso (ADR-010)."""
    if livello is None or livello == "on":
        return None  # vale il predefinito del modello
    if livello == "off":
        return "none"
    return livello  # low, medium, high


# ---------------------------------------------------------------------------
# Separatore dei tag <think> (porting di SeparatoreThink in ponte.rs)
# ---------------------------------------------------------------------------


def _coda_che_inizia_il_tag(testo: str, tag: str) -> int:
    """Quanti caratteri finali di `testo` sono l'inizio di `tag` (0 se nessuno)."""
    for n in range(len(tag) - 1, 0, -1):
        if testo.endswith(tag[:n]):
            return n
    return 0


class SeparatoreThink:
    """Divide il testo in pensiero (dentro <think>…</think>) e testo normale.

    I tag possono arrivare spezzati tra due pezzi ("<thi" + "nk>"): per questo
    si tiene da parte la coda che potrebbe essere l'inizio di un tag.
    """

    def __init__(self):
        self.dentro = False
        self.resto = ""

    def aggiungi(self, pezzo: str) -> list[tuple[str, str]]:
        self.resto += pezzo
        usciti: list[tuple[str, str]] = []
        while True:
            tag = "</think>" if self.dentro else "<think>"
            pos = self.resto.find(tag)
            if pos >= 0:
                self._emetti(usciti, self.resto[:pos])
                self.resto = self.resto[pos + len(tag):]
                self.dentro = not self.dentro
                continue
            taglio = len(self.resto) - _coda_che_inizia_il_tag(self.resto, tag)
            self._emetti(usciti, self.resto[:taglio])
            self.resto = self.resto[taglio:]
            return usciti

    def fine(self) -> list[tuple[str, str]]:
        """A fine flusso: quello che resta da parte non era un tag."""
        usciti: list[tuple[str, str]] = []
        self._emetti(usciti, self.resto)
        self.resto = ""
        return usciti

    def _emetti(self, usciti: list[tuple[str, str]], testo: str) -> None:
        if testo:
            usciti.append(("pensiero" if self.dentro else "testo", testo))


# Apertura di un blocco JSON (```json, ``` JSON, ...) e coda che potrebbe esserne l'inizio.
_APERTURA_JSON = re.compile(r"```[ \t]*json", re.IGNORECASE)
_INIZIO_APERTURA = re.compile(r"(?:`{1,2}|```[ \t]*(?:j|js|jso)?)\Z", re.IGNORECASE)


class FiltroJson:
    """Toglie dalla risposta i blocchi ```json … ``` (spec rifiniture § 5.15).

    gpt-oss-20b a volte incolla nella risposta un risultato come blocco JSON: non deve
    arrivare all'utente. Gli altri blocchi di codice e le tabelle passano. Come per
    <think>, i recinti possono arrivare spezzati ("``" + "`json"): si tiene da parte
    solo la coda che potrebbe essere l'inizio di un'apertura. Un blocco mai chiuso
    si toglie fino alla fine.
    """

    def __init__(self):
        self.dentro = False
        self.resto = ""

    def aggiungi(self, pezzo: str) -> str:
        """Il testo che si può già mandare all'utente."""
        self.resto += pezzo
        uscita = ""
        while True:
            if self.dentro:
                pos = self.resto.find("```")
                if pos < 0:
                    self.resto = self.resto[-2:]   # basta per una chiusura spezzata
                    return uscita
                self.resto = self.resto[pos + 3:]
                self.dentro = False
                continue
            apertura = _APERTURA_JSON.search(self.resto)
            if apertura is None:
                coda = _INIZIO_APERTURA.search(self.resto)
                taglio = coda.start() if coda else len(self.resto)
                uscita += self.resto[:taglio]
                self.resto = self.resto[taglio:]
                return uscita
            uscita += self.resto[:apertura.start()]
            self.resto = self.resto[apertura.end():]
            self.dentro = True

    def fine(self) -> str:
        """A fine risposta: la coda tenuta da parte non era un'apertura (se il blocco è aperto, si toglie)."""
        resto, self.resto = self.resto, ""
        return "" if self.dentro else resto

# Inizio della risposta: spazi, «>» e «**» (restano), poi la prima parola.
_PREFISSO = re.compile(r"(?:\s|>|\*\*)*")
_PRIMA_PAROLA = re.compile(r"I(?:['\u2019]\w*)?")
_SECONDA_PAROLA = re.compile(r" +([^\W\d_]+)")


def _maiuscola(testo: str) -> str:
    return re.sub(r"[^\W\d_]", lambda m: m.group().upper(), testo, count=1)


class CorreggiInizio:
    """Toglie la «I» inglese all'inizio della risposta (spec rifiniture § 5.16).

    gpt-oss-20b a volte comincia con «I ho cercato», «I trovato», «I'm intollerante».
    Si guarda solo l'inizio: si trattiene il testo finché non si può decidere (prima e
    seconda parola), poi tutto passa subito, intatto. Va dopo `FiltroJson`, così l'inizio
    è davvero il primo testo che l'utente vede. «I prodotti…» è italiano e non si tocca.
    """

    def __init__(self):
        self.deciso = False
        self.resto = ""

    def aggiungi(self, pezzo: str) -> str:
        if self.deciso:
            return pezzo
        self.resto += pezzo
        uscita = self._decidi(self.resto, finale=False)
        if uscita is None:
            return ""
        self.deciso, self.resto = True, ""
        return uscita

    def fine(self) -> str:
        """Risposta finita prima di poter decidere: si decide con quel che c'è."""
        if self.deciso:
            return ""
        resto, self.resto, self.deciso = self.resto, "", True
        return self._decidi(resto, finale=True)

    def _decidi(self, testo: str, finale: bool) -> str | None:
        """Il testo corretto, oppure None se serve altro testo per decidere."""
        prefisso = _PREFISSO.match(testo).group()
        resto = testo[len(prefisso):]
        if resto in ("", "*"):
            return testo if finale else None
        if resto[0] != "I":
            return testo
        prima = _PRIMA_PAROLA.match(resto).group()
        dopo = resto[len(prima):]
        if dopo == "":
            return testo if finale else None
        if dopo[0] != " " and prima == "I":
            return testo                       # «Il», «In», «Io», «I.»
        if prima in ("I'm", "I\u2019m"):
            if dopo[0].isalnum():
                return testo
            if not dopo.strip() and not finale:
                return None                    # manca la parola da maiuscolizzare
            log.debug("Inizio risposta corretto: tolto «%s»", prima)
            return prefisso + _maiuscola(dopo.lstrip())
        if prima in ("I've", "I\u2019ve"):
            if dopo[0].isalnum():
                return testo
            log.debug("Inizio risposta corretto: «%s» diventa «Ho»", prima)
            return prefisso + "Ho" + dopo
        if prima != "I":
            return testo
        parola = _SECONDA_PAROLA.match(dopo)
        if parola is None:
            return testo if finale or dopo.strip() else None
        if parola.end() == len(dopo) and not finale:
            return None                        # la seconda parola potrebbe continuare
        minuscola = parola.group(1).lower()
        dopo_parola = dopo[parola.end():]
        if minuscola == "have":
            log.debug("Inizio risposta corretto: «I have» diventa «Ho»")
            return prefisso + "Ho" + dopo_parola
        if minuscola in ("ho", "non"):         # «I ho cercato», «I non ho trovato»
            log.debug("Inizio risposta corretto: tolta «I»")
            return prefisso + _maiuscola(dopo.lstrip())
        if minuscola.endswith(("ato", "uto", "ito")):
            log.debug("Inizio risposta corretto: «I» diventa «Ho»")
            return prefisso + "Ho" + dopo
        return testo                           # «I prodotti…» è italiano


# ---------------------------------------------------------------------------
# Client di LM Studio
# ---------------------------------------------------------------------------


@dataclass
class StatoModello:
    esiste: bool
    caricato: bool
    contesto: int | None  # contesto del modello caricato; None se non caricato


def _messaggio_breve(e: openai.APIStatusError) -> str:
    """Il messaggio d'errore di LM Studio (`{"error": {"message": …}}`), al più 200 caratteri."""
    corpo = e.body
    if isinstance(corpo, dict) and isinstance(corpo.get("error"), dict):
        testo = str(corpo["error"].get("message") or e.message)
    elif isinstance(corpo, dict) and isinstance(corpo.get("error"), str):
        testo = corpo["error"]
    else:
        testo = e.message
    return testo[:200]


def _e_contesto_superato(messaggio: str) -> bool:
    # Regola PROVVISORIA: il testo esatto dell'errore di LM Studio a contesto
    # superato non è documentato; va confermato con un modello vero nel Task 14.
    m = messaggio.lower()
    return "context" in m and ("length" in m or "exceed" in m or "overflow" in m)


class LMStudio:
    """LM Studio sull'host: API nativa (`/api/v1`) per i modelli, API OpenAI (`/v1`) per la chat."""

    def __init__(self, url: str, trasporto: httpx.AsyncBaseTransport | None = None,
                 client_openai=None, temperatura: float | None = None):
        # `trasporto` e `client_openai` servono solo ai test (niente rete).
        self.url = url.rstrip("/")
        self.trasporto = trasporto
        # None: si usa il valore predefinito del modello in LM Studio
        self.temperatura = temperatura
        # La chiave è richiesta dal client, LM Studio la ignora.
        # - max_retries=0: nessun nuovo tentativo automatico; con LM Studio spento
        #   l'errore deve arrivare in pochi secondi (CONS-06c);
        # - timeout: 5 s per collegarsi, nessun limite di lettura (la durata del
        #   turno la governa il timer del turno dell'agente). `openai.Timeout` è
        #   il Timeout della libreria HTTP usata da openai.
        self.openai = client_openai or openai.AsyncOpenAI(
            base_url=f"{self.url}/v1",
            api_key="lm-studio",
            max_retries=0,
            timeout=openai.Timeout(None, connect=5.0),
        )

    async def aclose(self) -> None:
        """Chiude il client openai. I client httpx sono aperti e chiusi a ogni chiamata."""
        chiudi = getattr(self.openai, "close", None)
        if chiudi is not None:
            await chiudi()

    def _client_http(self, timeout_s: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.url, timeout=timeout_s, transport=self.trasporto)

    async def _leggi_elenco(self, timeout_s: float) -> dict:
        try:
            async with self._client_http(timeout_s) as client:
                risposta = await client.get("/api/v1/models")
                risposta.raise_for_status()
                elenco = risposta.json()
                if not isinstance(elenco, dict):
                    raise ValueError("la risposta non è un oggetto JSON")
                return elenco
        except ValueError as e:  # JSON non valido
            raise ErroreAgente(
                "lm_studio_errore", "LM Studio ha restituito un errore: elenco dei modelli non leggibile"
            ) from e
        except httpx.HTTPStatusError as e:
            raise ErroreAgente(
                "lm_studio_errore",
                f"LM Studio ha restituito un errore: HTTP {e.response.status_code} sull'elenco dei modelli",
            ) from e
        except httpx.HTTPError as e:  # connessione rifiutata, tempo scaduto, …
            raise ErroreAgente("lm_studio_non_raggiungibile") from e

    async def elenco_grezzo(self) -> dict:
        """La risposta di `GET /api/v1/models` così com'è (per `/models`, timeout 5 s)."""
        return await self._leggi_elenco(timeout_s=5)

    async def stato(self, modello: str) -> StatoModello:
        """Il modello esiste? È caricato? Con quale contesto? (timeout 3 s, § 9.2)."""
        elenco = await self._leggi_elenco(timeout_s=3)
        for m in elenco.get("models") or []:
            if isinstance(m, dict) and m.get("key") == modello:
                istanze = m.get("loaded_instances") or []
                if not isinstance(istanze, list):
                    istanze = []
                contesto = None
                if istanze and isinstance(istanze[0], dict):
                    valore = (istanze[0].get("config") or {}).get("context_length")
                    if isinstance(valore, int):
                        contesto = valore
                return StatoModello(esiste=True, caricato=len(istanze) > 0, contesto=contesto)
        # Il chiamante trasforma questo caso in `modello_non_trovato`.
        return StatoModello(esiste=False, caricato=False, contesto=None)

    async def carica(self, modello: str, contesto: int) -> None:
        """Caricamento esplicito con il contesto voluto (timeout 300 s: su CPU è lento)."""
        corpo = {"model": modello, "context_length": contesto}
        try:
            async with self._client_http(timeout_s=300) as client:
                risposta = await client.post("/api/v1/models/load", json=corpo)
                risposta.raise_for_status()
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise ErroreAgente("lm_studio_non_raggiungibile") from e
        except httpx.HTTPError as e:  # errore HTTP o caricamento troppo lungo
            raise ErroreAgente("caricamento_modello_fallito") from e

    async def avvia_chat(self, modello: str, messaggi: list[dict], strumenti: list[dict],
                         reasoning_effort: str | None, tool_choice: str | None):
        """Avvia la chat in streaming; restituisce i pezzi da passare a `leggi_stream`.

        Gli errori HTTP arrivano qui, prima dello stream; quelli a metà stream
        li gestisce `leggi_stream`.
        """
        argomenti = {
            "model": modello,
            "messages": messaggi,
            "stream": True,
            "stream_options": {"include_usage": True},  # l'ultimo pezzo porta i token
        }
        if strumenti:
            argomenti["tools"] = strumenti
        if reasoning_effort is not None:
            argomenti["reasoning_effort"] = reasoning_effort
        if tool_choice is not None:
            argomenti["tool_choice"] = tool_choice
        if self.temperatura is not None:
            argomenti["temperature"] = self.temperatura
        try:
            return await self.openai.chat.completions.create(**argomenti)
        except openai.APIConnectionError as e:
            raise ErroreAgente("lm_studio_non_raggiungibile") from e
        except openai.APIStatusError as e:
            messaggio = _messaggio_breve(e)
            if _e_contesto_superato(messaggio):
                raise ErroreAgente("contesto_superato") from e
            raise ErroreAgente("lm_studio_errore", "LM Studio ha restituito un errore: " + messaggio) from e
        except openai.APIError as e:
            raise ErroreAgente("lm_studio_errore", "LM Studio ha restituito un errore: " + str(e)[:200]) from e


# ---------------------------------------------------------------------------
# Lettura dello stream (§ 9.4)
# ---------------------------------------------------------------------------


@dataclass
class ChiamataStrumento:
    id: str
    nome: str
    argomenti_json: str


@dataclass
class RispostaModello:
    testo: str                          # testo fuori da <think>; se inviato, quello inviato (senza ```json)
    chiamate: list[ChiamataStrumento]
    token_generati: int | None          # da `usage`, se LM Studio lo manda
    pezzi: int                          # pezzi con pensiero, testo o chiamate
    t_primo: float | None               # orologio al primo di quei pezzi
    t_ultimo: float | None              # orologio all'ultimo di quei pezzi
    testo_inviato: bool                 # il testo è partito verso l'app come risposta


# Inizi tipici di una chiamata a strumento scritta come testo, per famiglia di formati:
# <tool_call> (Qwen), {"name" (JSON), <| (token speciali: <|tool_call_start|> di LFM2,
# <|python_tag|> di Llama, ...), [TOOL_CALLS] (Mistral). Una risposta in italiano non
# inizia mai così. Si guarda solo l'inizio: una chiamata dopo una frase non si vede (limite noto).
# Il quinto formato è un blocco di codice che si apre con { o [ (lfm2-8b scrive ```json {...}```).
_FORMATI_TESTUALI = [
    ("<tool_call>", re.compile(r"\s*<tool_call>")),
    ('{"name"', re.compile(r'\s*\{\s*"name"')),
    ("token speciale <|", re.compile(r"\s*<\|")),
    ("[TOOL_CALLS]", re.compile(r"\s*\[TOOL_CALLS\]")),
    ("blocco di codice JSON", re.compile(r"\s*```[A-Za-z]*\s*[\{\[]")),
]


def formato_chiamata_testuale(testo: str) -> str | None:
    """Nome della famiglia di chiamata scritta come testo all'inizio del testo, oppure None."""
    for nome, modello in _FORMATI_TESTUALI:
        if modello.match(testo):
            return nome
    return None


def sembra_chiamata_testuale(testo: str) -> bool:
    """Il modello ha scritto la chiamata a strumento come testo invece di usare `tool_calls`?"""
    return formato_chiamata_testuale(testo) is not None


class _Lettore:
    """Stato della lettura di uno stream: decide che evento mandare all'app."""

    def __init__(self, emetti: Callable[[str, dict], Awaitable[None]], ragionamento_aperto: bool):
        self.emetti = emetti
        self.ragionamento_aperto = ragionamento_aperto
        self.testo_inviato = False   # dopo `fase: scrittura` il testo va diretto all'app
        self.buffer = ""             # testo di cui non si sa ancora se è risposta o intermedio
        self.testo = ""
        self.filtro = FiltroJson()   # i blocchi ```json non arrivano all'utente (§ 5.15)
        self.inizio = CorreggiInizio()   # niente «I» inglese all'inizio (§ 5.16)
        self.risposta = ""           # il testo davvero inviato all'app, senza quei blocchi
        self.chiamate: dict[int, dict] = {}  # indice → pezzi della chiamata

    async def pensiero(self, testo: str) -> None:
        # Dopo `fase: scrittura` non si torna alla fase di ragionamento.
        if not self.ragionamento_aperto and not self.testo_inviato:
            self.ragionamento_aperto = True
            await self.emetti("fase", {"fase": "ragionamento"})
        await self.emetti("thinking_delta", {"testo": testo})

    async def testo_normale(self, testo: str) -> None:
        self.testo += testo
        if self.testo_inviato:
            await self.invia(testo)
        elif self.chiamate:
            await self.pensiero(testo)  # testo dopo una chiamata: è intermedio
        else:
            self.buffer += testo
            if len(self.buffer) > LIMITE_BUFFER and not sembra_chiamata_testuale(self.buffer):
                await self.invia_risposta()

    async def invia_risposta(self) -> None:
        """Il buffer era la risposta finale: `fase: scrittura` e poi il testo."""
        self.testo_inviato = True
        await self.emetti("fase", {"fase": "scrittura"})
        await self.invia(self.buffer)
        self.buffer = ""

    async def invia(self, testo: str) -> None:
        """Testo della risposta verso l'app, passato dal filtro dei blocchi JSON."""
        await self._manda(self.inizio.aggiungi(self.filtro.aggiungi(testo)))

    async def _manda(self, testo: str) -> None:
        if testo:
            self.risposta += testo
            await self.emetti("text_delta", {"testo": testo})

    async def chiamata(self, tc) -> None:
        # Arriva una chiamata: il testo in attesa era intermedio → pensiero.
        if self.buffer:
            buffer, self.buffer = self.buffer, ""
            if buffer.strip():
                await self.pensiero(buffer)
        indice = tc.index if tc.index is not None else 0
        c = self.chiamate.setdefault(indice, {"id": "", "nome": "", "argomenti": ""})
        # id e nome arrivano nel primo pezzo; gli argomenti (JSON) a pezzi da concatenare.
        if tc.id and not c["id"]:
            c["id"] = tc.id
        if tc.function is not None:
            if tc.function.name and not c["nome"]:
                c["nome"] = tc.function.name
            if tc.function.arguments:
                c["argomenti"] += tc.function.arguments

    async def fine(self) -> None:
        # Se ci sono chiamate il buffer è già vuoto: `chiamata()` lo svuota e il
        # testo successivo va diretto come pensiero (`testo_normale`).
        if self.buffer.strip() and not sembra_chiamata_testuale(self.buffer):
            await self.invia_risposta()
        # Chiamata scritta come testo o solo spazi: non si invia; decide il chiamante.
        if self.testo_inviato:
            await self._manda(self.inizio.aggiungi(self.filtro.fine()))   # la coda tenuta da parte dal filtro
            await self._manda(self.inizio.fine())                         # e l'inizio mai deciso

    def elenco_chiamate(self) -> list[ChiamataStrumento]:
        return [
            ChiamataStrumento(id=c["id"] or f"chiamata-{indice}", nome=c["nome"], argomenti_json=c["argomenti"])
            for indice, c in sorted(self.chiamate.items())
        ]


async def leggi_stream(
    pezzi: AsyncIterator,
    emetti: Callable[[str, dict], Awaitable[None]],
    ragionamento_aperto: bool,
    orologio: Callable[[], float] = time.monotonic,
) -> RispostaModello:
    """Legge lo stream di una chiamata al modello, emettendo gli eventi per l'app.

    - pensiero (`reasoning_content`, `reasoning` o `<think>`) → `fase: ragionamento`
      (se non già aperta) e `thinking_delta`;
    - testo → buffer: chiamata a strumento → era intermedio (`thinking_delta`);
      fine dello stream o più di 200 caratteri → `fase: scrittura` e `text_delta`
      (senza i blocchi ```json, tolti da `FiltroJson`);
    - `tool_calls` a pezzi → ricomposte in `ChiamataStrumento`;
    - eccezione a metà stream → `ErroreAgente("lm_studio_interrotto")`.

    Lo stream si chiude sempre alla fine, anche se `emetti` fallisce o il turno
    viene cancellato (l'app ha chiuso la connessione): chiudere la richiesta
    verso LM Studio ferma la generazione.
    """
    try:
        return await _leggi(pezzi, emetti, ragionamento_aperto, orologio)
    finally:
        await _chiudi_stream(pezzi)


async def _chiudi_stream(pezzi) -> None:
    """Chiude lo stream se lo permette (`AsyncStream` di openai ha `aclose()` e `close()`)."""
    chiudi = getattr(pezzi, "aclose", None) or getattr(pezzi, "close", None)
    if chiudi is None:
        return
    try:
        esito = chiudi()
        if inspect.isawaitable(esito):
            await esito
    except Exception:
        # Un errore in chiusura non deve coprire quello vero del turno.
        log.debug("Errore nella chiusura dello stream di LM Studio", exc_info=True)


async def _leggi(pezzi, emetti, ragionamento_aperto, orologio) -> RispostaModello:
    """Il lavoro di `leggi_stream`; la chiusura dello stream la fa `leggi_stream`."""
    lettore = _Lettore(emetti, ragionamento_aperto)
    separatore = SeparatoreThink()
    token_generati = None
    conteggio = 0
    t_primo = t_ultimo = None

    iteratore = pezzi.__aiter__()
    while True:
        # Solo gli errori del flusso diventano `lm_studio_interrotto`, non quelli di `emetti`.
        try:
            pezzo = await iteratore.__anext__()
        except StopAsyncIteration:
            break
        except Exception as e:
            raise ErroreAgente("lm_studio_interrotto") from e

        if pezzo.usage is not None and pezzo.usage.completion_tokens is not None:
            token_generati = pezzo.usage.completion_tokens
        if not pezzo.choices:
            continue  # l'ultimo pezzo, quello con `usage`, ha `choices` vuoto
        delta = pezzo.choices[0].delta

        # Il nome del campo del pensiero cambia da modello a modello (ADR-004).
        extra = delta.model_extra or {}
        pensiero = extra.get("reasoning_content") or extra.get("reasoning")
        if not isinstance(pensiero, str):
            pensiero = None

        if pensiero or delta.content or delta.tool_calls:
            conteggio += 1
            t_ultimo = orologio()
            if t_primo is None:
                t_primo = t_ultimo

        if pensiero:
            await lettore.pensiero(pensiero)
        if delta.content:
            for tipo, testo in separatore.aggiungi(delta.content):
                if tipo == "pensiero":
                    await lettore.pensiero(testo)
                else:
                    await lettore.testo_normale(testo)
        for tc in delta.tool_calls or []:
            await lettore.chiamata(tc)

    for tipo, testo in separatore.fine():
        if tipo == "pensiero":
            await lettore.pensiero(testo)
        else:
            await lettore.testo_normale(testo)
    await lettore.fine()

    return RispostaModello(
        # Testo inviato: quello filtrato, così fonti, numeri e cronologia vedono ciò che vede l'utente.
        testo=lettore.risposta if lettore.testo_inviato else lettore.testo,
        chiamate=lettore.elenco_chiamate(),
        token_generati=token_generati,
        pezzi=conteggio,
        t_primo=t_primo,
        t_ultimo=t_ultimo,
        testo_inviato=lettore.testo_inviato,
    )
