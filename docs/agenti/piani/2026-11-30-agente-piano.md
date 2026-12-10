---
tags: [piano, agente, mcp, open-food-facts, langgraph]
stato: proposta
aggiornato: 2026-11-30
---

# Componente Agente e strumenti — Piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Costruire il servizio `agente` (FastAPI + LangGraph, porta 8000), il server MCP `mcp-prodotti` (porta 8001) e il catalogo locale Open Food Facts, conformi alla specifica approvata e al contratto con l'app.

**Architecture:** Un'unica immagine Python 3.12 con due pacchetti: `agente` (servizio HTTP stateless che legge da sé lo stream di LM Studio e guida un grafo LangGraph esplicito modello ↔ strumenti) e `mcp_prodotti` (FastMCP su un catalogo JSON versionato caricato in SQLite in memoria). Gli eventi del contratto passano da una coda asincrona che emette anche il `ping`.

**Tech Stack:** Python 3.12, `langgraph`, `openai` (AsyncOpenAI), `mcp==1.30.0`, `fastapi` + `uvicorn`, `httpx`, `pydantic`; test con `pytest` + `pytest-asyncio`.

**Spec:** [[2026-11-30-agente-design]] (`docs/agenti/specs/2026-11-30-agente-design.md`). Decisioni: [[adr-011-trasporto-mcp-prodotti]] … [[adr-018-fonti-dalle-citazioni]]. Contratti: [[contratto-app-agente]], [[contratto-risultati-ricerca]]. Riferimento eseguibile per lo stream di LM Studio: `app/backend/src/ponte.rs`.

## Global Constraints

- Si lavora **solo** in `agente/`, `data/off/`, `valutazione/agente/` e nei documenti del ruolo; `app/`, `rag/`, i file comuni della root non si modificano (le proposte vanno nella pull request).
- Python **3.12** (`py -3.12 -m venv .venv` dentro `agente/`); dipendenze con versioni **fissate** in `agente/requirements.txt` e `agente/requirements-dev.txt`; `mcp==1.30.0` come `rag/requirements.txt`.
- Prima di usare un'API di libreria: verificarla sulla versione installata (Task 0) e scrivere l'esito in `docs/agenti/piani/2026-11-30-agente-verifiche.md`.
- Configurazione solo da variabili d'ambiente con i default del § 17 della specifica; nessun identificativo di modello nel codice.
- Eventi SSE: `event: <tipo>\ndata: <json>\n\n`, `ts_ms = int(time.time() * 1000)` in **ogni** `data`; `/chat` risponde **sempre 200**; lo stream finisce **sempre** con `done` o `error`.
- `tool_end` porta sempre `invocazione_id`, `nome`, `esito` ∈ `ok|errore|vuoto`, `risultato_sintesi` (stringa ≤ 300 caratteri o `null`), `errore` (stringa o `null`). `invocazione_id` = `inv-1`, `inv-2`, … nel turno.
- Fonti: `documento` obbligatorio; `direttiva`, `sezione`, `url`, `chunk_id` stringhe o `null` (mai `""`); `pagina` intero.
- Codici d'errore fatali e testi: tabella del § 15 della specifica, **testi copiati esattamente**.
- `verifica_allergeni` non produce **mai** `assente` senza dati (C-T03b); nessun calcolo o confronto fatto dal modello (COM-06).
- Nessuna chiamata a Open Food Facts fuori da `agente/script/scarica_catalogo.py`; nessuna rete né modello nei test pytest (localhost permesso solo nei test marcati `integrazione`).
- Log: niente testo delle conversazioni a livello `INFO`.
- Ogni task: «Ora inizio a scrivere il codice: …» annunciato all'utente prima del codice; commit Conventional Commits in italiano con gli ID dei requisiti; staging selettivo; mai `.venv`, cache, `.env`.
- Comandi in PowerShell dalla cartella `agente/`; test: `.\.venv\Scripts\python -m pytest`.

## Review Focus

1. **Connessione chiusa dall'app a metà turno** (timeout dell'app, utente che cambia conversazione): il turno viene cancellato, la richiesta a LM Studio si chiude, nessun task resta appeso → test `test_chat_annullata_chiude_il_turno` nel Task 12.
2. **Chiamata a strumento con argomenti non JSON o nome inesistente**: `tool_end` con `esito: "errore"`, il modello riceve l'errore e il turno continua, nessun `error` fatale → test `test_argomenti_non_json_errore_non_fatale` e `test_strumento_sconosciuto_errore_non_fatale` nel Task 11.
3. **Maiuscole, accenti e spazi** nei nomi dei prodotti e degli allergeni («LATTE», «nòci», « frutta  a guscio ») → stessi risultati delle forme semplici: test `test_cerca_per_nome_ignora_accenti_e_maiuscole` (Task 3) e `test_allergene_con_accenti_e_spazi` (Task 4).
4. **Prodotto con `allergens_tags` vuoto ma senza ingredienti**: `non verificabile`, mai `assente` → test `test_lista_vuota_senza_ingredienti_non_verificabile` nel Task 4.
5. **Conversazione lunga con modello caricato a 8k**: i messaggi dell'utente restano tutti, l'ultima risposta resta, nessuna eccezione non gestita; se non ci sta, `contesto_superato` con il testo della specifica → test `test_tronca_conserva_utente_e_ultima_risposta` e `test_tronca_impossibile_contesto_superato` nel Task 8.

---

## Struttura dei file

```
agente/
├── Dockerfile, .dockerignore                 Task 13
├── docker-compose.agente.yml                 Task 13 (override di prova = blocco proposto per il compose)
├── requirements.txt, requirements-dev.txt    Task 0
├── pytest.ini                                Task 0
├── agente/
│   ├── __init__.py
│   ├── config.py      Config.da_env()                                   Task 6
│   ├── errori.py      ErroreAgente(codice, messaggio), MESSAGGI          Task 6
│   ├── eventi.py      formatta_evento(), flusso_con_ping()               Task 6
│   ├── lmstudio.py    LMStudio, converti_modelli(), traduci_livello(),
│   │                  SeparatoreThink, leggi_stream()                    Task 7
│   ├── cronologia.py  costruisci_messaggi(), stima_token(), tronca()     Task 8
│   ├── fonti.py       trova_citazioni(), scegli_fonti()                  Task 9
│   ├── metriche.py    Metriche                                           Task 9
│   ├── prompt.py      prompt_sistema()                                   Task 9
│   ├── strumenti.py   schema/esiti/sintesi + ApriStrumenti (MCP)         Task 10
│   ├── grafo.py       costruisci_grafo(), instrada(), esegui_turno()     Task 11
│   └── server.py      crea_app(), app                                    Task 12
├── mcp_prodotti/
│   ├── __init__.py
│   ├── errori.py      ErroreStrumento(codice, messaggio)                 Task 3
│   ├── testo.py       normalizza()                                       Task 3
│   ├── catalogo.py    carica_catalogo(), cerca_prodotto(), prodotto()    Task 3
│   ├── allergeni.py   TABELLA, verifica_allergeni()                      Task 4 (+ Task 15)
│   ├── confronto.py   confronta_prodotti()                               Task 5
│   └── server.py      mcp (FastMCP), main()                              Task 5
├── script/
│   ├── __init__.py
│   └── scarica_catalogo.py                                               Task 1
└── tests/
    ├── dati/          off_ricerca_biscotti.json, catalogo_piccolo.json, …
    ├── finti.py       LMStudioFinto, StrumentiFinti (Task 10–11)
    └── test_*.py
data/off/catalogo.json                                                    Task 2
valutazione/agente/                                                       Task 14
```

