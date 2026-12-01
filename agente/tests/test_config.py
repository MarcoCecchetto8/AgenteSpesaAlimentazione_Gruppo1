"""Test della configurazione da variabili d'ambiente."""
import pytest

from agente.config import Config
from agente.errori import ErroreAgente


def test_config_default():
    c = Config.da_env({})
    assert c.lm_studio_url == "http://host.docker.internal:1234"
    assert c.mcp_prodotti_url == "http://mcp-prodotti:8001/mcp"
    assert c.mcp_linee_guida_url == "http://mcp-linee-guida:8002/mcp"
    assert (c.max_iterazioni, c.tempo_massimo_turno_s, c.margine_chiusura_s) == (6, 570, 60)
    assert (c.timeout_strumento_s, c.intervallo_ping_s) == (30, 15)
    assert (c.contesto_caricamento_token, c.contesto_predefinito_token) == (16384, 8192)
    assert c.riserva_turno_token == 4000
    assert c.livello_log == "INFO"


def test_config_valore_non_numerico():
    with pytest.raises(ValueError, match="MAX_ITERAZIONI"):
        Config.da_env({"MAX_ITERAZIONI": "tanti"})


def test_config_url_senza_slash_finale():
    c = Config.da_env({"LM_STUDIO_URL": "http://x:1234/"})
    assert c.lm_studio_url == "http://x:1234"


def test_errore_agente():
    assert ErroreAgente("risposta_vuota").messaggio.startswith("Il modello non")
    assert ErroreAgente("lm_studio_errore", "boom").messaggio == "boom"
    with pytest.raises(ValueError):
        ErroreAgente("codice_sbagliato")


def test_config_temperatura():
    assert Config.da_env({}).temperatura == 0.2
    assert Config.da_env({"TEMPERATURA": "0.3"}).temperatura == 0.3
    with pytest.raises(ValueError, match="TEMPERATURA"):
        Config.da_env({"TEMPERATURA": "bassa"})
    with pytest.raises(ValueError, match="TEMPERATURA"):
        Config.da_env({"TEMPERATURA": "-1"})
