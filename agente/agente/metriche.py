"""Metriche del turno (DA-16, ADR-013): TTFT, token, velocità, durata."""

import time
from collections.abc import Callable

from agente.lmstudio import RispostaModello


class Metriche:
    def __init__(self, orologio: Callable[[], float] = time.monotonic):
        self.orologio = orologio
        self.t_turno: float | None = None
        self.t_prima_chiamata: float | None = None
        self.t_primo_pezzo: float | None = None  # primo pezzo della prima risposta che ne ha uno
        self.token = 0
        self.tempo_generazione = 0.0

    def inizio_turno(self) -> None:
        self.t_turno = self.orologio()

    def inizio_chiamata(self) -> None:
        """Da chiamare prima di ogni chiamata al modello (a modello già pronto):
        conta solo la prima, che è la base del TTFT."""
        if self.t_prima_chiamata is None:
            self.t_prima_chiamata = self.orologio()

    def registra(self, risposta: RispostaModello) -> None:
        """Accumula token e tempo di generazione di una chiamata al modello."""
        if risposta.token_generati is not None:
            self.token += risposta.token_generati
        else:
            self.token += risposta.pezzi
        if risposta.t_primo is not None and risposta.t_ultimo is not None:
            self.tempo_generazione += risposta.t_ultimo - risposta.t_primo
        if self.t_primo_pezzo is None and risposta.t_primo is not None:
            self.t_primo_pezzo = risposta.t_primo

    def risultato(self) -> dict:
        """Metriche finali; ciò che non si può calcolare è None."""
        ttft = None
        if self.t_primo_pezzo is not None and self.t_prima_chiamata is not None:
            ttft = int((self.t_primo_pezzo - self.t_prima_chiamata) * 1000)
        velocita = None
        if self.tempo_generazione > 0:
            velocita = round(self.token / self.tempo_generazione, 1)
        durata = None
        if self.t_turno is not None:
            durata = int((self.orologio() - self.t_turno) * 1000)
        return {
            "ttft_ms": ttft,
            "token_al_secondo": velocita,
            "token_generati": self.token,
            "durata_ms": durata,
        }
