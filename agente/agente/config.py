"""Configurazione dell'agente da variabili d'ambiente (spec § 17), tutte con default."""
import os
from dataclasses import dataclass
from typing import Mapping


def _intero(env: Mapping[str, str], nome: str, default: int) -> int:
    valore = env.get(nome, str(default))
    try:
        return int(valore)
    except ValueError:
        raise ValueError(f"{nome} deve essere un numero intero, trovato {valore!r}") from None


def _temperatura(env: Mapping[str, str]) -> float:
    valore = env.get("TEMPERATURA", "0.7")
    try:
        numero = float(valore)
    except ValueError:
        numero = -1.0
    if numero < 0:
        raise ValueError(f"TEMPERATURA deve essere un numero maggiore o uguale a 0, trovato {valore!r}")
    return numero


@dataclass(frozen=True)
class Config:
    lm_studio_url: str
    mcp_prodotti_url: str
    mcp_linee_guida_url: str
    max_iterazioni: int
    tempo_massimo_turno_s: int
    margine_chiusura_s: int
    timeout_strumento_s: int
    intervallo_ping_s: int
    contesto_caricamento_token: int
    contesto_predefinito_token: int
    riserva_turno_token: int
    temperatura: float     # 0.7 dalla fase 2 del Task 14 (parità con 0.2 sui casi non superati)
    livello_log: str

    @classmethod
    def da_env(cls, env: Mapping[str, str] = os.environ) -> "Config":
        def url(nome: str, default: str) -> str:
            return env.get(nome, default).rstrip("/")

        return cls(
            lm_studio_url=url("LM_STUDIO_URL", "http://host.docker.internal:1234"),
            mcp_prodotti_url=url("MCP_PRODOTTI_URL", "http://mcp-prodotti:8001/mcp"),
            mcp_linee_guida_url=url("MCP_LINEE_GUIDA_URL", "http://mcp-linee-guida:8002/mcp"),
            max_iterazioni=_intero(env, "MAX_ITERAZIONI", 6),
            tempo_massimo_turno_s=_intero(env, "TEMPO_MASSIMO_TURNO_S", 570),
            margine_chiusura_s=_intero(env, "MARGINE_CHIUSURA_S", 60),
            timeout_strumento_s=_intero(env, "TIMEOUT_STRUMENTO_S", 30),
            intervallo_ping_s=_intero(env, "INTERVALLO_PING_S", 15),
            contesto_caricamento_token=_intero(env, "CONTESTO_CARICAMENTO_TOKEN", 16384),
            contesto_predefinito_token=_intero(env, "CONTESTO_PREDEFINITO_TOKEN", 8192),
            riserva_turno_token=_intero(env, "RISERVA_TURNO_TOKEN", 4000),
            temperatura=_temperatura(env),
            livello_log=env.get("LIVELLO_LOG", "INFO"),
        )
