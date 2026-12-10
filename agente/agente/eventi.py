"""Eventi SSE verso l'app: formato e ping di inattività (spec § 8.3)."""
import asyncio
import json
import time
from typing import AsyncIterator


def formatta_evento(tipo: str, dati: dict, ts_ms: int | None = None) -> str:
    """Un evento SSE: riga `event:`, una sola riga `data:` con JSON, riga vuota."""
    if ts_ms is None:
        ts_ms = int(time.time() * 1000)
    corpo = {**dati, "ts_ms": int(ts_ms)}
    # json.dumps non va a capo: la riga data resta una sola
    return f"event: {tipo}\ndata: {json.dumps(corpo, ensure_ascii=False)}\n\n"


async def flusso_con_ping(coda: asyncio.Queue, intervallo_s: float) -> AsyncIterator[str]:
    """Legge (tipo, dati) dalla coda; None chiude il flusso.

    Dopo `intervallo_s` senza elementi emette un evento `ping`: l'app azzera
    il timer di inattività solo con eventi veri, non con commenti SSE.
    """
    while True:
        try:
            elemento = await asyncio.wait_for(coda.get(), timeout=intervallo_s)
        except asyncio.TimeoutError:
            yield formatta_evento("ping", {})
            continue
        if elemento is None:
            return
        tipo, dati = elemento
        yield formatta_evento(tipo, dati)
