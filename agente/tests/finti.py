"""Doppioni per i test: strumenti finti (e, dal Task 11, LM Studio finto)."""
from agente.strumenti import EsitoStrumento, Strumenti


class StrumentiFinti(Strumenti):
    """Risposte programmabili per nome: un EsitoStrumento oppure una funzione (argomenti_json -> EsitoStrumento)."""

    def __init__(self, risposte: dict, tools_openai: list[dict] | None = None,
                 non_disponibili: list[str] | None = None):
        super().__init__(tools_openai or [], non_disponibili or [])
        self.risposte = risposte
        self.chiamate: list[tuple[str, str]] = []  # (nome, argomenti_json)

    async def esegui(self, nome: str, argomenti_json: str) -> EsitoStrumento:
        self.chiamate.append((nome, argomenti_json))
        risposta = self.risposte.get(nome)
        if risposta is None:
            return await super().esegui(nome, argomenti_json)
        return risposta(argomenti_json) if callable(risposta) else risposta
