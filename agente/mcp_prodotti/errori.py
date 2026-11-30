"""Errore tecnico degli strumenti MCP: codice leggibile dalla macchina e messaggio in italiano."""


class ErroreStrumento(Exception):
    def __init__(self, codice: str, messaggio: str):
        super().__init__(messaggio)
        self.codice = codice
        self.messaggio = messaggio

    def come_dict(self) -> dict:
        return {"codice": self.codice, "messaggio": self.messaggio}
