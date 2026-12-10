"""Cronologia della conversazione: traduzione in formato OpenAI e troncamento (ADR-014, ADR-015)."""
import json
import math

from agente.errori import ErroreAgente

OMESSA = "[risposta omessa: usare gli strumenti elencati per recuperare i dati]"


def stima_token(contenuto) -> int:
    """Stima prudente: 1 token ogni 3 caratteri (testo o JSON dei messaggi)."""
    if not isinstance(contenuto, str):
        contenuto = json.dumps(contenuto, ensure_ascii=False)
    return math.ceil(len(contenuto) / 3)


def spazio_cronologia(contesto: int, prompt_e_strumenti, riserva: int) -> int:
    """Token disponibili per la cronologia (può essere negativo)."""
    return contesto - stima_token(prompt_e_strumenti) - riserva


def costruisci_messaggi(prompt: str, messaggi_app: list[dict]) -> list[dict]:
    """Messaggio di sistema + cronologia dell'app in formato OpenAI.

    Gli strumenti usati nei turni precedenti diventano tool_calls e messaggi tool.
    """
    messaggi = [{"role": "system", "content": prompt}]
    turno = 0
    for m in messaggi_app:
        if m["ruolo"] == "utente":
            messaggi.append({"role": "user", "content": m["contenuto"]})
            continue
        turno += 1
        strumenti = m.get("strumenti") or []
        if strumenti:
            chiamate = []
            risposte = []
            for n, s in enumerate(strumenti, start=1):
                id_chiamata = f"storico-{turno}-{n}"
                argomenti = s.get("argomenti")
                if not isinstance(argomenti, dict):
                    argomenti = {}
                chiamate.append({
                    "id": id_chiamata,
                    "type": "function",
                    "function": {"name": s["nome"], "arguments": json.dumps(argomenti, ensure_ascii=False)},
                })
                sintesi = s.get("risultato_sintesi")
                risposte.append({
                    "role": "tool",
                    "tool_call_id": id_chiamata,
                    "content": "[turno precedente] " + (sintesi if sintesi is not None else "errore"),
                })
            messaggi.append({"role": "assistant", "content": None, "tool_calls": chiamate})
            messaggi.extend(risposte)
        messaggi.append({"role": "assistant", "content": m["contenuto"]})
    return messaggi


def tronca(messaggi: list[dict], spazio_token: int) -> list[dict]:
    """Se la cronologia non entra, omette le risposte testuali dalla più vecchia.

    Restano intatti: sistema, domande, strumenti e l'ultima risposta.
    """
    risultato = [dict(m) for m in messaggi]

    def costo() -> int:
        return stima_token([m for m in risultato if m["role"] != "system"])

    if costo() <= spazio_token:
        return risultato
    risposte = [
        i for i, m in enumerate(risultato)
        if m["role"] == "assistant" and not m.get("tool_calls") and isinstance(m.get("content"), str) and m["content"]
    ]
    for i in risposte[:-1]:  # l'ultima risposta non si tocca
        risultato[i]["content"] = OMESSA
        if costo() <= spazio_token:
            return risultato
    raise ErroreAgente("contesto_superato")