---

### Task 0: Ambiente, dipendenze e verifiche delle API

**Files:**
- Create: `agente/requirements.txt`, `agente/requirements-dev.txt`, `agente/pytest.ini`, `agente/agente/__init__.py`, `agente/mcp_prodotti/__init__.py`, `agente/script/__init__.py`, `agente/tests/test_ambiente.py`
- Create: `docs/agenti/piani/2026-11-30-agente-verifiche.md`
- Modify: `agente/AGENTS.md` (sezione «Struttura e comandi»)

**Interfaces:**
- Produces: ambiente `agente/.venv` (Python 3.12); `pytest.ini` con `pythonpath = .`, `testpaths = tests`, `asyncio_mode = auto`, marker `integrazione` (escluso di default con `addopts = -m "not integrazione"`).

- [ ] **Step 1:** `py -3.12 -m venv .venv`; installare le ultime versioni stabili di `langgraph`, `openai`, `fastapi`, `uvicorn`, `httpx`, `pydantic` e `mcp==1.30.0`, poi `pytest`, `pytest-asyncio`; scrivere le versioni esatte installate (`pip freeze` delle dirette) nei due file requirements.
- [ ] **Step 2:** Test `test_ambiente.py::test_versione_python` → `assert sys.version_info[:2] == (3, 12)`; `test_import_librerie` importa `langgraph.graph.StateGraph`, `openai.AsyncOpenAI`, `mcp.server.fastmcp.FastMCP`, `mcp.ClientSession`. Run: `.\.venv\Scripts\python -m pytest -v` → PASS.
- [ ] **Step 3: Verifiche** (leggendo il codice installato in `.venv` o la documentazione ufficiale) e scrittura di `2026-11-30-agente-verifiche.md`, una sezione per voce con esito e firma esatta trovata:
  1. `FastMCP(name, host=, port=, streamable_http_path=)` e `mcp.run(transport="streamable-http")` in 1.30.0 (confronto con `rag/server_mcp.py`); come chiamare uno strumento in-process nei test (`await mcp.call_tool(nome, argomenti)`?) e che forma restituisce.
  2. Client Streamable HTTP: funzione (`mcp.client.streamable_http.streamablehttp_client`?) e uso con `ClientSession` (`initialize`, `list_tools`, `call_tool` → `CallToolResult` con `isError`, `content`).
  3. LangGraph: `StateGraph(TypedDict)`, `add_node`, `add_edge`, `add_conditional_edges`, `START`/`END`, `compile()`, `ainvoke`.
  4. `openai.AsyncOpenAI.chat.completions.create(..., stream=True, stream_options=..., reasoning_effort=..., tool_choice=...)`: parametri accettati dalla versione; accesso ai campi non standard del delta (`delta.model_extra`).
  5. LM Studio (versione installata, documentazione REST): endpoint di caricamento con contesto (es. `POST /api/v1/models/load` e nome del campo del contesto); risposta di `/api/v1/models` per un modello caricato (`loaded_instances[].config.context_length`); testo dell'errore quando il prompt supera il contesto; supporto di `tool_choice: "none"`; impostazione che scarica i modelli caricati automaticamente (JIT).
  6. FastAPI `StreamingResponse`: cosa succede al generatore quando il client chiude (cancellazione / `GeneratorExit`) con uvicorn.
  7. API OFF: `GET /api/v2/search` (`categories_tags`, `countries_tags`, `fields`, `page_size`, `sort_by`) e `GET /api/v2/product/{codice}?fields=`.
- [ ] **Step 4:** Aggiornare `agente/AGENTS.md` § «Struttura e comandi» con i comandi verificati (ambiente, test).
- [ ] **Step 5: Commit** `chore(agente): ambiente Python 3.12, dipendenze fissate e verifiche delle API (COM-01, COM-03)`.

---

### Task 1: Script del catalogo — trasformazioni testate (C-O02, C-O03, C-O06)

**Files:**
- Create: `agente/script/scarica_catalogo.py`
- Test: `agente/tests/test_scarica_catalogo.py`, `agente/tests/dati/off_ricerca_biscotti.json` (3–4 prodotti grezzi scritti a mano nel formato di OFF, uno senza `product_name_it`, uno senza `allergens_tags`, uno senza nome)

**Interfaces:**
- Produces (in `scarica_catalogo.py`):
  - `USER_AGENT = "AssistenteCulinario/0.1 (+https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1)"`, `PAUSA_SECONDI = 8`, `MAX_TENTATIVI = 8`
  - `CATEGORIE: list[tuple[str, str, int]] = [("biscotti", "en:biscuits", 25), ("cereali", "en:breakfast-cereals", 25), ("yogurt", "en:yogurts", 25), ("bevande", "en:fruit-juices", 13), ("bevande", "en:sodas", 12)]`
  - `PRODOTTI_PER_I_TEST: list[tuple[str, str]]` (codice, categoria) — vuoto in questo task, riempito nel Task 2
  - `CAMPI_OFF = ["code", "product_name", "product_name_it", "brands", "lang", "nutriscore_grade", "nutriments", "allergens_tags", "traces_tags", "ingredients_text_it", "ingredients_text"]`
  - `CHIAVI_NUTRIMENTI = ["energy-kcal_100g", "fat_100g", "sugars_100g", "salt_100g", "proteins_100g"]`
  - `riduci_prodotto(grezzo: dict, categoria: str) -> dict | None`
  - `scegli_prodotti(grezzi: list[dict], categoria: str, quanti: int, gia_presi: set[str]) -> list[dict]`
  - `componi_catalogo(prodotti: list[dict], acquisito_il: str) -> dict`
  - `main() -> None` (rete: ricerca per categoria con cache in `agente/script/cache_off/` esclusa da git, poi prodotti per i test con `/api/v2/product/{codice}`, pausa e nuovi tentativi come la base del branch `catalogo-off`, scrittura di `../data/off/catalogo.json` con `ensure_ascii=False, indent=1`)

- [ ] **Step 1: Test che falliscono**
  - `test_riduci_tiene_solo_i_campi_e_aggiunge_categoria`: chiavi del risultato ⊆ `CAMPI_OFF + ["categoria"]`; `r["categoria"] == "biscotti"`.
  - `test_campo_assente_resta_assente`: grezzo senza `allergens_tags` → `"allergens_tags" not in r` (non `[]`).
  - `test_nutrimenti_ridotti_alle_cinque_chiavi`: chiavi extra (`"energy_100g"`) tolte; chiave mancante resta mancante.
  - `test_scarta_senza_codice_o_nome`: `code` vuoto → `None`; né `product_name_it` né `product_name` → `None`.
  - `test_scegli_salta_doppioni_e_rispetta_quanti`: con `gia_presi={"1"}` il prodotto `"1"` non compare; `len(...) <= quanti`.
  - `test_componi_catalogo_intestazione`: `c["user_agent"] == USER_AGENT`, `c["licenza"].startswith("Open Database License")`, `c["acquisito_il"] == "2026-12-01"`, `c["script"] == "agente/script/scarica_catalogo.py"`.
- [ ] **Step 2:** `.\.venv\Scripts\python -m pytest tests/test_scarica_catalogo.py -v` → FAIL (modulo mancante).
- [ ] **Step 3:** Implementare le funzioni; in testa al file il commento «Basato su `retrieval/catalog/fetch_off.py` del branch `catalogo-off` (ruolo Documenti e retrieval)». Aggiungere `script/cache_off/` a `agente/.gitignore`.
- [ ] **Step 4:** Test → PASS.
- [ ] **Step 5: Commit** `feat(agente): script del catalogo Open Food Facts con output JSON grezzo (C-O02, C-O03, C-O06)`.

---

### Task 2: Acquisizione reale del catalogo (C-O01, C-O04) — **richiede rete, eseguito a mano**

**Files:**
- Modify: `agente/script/scarica_catalogo.py` (`PRODOTTI_PER_I_TEST`)
- Create: `data/off/catalogo.json`
- Create: `agente/tests/test_catalogo_versionato.py`

- [ ] **Step 1:** Chiedere conferma all'utente, poi `.\.venv\Scripts\python script\scarica_catalogo.py` (una sola esecuzione; con la cache, le esecuzioni successive non ripetono le ricerche).
- [ ] **Step 2:** Ispezionare il file con un comando Python a riga singola che stampi, per categoria: numero di prodotti, quanti senza `allergens_tags`, quanti con `traces_tags` non vuoto, quanti con `en:nuts`, distribuzione del Nutri-Score. Scegliere con l'utente i codici per `PRODOTTI_PER_I_TEST` (§ 6.1 della specifica): allergeni presenti, sole tracce, nessun dato sugli allergeni, Nutri-Score diversi, due nomi simili, frutta a guscio diverse con `ingredients_text_it`, una bevanda. Rieseguire lo script.
- [ ] **Step 3: Test** `test_catalogo_versionato.py`: `test_almeno_50_prodotti` (`len(prodotti) >= 50`); `test_quattro_categorie` (`{"biscotti","cereali","yogurt","bevande"}`); `test_intestazione` (user_agent e licenza come nel Task 1); `test_codici_unici`; `test_casi_per_i_test_presenti` (ogni codice di `PRODOTTI_PER_I_TEST` è nel file). Run → PASS.
- [ ] **Step 4:** Verificare sui dati i tag della tabella allergeni del § 7.2 (es. `en:sesame-seeds`, `en:sulphur-dioxide-and-sulphites`) e annotare l'esito in `2026-11-30-agente-verifiche.md`.
- [ ] **Step 5: Commit** `feat(agente): catalogo locale di N prodotti in 4 categorie (C-O01, C-O04)` (N reale nel messaggio).

---

### Task 3: Catalogo in SQLite e `cerca_prodotto` (C-O04, C-O05, C-T02)

**Files:**
- Create: `agente/mcp_prodotti/errori.py`, `agente/mcp_prodotti/testo.py`, `agente/mcp_prodotti/catalogo.py`
- Test: `agente/tests/test_catalogo.py`, `agente/tests/dati/catalogo_piccolo.json` (8 prodotti scritti a mano: due «Oro Saiwa» e «Oro Saiwa Cacao», sei «biscotti» diversi per superare 5 corrispondenze, uno con `nutriscore_grade: "unknown"`, uno senza `nutriments.salt_100g`, una bevanda; codici tipo `"8000000000001"`)

**Interfaces:**
- Produces:
  - `class ErroreStrumento(Exception)` con attributi `codice: str`, `messaggio: str` e metodo `come_dict() -> dict` (`{"codice", "messaggio"}`)
  - `normalizza(testo: str) -> str` — minuscolo, senza accenti (NFD + rimozione dei segni), spazi multipli ridotti, `strip()`
  - `CATEGORIE_AMMESSE = ("biscotti", "cereali", "yogurt", "bevande")`
  - `carica_catalogo(percorso: Path) -> sqlite3.Connection` — tabella `prodotti` con colonne `codice_a_barre TEXT PK, nome, marca, categoria, nutriscore, energia_kcal REAL, grassi_g, zuccheri_g, sale_g, proteine_g, allergens_tags TEXT, traces_tags TEXT, ingredients_text_it TEXT, ingredients_text TEXT, testo_ricerca TEXT`; `row_factory = sqlite3.Row`; tag salvati come JSON o `NULL` se il campo è assente; solleva `ErroreStrumento("catalogo_non_disponibile", …)` se il file manca o non è JSON valido
  - `prodotto(conn, codice_a_barre: str) -> dict | None` — record completo
  - `come_risultato(riga: dict) -> dict` — forma pubblica `{"codice_a_barre","nome","marca","categoria","nutriscore","valori_100g":{"energia_kcal","grassi_g","zuccheri_g","sale_g","proteine_g"}}`
  - `cerca_prodotto(conn, nome: str | None, codice_a_barre: str | None, categoria: str | None) -> dict` — `{"esito":"ok"|"vuoto"|"troppe_corrispondenze", …}` come § 7.1; `ErroreStrumento("parametri_non_validi", …)` per «esattamente uno» e categoria sconosciuta (messaggio con l'elenco ammesso)

- [ ] **Step 1: Test che falliscono**
  - `test_carica_converte_nutriscore_non_valido` (`"unknown"` → `None`), `test_valore_assente_e_null` (sale mancante → `valori_100g["sale_g"] is None`), `test_tag_assente_resta_null` (riga con `allergens_tags` `None` vs `"[]"`)
  - `test_file_mancante_catalogo_non_disponibile` (`pytest.raises(ErroreStrumento)` con `codice == "catalogo_non_disponibile"`)
  - `test_cerca_per_codice_esatto`; `test_cerca_per_nome_tutte_le_parole` («oro saiwa» trova 2, «oro saiwa cacao» trova 1); `test_cerca_per_nome_ignora_accenti_e_maiuscole` («ORÒ SAÌWA» = «oro saiwa»)
  - `test_esattamente_uno_tra_nome_e_codice` (entrambi o nessuno → `parametri_non_validi`); `test_categoria_sconosciuta` (`messaggio` contiene `"biscotti"`)
  - `test_nessun_risultato_vuoto` (`esito == "vuoto"`, `"motivo"` presente); `test_troppe_corrispondenze` («biscotti» → `esito == "troppe_corrispondenze"`, `numero > 5`, `len(esempi) == 5`, esempi nella forma `"nome · marca"`)
- [ ] **Step 2:** Run `pytest tests/test_catalogo.py -v` → FAIL.
- [ ] **Step 3:** Implementare; ricerca per nome = un `testo_ricerca LIKE ?` per parola normalizzata (parametri SQL, mai concatenazione); ordinare per `nome`.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(mcp-prodotti): catalogo in SQLite in memoria e cerca_prodotto (C-O04, C-O05, C-T02)`.

---

### Task 4: `verifica_allergeni` — passo 1 (C-T03, C-T03a, C-T03b, DA-15)

**Files:**
- Create: `agente/mcp_prodotti/allergeni.py`
- Test: `agente/tests/test_allergeni.py`

**Interfaces:**
- Consumes: `normalizza`, `prodotto`, `ErroreStrumento` (Task 3)
- Produces:
  - `TABELLA: dict[str, tuple[str, str, list[str] | None]]` — chiave = nome normalizzato; valore = (tag OFF, categoria italiana, parole per il passo 2 o `None`); le 14 categorie e i sinonimi del § 7.2 della specifica
  - `verifica_su_prodotto(record: dict, allergeni: list[str]) -> list[dict]` — una voce per allergene: `{"richiesto","tag","verificato_come","esito","campo","motivo"?}`
  - `verifica_allergeni(conn, codice_a_barre: str, allergeni: list[str]) -> dict` — `{"esito":"ok","codice_a_barre","nome","marca","allergeni":[…]}`; `prodotto_non_trovato`; elenco vuoto → `parametri_non_validi`

- [ ] **Step 1: Test che falliscono** (record costruiti a mano nel test, stessi campi della tabella `prodotti`):
  - `test_regola1_non_riconosciuto` («kiwi» → `non verificabile`, `motivo` contiene «14 allergeni»)
  - `test_regola2_presente` (`en:milk` in allergens → `presente`, `campo == "allergens_tags"`)
  - `test_regola3_tracce` (`en:nuts` solo in traces → `tracce`, `campo == "traces_tags"`)
  - `test_regola4_assente_con_dati` (ingredienti presenti, allergens `[]` → `assente`)
  - `test_regola5_senza_dati` (allergens `NULL` → `non verificabile`, `campo is None`)
  - `test_lista_vuota_senza_ingredienti_non_verificabile` (allergens `[]`, nessun ingrediente → `non verificabile`) — Review Focus 4
  - `test_sinonimi_stessa_categoria` («noci», «nocciole», «frutta a guscio» → `tag == "en:nuts"`)
  - `test_verificato_come_per_nome_specifico` («nocciole» → `verificato_come == "frutta a guscio (categoria)"`)
  - `test_allergene_con_accenti_e_spazi` (« Frutta  a GUSCIO » come «frutta a guscio») — Review Focus 3
  - `test_codice_inesistente` e `test_elenco_vuoto` (codici d'errore)
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implementare (regole nell'ordine esatto del § 7.2). **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(mcp-prodotti): verifica_allergeni deterministica per categoria (C-T03, C-T03a, C-T03b)`.

---

### Task 5: `confronta_prodotti` e server MCP `mcp-prodotti` (C-T04, COM-03, COM-06)

**Files:**
- Create: `agente/mcp_prodotti/confronto.py`, `agente/mcp_prodotti/server.py`
- Test: `agente/tests/test_confronto.py`, `agente/tests/test_server_mcp_prodotti.py`

**Interfaces:**
- Consumes: Task 3 e 4
- Produces:
  - `confronta_su_prodotti(records: list[dict]) -> dict` e `confronta_prodotti(conn, codici_a_barre: list[str]) -> dict` — forma del § 7.3 (`"confronto"` con chiavi `energia_kcal, grassi_g, zuccheri_g, sale_g, proteine_g, nutriscore`; `"unita": "per 100 g (per 100 ml nelle bevande)"`)
  - `server.py`: `mcp = FastMCP("mcp-prodotti", host="0.0.0.0", port=8001, streamable_http_path="/mcp")` (firma verificata nel Task 0); tre strumenti `cerca_prodotto(nome, codice_a_barre, categoria)`, `verifica_allergeni(codice_a_barre, allergeni)`, `confronta_prodotti(codici_a_barre)` che restituiscono `CallToolResult` con testo JSON, e `isError=True` + `ErroreStrumento.come_dict()` in caso di errore; descrizioni con quando usarli, categorie ammesse e formato; catalogo caricato all'avvio da `CATALOGO_PATH` (default `/data/off/catalogo.json`), con il server che resta su anche se il caricamento fallisce; `main()`

- [ ] **Step 1: Test che falliscono**
  - `test_confronto_minimo_massimo_differenza` (zuccheri 20 e 25 → minimo il primo, `differenza == 5`)
  - `test_valore_mancante_escluso` (sale assente in uno → codice in `esclusi` con `motivo == "dato assente"`)
  - `test_ordine_nutriscore` (`c`, `a`, `e` → ordine `a, c, e`; `null` in `esclusi`)
  - `test_numero_codici_non_valido` (1 o 6 codici, duplicati → `parametri_non_validi`); `test_codici_inesistenti` (`prodotto_non_trovato`, messaggio con i codici mancanti)
  - `test_server_elenca_tre_strumenti` (nomi esatti; primo parametro di `cerca_prodotto` = `nome`)
  - `test_server_errore_e_json` (chiamata in-process con argomenti non validi → `isError` vero e testo JSON con `codice`)
  - `test_server_senza_catalogo` (`CATALOGO_PATH` inesistente → ogni strumento risponde `catalogo_non_disponibile`)
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implementare. **Step 4:** Run → PASS; poi a mano: `$env:CATALOGO_PATH="..\data\off\catalogo.json"; .\.venv\Scripts\python -m mcp_prodotti.server` parte su `:8001` (Ctrl+C per chiudere).
- [ ] **Step 5: Commit** `feat(mcp-prodotti): confronta_prodotti e server MCP Streamable HTTP sulla porta 8001 (C-T04, COM-03, COM-06)`.

---

### Task 6: Configurazione, errori ed eventi SSE del servizio agente

**Files:**
- Create: `agente/agente/config.py`, `agente/agente/errori.py`, `agente/agente/eventi.py`
- Test: `agente/tests/test_eventi.py`, `agente/tests/test_config.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Config` con i campi del § 17 della specifica (`lm_studio_url`, `mcp_prodotti_url`, `mcp_linee_guida_url`, `max_iterazioni`, `tempo_massimo_turno_s`, `margine_chiusura_s`, `timeout_strumento_s`, `intervallo_ping_s`, `contesto_caricamento_token`, `contesto_predefinito_token`, `riserva_turno_token`, `livello_log`) e `Config.da_env(env: Mapping[str, str] = os.environ) -> Config` (valore non numerico → `ValueError` con il nome della variabile)
  - `MESSAGGI: dict[str, str]` — i 12 codici con i testi esatti del § 15; `class ErroreAgente(Exception)` con `codice`, `messaggio` (default `MESSAGGI[codice]`, sovrascrivibile per `lm_studio_errore`)
  - `formatta_evento(tipo: str, dati: dict, ts_ms: int | None = None) -> str` — aggiunge `ts_ms` intero
  - `async def flusso_con_ping(coda: asyncio.Queue, intervallo_s: float) -> AsyncIterator[str]` — legge `(tipo, dati)` dalla coda; `None` = fine; dopo `intervallo_s` senza elementi produce `ping`

- [ ] **Step 1: Test che falliscono**
  - `test_formato_evento` (`"event: fase\ndata: {...}\n\n"`; `json.loads(data)["ts_ms"]` è `int`)
  - `test_ts_ms_sempre_intero` (anche con orologio decimale)
  - `test_ping_dopo_silenzio` (coda vuota, `intervallo_s=0.05` → primo elemento contiene `event: ping`)
  - `test_fine_coda_chiude_flusso`
  - `test_config_default` (tutti i default del § 17) e `test_config_valore_non_numerico`
  - `test_messaggi_dodici_codici` (`set(MESSAGGI)` uguale ai 12 codici del § 15)
- [ ] **Step 2:** FAIL. **Step 3:** Implementare. **Step 4:** PASS.
- [ ] **Step 5: Commit** `feat(agente): configurazione, codici d'errore ed eventi SSE con ping (DA-18, COM-10)`.

---

### Task 7: Client LM Studio e lettura dello stream (COM-01, ADR-004, ADR-010)

**Files:**
- Create: `agente/agente/lmstudio.py`
- Test: `agente/tests/test_lmstudio.py` (pezzi costruiti con `openai.types.chat.ChatCompletionChunk.model_validate({...})`, così hanno i campi non standard veri)

**Interfaces:**
- Consumes: `ErroreAgente` (Task 6)
- Produces:
  - `converti_modelli(risposta_lmstudio: dict) -> list[dict]` — regole del § 8.2; modelli malformati scartati
  - `traduci_livello(livello: str | None) -> str | None` — `off`→`"none"`, `low|medium|high` invariati, `None`/`"on"`→`None`
  - `@dataclass class StatoModello: esiste: bool; caricato: bool; contesto: int | None`
  - `class LMStudio` (costruttore `LMStudio(url: str)`): `async elenco_grezzo() -> dict`; `async stato(modello: str) -> StatoModello`; `async carica(modello: str, contesto: int) -> None`; `async avvia_chat(modello, messaggi, strumenti, reasoning_effort, tool_choice) -> AsyncIterator[ChatCompletionChunk]`. Errori mappati su `lm_studio_non_raggiungibile`, `modello_non_trovato`, `caricamento_modello_fallito`, `contesto_superato` (testo verificato nel Task 0), `lm_studio_errore`
  - `class SeparatoreThink` — `aggiungi(pezzo: str) -> list[tuple[str, str]]` (`("pensiero"|"testo", testo)`), `fine() -> list[tuple[str, str]]` (porting di `ponte.rs`)
  - `@dataclass class ChiamataStrumento: id: str; nome: str; argomenti_json: str`
  - `@dataclass class RispostaModello: testo: str; chiamate: list[ChiamataStrumento]; token_generati: int | None; pezzi: int; t_primo: float | None; t_ultimo: float | None; testo_inviato: bool`
  - `async def leggi_stream(pezzi: AsyncIterator, emetti: Callable[[str, dict], Awaitable[None]], ragionamento_aperto: bool, orologio: Callable[[], float] = time.monotonic) -> RispostaModello` — pensiero → `fase: ragionamento` (se non già aperta) + `thinking_delta`; regola del buffer di 200 caratteri (§ 9.4) con `fase: scrittura` + `text_delta`; ricomposizione di `tool_calls`; testo intermedio → `thinking_delta`; errore a metà → `ErroreAgente("lm_studio_interrotto")`
  - `sembra_chiamata_testuale(testo: str) -> bool` — `<tool_call>` o `{"name"` all'inizio

- [ ] **Step 1: Test che falliscono**
  - `test_converti_modelli` (esclude embedding, legge capacità, `ragionamento` `{"livelli","predefinito"}` o `None`); `test_modello_malformato_scartato` (`display_name` numerico → assente dal risultato, gli altri presenti)
  - `test_traduci_livello` (i 6 casi)
  - `test_think_spezzato_tra_pezzi` (stessi pezzi e stesso risultato del test `think_spezzato_tra_pezzi` di `ponte.rs`)
  - `test_pensiero_da_reasoning_content` e `test_pensiero_da_reasoning` (→ eventi `fase ragionamento` poi `thinking_delta`)
  - `test_tool_calls_a_pezzi` (argomenti spezzati su 3 pezzi → una `ChiamataStrumento` con JSON completo)
  - `test_testo_prima_di_chiamata_e_pensiero` (testo breve + chiamata → nessun `text_delta`, un `thinking_delta`)
  - `test_testo_finale_dopo_buffer` (testo > 200 caratteri senza chiamate → `fase scrittura` prima del primo `text_delta`; `testo_inviato` vero)
  - `test_pezzo_usage_con_choices_vuoto` (nessuna eccezione, `token_generati` letto)
  - `test_errore_a_meta_stream` (`ErroreAgente` con `codice == "lm_studio_interrotto"`)
  - `test_sembra_chiamata_testuale`
- [ ] **Step 2:** FAIL. **Step 3:** Implementare (`AsyncOpenAI(base_url=f"{url}/v1", api_key="lm-studio")`; elenco e caricamento con `httpx`, timeout 3 s per lo stato). **Step 4:** PASS.
- [ ] **Step 5: Commit** `feat(agente): client LM Studio con lettura dello stream, pensiero e chiamate a strumento (COM-01)`.

---

### Task 8: Cronologia, strumenti dei turni precedenti e troncamento (ADR-014, ADR-015, DA-11)

**Files:**
- Create: `agente/agente/cronologia.py`
- Test: `agente/tests/test_cronologia.py`

**Interfaces:**
- Consumes: `ErroreAgente` (Task 6)
- Produces:
  - `costruisci_messaggi(prompt: str, messaggi_app: list[dict]) -> list[dict]` — `system` + cronologia OpenAI; per ogni `assistente` con `strumenti` non vuoto: un `assistant` con `tool_calls` (id `storico-<turno>-<n>`, `arguments` = JSON di `argomenti`), un `tool` per chiamata con contenuto `"[turno precedente] " + risultato_sintesi` (o `"[turno precedente] errore"` se `null`), poi l'`assistant` con il testo
  - `stima_token(messaggi: list[dict] | str) -> int` — `ceil(caratteri / 3)` sull'intero JSON dei messaggi
  - `OMESSA = "[risposta omessa: usare gli strumenti elencati per recuperare i dati]"`
  - `tronca(messaggi: list[dict], spazio_token: int) -> list[dict]` — regola unica del § 11.4; solleva `ErroreAgente("contesto_superato")`
  - `spazio_cronologia(contesto: int, prompt_e_strumenti: list[dict] | str, riserva: int) -> int`

- [ ] **Step 1: Test che falliscono**
  - `test_ruoli_tradotti`; `test_strumenti_diventano_tool_calls` (ordine `assistant(tool_calls)`, `tool`, `assistant(testo)`; `tool_call_id` coerenti); `test_senza_campo_strumenti_funziona`
  - `test_tronca_non_serve` (sotto lo spazio → messaggi invariati)
  - `test_tronca_omette_dalla_piu_vecchia` (prima la risposta più vecchia diventa `OMESSA`, la seconda no se basta)
  - `test_tronca_conserva_utente_e_ultima_risposta` (tutti gli `user` identici; ultimo `assistant` intatto; messaggi `tool` presenti) — Review Focus 5
  - `test_tronca_impossibile_contesto_superato` (spazio minuscolo → `ErroreAgente`, `codice == "contesto_superato"`) — Review Focus 5
  - `test_stima_token_prudente` (`stima_token("a" * 300) == 100`)
- [ ] **Step 2:** FAIL. **Step 3:** Implementare. **Step 4:** PASS.
- [ ] **Step 5: Commit** `feat(agente): cronologia con strumenti dei turni precedenti e troncamento (DA-11, C-F02)`.

---

### Task 9: Fonti, metriche e prompt di sistema (COM-05, DA-16, C-C01..03)

**Files:**
- Create: `agente/agente/fonti.py`, `agente/agente/metriche.py`, `agente/agente/prompt.py`
- Test: `agente/tests/test_fonti.py`, `agente/tests/test_metriche.py`, `agente/tests/test_prompt.py`

**Interfaces:**
- Produces:
  - `etichetta(direttiva: str, pagina: int) -> str` → `"[direttiva 6, pag. 92]"`
  - `trova_citazioni(testo: str) -> list[tuple[str, int]]` — espressione regolare tollerante del § 12, ordine di prima comparsa, senza doppioni
  - `scegli_fonti(testo: str, risultati: list[dict]) -> tuple[list[dict], int]` — fonti nel formato dell'evento `sources` (mappatura del contratto RAG) e numero di citazioni senza corrispondenza
  - `class Metriche(orologio: Callable[[], float] = time.monotonic)`: `inizio_turno()`, `inizio_chiamata()`, `registra(risposta: RispostaModello)` (Task 7), `risultato() -> dict` con `ttft_ms`, `token_al_secondo`, `token_generati`, `durata_ms` come § 13
  - `prompt_sistema(categorie: Sequence[str], strumenti_mancanti: Sequence[str]) -> str` — contenuti del § 14, con un esempio di risposta citata nel formato di `etichetta`

- [ ] **Step 1: Test che falliscono**
  - Fonti: `test_citazioni_formati_tolleranti` (`"[direttiva 6, pag. 92]"`, `"(dir. 6, p. 92)"`, `"Direttiva 6 pagina 92"` → `("6", 92)`); `test_fonte_solo_se_nei_risultati` (citazione assente dai risultati → esclusa, conteggio non validi = 1); `test_doppioni_per_chunk_id`; `test_nessuna_citazione_nessuna_fonte`; `test_url_vuoto_diventa_null`; `test_pagina_intera_e_direttiva_stringa`
  - Metriche: `test_ttft_dalla_prima_chiamata` (orologio finto: caricamento escluso); `test_token_sommati_e_tempo_generazione` (due chiamate, strumenti in mezzo esclusi; una cifra decimale); `test_token_al_secondo_null_se_tempo_zero`; `test_tutti_interi_tranne_token_al_secondo`
  - Prompt: `test_prompt_contiene_regole` (contiene `"verificare l'etichetta"`, `"medico"`, `"confronta_prodotti"`, `"verifica_allergeni"`, un'etichetta `"[direttiva"`, `"risposta omessa"`); `test_prompt_strumento_mancante` (nome presente nella riga di indisponibilità)
- [ ] **Step 2:** FAIL. **Step 3:** Implementare. **Step 4:** PASS.
- [ ] **Step 5: Commit** `feat(agente): fonti dalle citazioni, metriche del turno e prompt di sistema (COM-05, DA-16, C-C01, C-C02, C-C03)`.

---

### Task 10: Client MCP, esiti e sintesi degli strumenti (COM-03, COM-06)

**Files:**
- Create: `agente/agente/strumenti.py`, `agente/tests/finti.py` (parte strumenti)
- Test: `agente/tests/test_strumenti.py`, `agente/tests/test_strumenti_integrazione.py` (marcato `integrazione`)

**Interfaces:**
- Consumes: `etichetta` (Task 9)
- Produces:
  - `schema_openai(nome: str, descrizione: str, input_schema: dict) -> dict`
  - `@dataclass class EsitoStrumento: esito: Literal["ok","vuoto","errore"]; per_modello: str; sintesi: str | None; errore: str | None; passaggi: list[dict]` (risultati di `cerca_linee_guida`, vuoto per gli altri)
  - `interpreta(nome: str, testo: str, is_error: bool) -> EsitoStrumento` — tabella esiti del § 10.1; testo non JSON con `is_error` → `errore` con il testo come messaggio
  - `sintesi(nome: str, dati: dict) -> str` — formati del § 10.1, troncata a 300 caratteri
  - `per_modello(nome: str, dati: dict) -> str` — compatto; per `cerca_linee_guida` righe `"[direttiva N, pag. P] sezione — testo"`
  - `class Strumenti` (protocollo usato dal grafo): attributi `tools_openai: list[dict]`, `non_disponibili: list[str]`; metodo `async esegui(nome: str, argomenti_json: str) -> EsitoStrumento` (argomenti non JSON o nome sconosciuto → `EsitoStrumento("errore", …)`; timeout `timeout_strumento_s`)
  - `@asynccontextmanager async def apri_strumenti(config: Config) -> AsyncIterator[Strumenti]` — una sessione per server, aperte in parallelo con timeout 5 s; server non raggiungibile → suoi strumenti in `non_disponibili`
  - `tests/finti.py`: `class StrumentiFinti(Strumenti)` con risposte programmabili per nome

- [ ] **Step 1: Test che falliscono**
  - `test_schema_openai_forma` (`{"type":"function","function":{"name","description","parameters"}}`)
  - `test_interpreta_ok_vuoto_troppe_errore` (4 casi → `ok`, `vuoto`, `vuoto`, `errore`); `test_errore_testo_libero_sdk` (testo non JSON con `is_error` → `errore`)
  - `test_sintesi_cerca_prodotto` (= `"2 prodotti: Oro Saiwa · Saiwa · 8001234567890; Pavesini · Pavesi · 8001234567891"`); `test_sintesi_verifica_allergeni`; `test_sintesi_linee_guida` (= `"3 passaggi: dir. 6 p. 92, dir. 6 p. 93, dir. 9 p. 120"`); `test_sintesi_massimo_300`
  - `test_per_modello_linee_guida_ha_etichette`
  - `test_integrazione_mcp_prodotti` (marcato: avvia `python -m mcp_prodotti.server` con `CATALOGO_PATH=tests/dati/catalogo_piccolo.json` in un sottoprocesso su porta libera, apre `apri_strumenti`, `list_tools` contiene i tre nomi, `esegui("cerca_prodotto", '{"nome": "oro saiwa"}')` → `ok`)
  - `test_server_spento_strumenti_non_disponibili` (URL su porta chiusa → `non_disponibili` contiene i nomi attesi, nessuna eccezione)
- [ ] **Step 2:** FAIL. **Step 3:** Implementare (API del client verificate nel Task 0). **Step 4:** `pytest -v` → PASS; `pytest -m integrazione -v` → PASS.
- [ ] **Step 5: Commit** `feat(agente): client MCP con esiti e sintesi degli strumenti (COM-03, COM-06)`.

---

### Task 11: Grafo LangGraph e turno completo (COM-02, COM-05, COM-06)

**Files:**
- Create: `agente/agente/grafo.py`; completa `agente/tests/finti.py` (`LMStudioFinto`)
- Test: `agente/tests/test_grafo.py`

**Interfaces:**
- Consumes: Task 6–10
- Produces:
  - `class StatoTurno(TypedDict)`: `messaggi`, `iterazioni: int`, `inizio: float`, `passaggi_linee_guida: list[dict]`, `testo_finale: str`, `ultima: RispostaModello | None`, `chiusura: bool`
  - `instrada(stato: StatoTurno, config: Config, ora: float) -> Literal["strumenti", "chiusura", "fine"]` — le tre righe del § 10.2
  - `costruisci_grafo(lm: LMStudio, strumenti: Strumenti, config: Config, emetti, metriche: Metriche, modello: str, reasoning_effort: str | None)` → grafo compilato con nodi `modello`, `strumenti`, `chiusura`
  - `async def esegui_turno(richiesta: dict, config: Config, lm: LMStudio, apri: Callable[[Config], AsyncContextManager[Strumenti]], emetti: Callable[[str, dict], Awaitable[None]]) -> None` — sequenza del § 8.4: stato del modello (eventuale caricamento con `contesto_caricamento_token`), `fase`, cronologia + troncamento, grafo, `sources` (se ci sono), `metrics`, `done`; ogni `ErroreAgente` → evento `error` e fine; eccezioni impreviste → `errore_interno_agente` (dettaglio solo nei log)
  - `tests/finti.py`: `class LMStudioFinto` con `stato()` programmabile e una lista di risposte scritte a mano (pezzi già pronti per `leggi_stream`)

- [ ] **Step 1: Test che falliscono** (tutti con `LMStudioFinto` e `StrumentiFinti`; si raccolgono gli eventi emessi)
  - `test_risposta_senza_strumenti` (eventi: `fase lettura_prompt`, …, `fase scrittura`, `text_delta`, `metrics`, `done`)
  - `test_caricamento_modello` (modello non caricato → `fase caricamento_modello` poi `fase lettura_prompt`; `carica` chiamato con 16384)
  - `test_ciclo_con_strumenti_e_arresto` (risposta 1 con 2 chiamate, risposta 2 finale → `tool_start` inv-1, inv-2, due `tool_end` con `nome`, una sola `fase ragionamento` all'inizio della seconda chiamata, `done`)
  - `test_max_iterazioni_chiusura` (modello che chiama sempre strumenti, `max_iterazioni=2` → ultima chiamata con `tool_choice="none"`, risposta finale, `done`); `test_chiusura_fallita_limite_iterazioni` (→ `error` `limite_iterazioni`)
  - `test_tempo_massimo` (orologio finto oltre `tempo_massimo_turno_s - margine_chiusura_s` → chiusura; se fallisce `tempo_esaurito`)
  - `test_strumento_in_errore_non_fatale` (`tool_end` `errore`, turno concluso con `done`)
  - `test_argomenti_non_json_errore_non_fatale` e `test_strumento_sconosciuto_errore_non_fatale` — Review Focus 2
  - `test_chiamata_testuale_riprova_una_volta` (prima `<tool_call>…` poi risposta valida → `done`; due volte → `risposta_modello_non_valida`)
  - `test_risposta_vuota`; `test_modello_non_trovato`; `test_lm_studio_spento`
  - `test_fonti_solo_citate` (risultati di `cerca_linee_guida` con 3 passaggi, testo che ne cita 1 → `sources` con 1 fonte); `test_nessuna_fonte_senza_citazioni` (nessun evento `sources`)
  - `test_contesto_superato_durante_il_turno` (contesto piccolo, risultati degli strumenti che lo superano prima della seconda chiamata → `error` `contesto_superato`)
  - `test_strumento_mcp_non_disponibile` (`non_disponibili=["cerca_linee_guida"]` → lo strumento non è tra i `tools` passati al modello e il prompt contiene la riga di indisponibilità)
  - `test_eventi_tutti_con_ts_ms_e_fine_garantita` (in tutti gli scenari sopra l'ultimo evento è `done` o `error`; dopo un `error` nessun `metrics`)
- [ ] **Step 2:** FAIL. **Step 3:** Implementare (API LangGraph verificata nel Task 0; l'instradamento resta una funzione di poche righe leggibile da sola). **Step 4:** PASS.
- [ ] **Step 5: Commit** `feat(agente): grafo LangGraph con arresto, massimo di iterazioni e tempo massimo (COM-02, COM-05, COM-06)`.

---

### Task 12: Servizio HTTP FastAPI (contratto app ↔ agente)

**Files:**
- Create: `agente/agente/server.py`
- Test: `agente/tests/test_server.py` (con `httpx.AsyncClient(transport=httpx.ASGITransport(app=…))`)

**Interfaces:**
- Consumes: Task 6, 7, 10, 11
- Produces:
  - `valida_richiesta(corpo: object) -> dict` — solleva `ErroreAgente("richiesta_non_valida")` per i casi del § 8.3
  - `crea_app(config: Config, lm: LMStudio, apri: Callable) -> FastAPI` — `GET /health` → `{"stato":"ok"}`; `GET /models` → `{"modelli": converti_modelli(...)}` o `503 {"errore":{"codice","messaggio"}}`; `POST /chat` → `StreamingResponse(media_type="text/event-stream")` alimentata da `flusso_con_ping` su una coda riempita da un task con `esegui_turno`; alla chiusura del client il task viene cancellato
  - `app = crea_app(Config.da_env(), LMStudio(...), apri_strumenti)` per uvicorn (`agente.server:app`)

- [ ] **Step 1: Test che falliscono**
  - `test_health_senza_lm_studio` (200 anche con `LMStudioFinto` «spento»)
  - `test_models_ok` e `test_models_lm_studio_spento_503`
  - `test_chat_json_rotto_200_con_error` (corpo `"{"` → status 200, unico evento `error` `richiesta_non_valida`); `test_chat_versione_sbagliata`; `test_chat_ultimo_non_utente`
  - `test_chat_flusso_completo` (scenario finto → eventi nell'ordine, `content-type` `text/event-stream`)
  - `test_chat_ping_durante_attesa` (`LMStudioFinto` che attende, `intervallo_ping_s=0.05` → almeno un `ping` prima del primo `text_delta`)
  - `test_chat_annullata_chiude_il_turno` (il client chiude dopo il primo evento → il task del turno risulta cancellato, `LMStudioFinto` registra la chiusura) — Review Focus 1
- [ ] **Step 2:** FAIL. **Step 3:** Implementare (comportamento alla disconnessione come verificato nel Task 0). **Step 4:** PASS.
- [ ] **Step 5:** Prova a mano dell'agente sull'host: avviare `mcp_prodotti.server` (8001) e `uvicorn agente.server:app --port 8000` con `LM_STUDIO_URL=http://localhost:1234`, `MCP_*_URL` su `localhost`; da Git Bash `curl http://localhost:8000/health`, `curl http://localhost:8000/models`, `curl -N -X POST http://localhost:8000/chat -H "Content-Type: application/json" -d '{"versione":"0.1","modello":"<id>","livello_ragionamento":"off","messaggi":[{"ruolo":"utente","contenuto":"Gli Oro Saiwa contengono latte?"}]}'`. Annotare l'esito nel resoconto del task.
- [ ] **Step 6: Commit** `feat(agente): servizio HTTP /health, /models, /chat in SSE (COM-10, CONS-06c)`.

---

### Task 13: Docker e prova con l'app (CONS-06a, CONS-06c)

**Files:**
- Create: `agente/Dockerfile`, `agente/.dockerignore`, `agente/docker-compose.agente.yml`

**Interfaces:**
- Produces: immagine `python:3.12-slim` con `requirements.txt`, pacchetti `agente` e `mcp_prodotti`, `CMD ["uvicorn", "agente.server:app", "--host", "0.0.0.0", "--port", "8000"]`; override `docker-compose.agente.yml` con i servizi `agente` e `mcp-prodotti` (§ 5.1 della specifica, variabili del § 17, `./data/off:/data/off:ro`, `extra_hosts`) e `AGENTE_URL: http://agente:8000` per `app`. È anche il blocco da proporre per `docker-compose.yml`.

- [ ] **Step 1:** `docker compose -f docker-compose.yml -f agente/docker-compose.agente.yml up --build` dalla root (path dell'override verificati); `docker compose ps` mostra `agente` e `mcp-prodotti` attivi.
- [ ] **Step 2:** Nell'interfaccia (`http://localhost:8080`): elenco modelli visibile; domanda «Gli Oro Saiwa contengono latte?» → passaggi «Lettura domanda», righe strumento, «Scrittura risposta», metriche.
- [ ] **Step 3:** CONS-06c: LM Studio spento → `/models` non disponibile, invio → errore nella conversazione, interfaccia usabile; `mcp-prodotti` fermato → la risposta dichiara che il catalogo non è disponibile.
- [ ] **Step 4: Commit** `feat(agente): immagine Docker unica per agente e mcp-prodotti, override di prova del compose (CONS-06a, CONS-06c)`.

---

### Task 14: Casi di prova con modello vero e scelta del modello (CONS-04, CONS-05, DA-14)

**Files:**
- Create: `valutazione/agente/riepilogo.md`, `valutazione/agente/tc-<nn>-<modello>.md` (uno per caso e modello)
- Modify: `agente/agente/config.py` solo se le misure cambiano i default di `MAX_ITERAZIONI` o `TEMPO_MASSIMO_TURNO_S` (con test aggiornati)

- [ ] **Step 1:** Con tutto in Docker e LM Studio (contesto 16k, chat e bge-m3 caricati a mano), eseguire TC-01, 02, 03 (esempio della traccia), 04, 05, 06, 07 e la conversazione lunga a 8k (§ 18.3) con un primo modello candidato; registrare ogni caso con i campi del § 18.3 e del § 22 della specifica.
- [ ] **Step 2:** Ripetere i casi sugli altri candidati del § 18.4 disponibili; riempire `riepilogo.md` (una riga per modello: casi superati, citazioni ricevuti/citati/non validi dai log, tempo medio per turno, token/s, funziona a 8k sì/no) e la sezione «Limiti noti» con quelli del § 20 della specifica confermati o smentiti dalle prove.
- [ ] **Step 3:** Proporre all'utente 1–2 modelli consigliati e, se servono, i valori di `MAX_ITERAZIONI`, `TEMPO_MASSIMO_TURNO_S` e `TIMEOUT_TOTALE_S` (quest'ultimo è dell'app: solo proposta).
- [ ] **Step 4: Commit** `test(agente): casi di prova TC-01..07 con modelli locali e confronto (CONS-04, CONS-05, DA-14)`.

---

### Task 15: `verifica_allergeni` — passo 2, ricerca negli ingredienti (ADR-012)

**Files:**
- Modify: `agente/mcp_prodotti/allergeni.py`
- Test: `agente/tests/test_allergeni.py`

**Interfaces:**
- Produces: `cerca_tipo_negli_ingredienti(record: dict, parole: list[str]) -> str | None` — campo in cui compare (`"ingredients_text_it"` o `"ingredients_text"`) o `None`; usata da `verifica_su_prodotto` solo per frutta a guscio e cereali con glutine e solo se il tag è in `allergens_tags`. Formato del risultato invariato.

- [ ] **Step 1: Test che falliscono**
  - `test_nocciole_trovate_negli_ingredienti` (`en:nuts` + «pasta di nocciole» → `presente`, `campo == "ingredients_text_it"`)
  - `test_nocciole_non_trovate_non_verificabile` (`en:nuts` + sole mandorle → `non verificabile`, `motivo` contiene «nocciole»)
  - `test_noce_moscata_non_conta` («noce moscata» non è «noci»)
  - `test_senza_e_puo_contenere_esclusi` («senza nocciole», «può contenere nocciole» non danno `presente`)
  - `test_parole_intere` («nocciolato» non vale come «nocciola» se non è nella lista)
  - `test_testo_inglese` («hazelnuts» in `ingredients_text`)
  - `test_assente_solo_da_categoria` (categoria assente → `assente` come nel passo 1, senza ricerca)
- [ ] **Step 2:** FAIL. **Step 3:** Implementare. **Step 4:** PASS (anche tutti i test del Task 4).
- [ ] **Step 5: Commit** `feat(mcp-prodotti): ricerca del tipo di allergene negli ingredienti, passo 2 (C-T03, DA-15)`.

---

### Task 16: Documentazione e proposte per la pull request (COM-03, COM-10, ORG-01)

**Files:**
- Modify: `agente/AGENTS.md` (struttura dei moduli con una riga ciascuno, comandi verificati), `docs/agenti/stato-avanzamento.md` (righe del ruolo)
- Create: `agente/PROPOSTE-PR.md` — testi da incollare nella pull request: blocco del compose (dall'override del Task 13), variabili per `.env.example`, testi del README (prerequisiti: LM Studio ≥ 0.4.8, contesto ≥ 16k, pensiero spento o basso, chat e bge-m3 caricati a mano, rischio di memoria con più modelli grandi; tabella dei tre strumenti con nome, descrizione, parametri, risultato, errori; comando dello script e licenza ODbL; modelli consigliati dal Task 14); promemoria per togliere l'agente ponte
- Create: `docs/umani/studio-agente.md` — spiegazione per la lavagna: ciclo del grafo, lettura dello stream, regole degli allergeni, troncamento, fonti, con «Alla lavagna» per ciascuna sezione (ORG-01)

- [ ] **Step 1:** Scrivere i tre file; frontmatter e wikilink secondo le convenzioni del vault.
- [ ] **Step 2:** `.\.venv\Scripts\python -m pytest -v` e `-m integrazione` → tutto PASS; riportarne il numero nel resoconto.
- [ ] **Step 3: Commit** `docs(agente): struttura, comandi, proposte per compose e README, materiale di studio (COM-03, COM-10, ORG-01)`.
