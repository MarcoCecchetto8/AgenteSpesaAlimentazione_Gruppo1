---
tags: [piano, agente, verifiche, api]
stato: accettata
aggiornato: 2026-12-01
---

# Verifiche delle API del componente Agente (Task 0)

Risultati delle verifiche richieste da [[2026-11-30-agente-design]] (§ 5.3, § 9, § 10.1, § 22-23), fatte prima di scrivere il codice. Esiti possibili: **verificato**, **parzialmente**, **da verificare nel Task 14** (serve una chiamata di chat con un modello vero, che in questo Task non si poteva fare). Piano: [[2026-11-30-agente-piano]].

Versioni installate in `agente/.venv` (Python 3.12): `langgraph==1.2.24`, `openai==3.60.0`, `fastapi==0.165.0`, `uvicorn==0.55.0`, `httpx==0.29.0`, `pydantic==2.14.4`, `mcp==1.30.0`. LM Studio in esecuzione su `http://localhost:1234` (solo richieste GET in lettura).

Le prove con codice sono state fatte con piccoli script usa e getta (non versionati) che usano il codice installato.

## 1. FastMCP: costruttore, avvio, chiamata in-process

**Esito: verificato.**

- `FastMCP.__init__(self, name=None, instructions=None, website_url=None, icons=None, auth_server_provider=None, token_verifier=None, event_store=None, retry_interval=None, *, tools=None, debug=False, log_level='INFO', host='127.0.0.1', port=8000, mount_path='/', sse_path='/sse', message_path='/messages/', streamable_http_path='/mcp', json_response=False, stateless_http=False, ...)`. `host`, `port` e `streamable_http_path` sono parametri del costruttore, come in `rag/server_mcp.py` (`FastMCP("mcp-linee-guida", host="0.0.0.0", port=8002, streamable_http_path="/mcp")`).
- `FastMCP.run(self, transport: Literal['stdio','sse','streamable-http'] = 'stdio', mount_path=None) -> None`: `mcp.run(transport="streamable-http")` come in `rag/server_mcp.py`.
- Chiamata in-process nei test: `await mcp.call_tool(name: str, arguments: dict[str, Any])`. Forma restituita, provata:
  - strumento che restituisce `CallToolResult(content=[TextContent(...)])` → restituisce lo **stesso `CallToolResult`** (`isError=False`, `content=[TextContent]`);
  - strumento che restituisce `CallToolResult(isError=True, ...)` → `CallToolResult` con `isError=True` (nessuna eccezione);
  - strumento che restituisce un `dict` → **lista** `[TextContent]` con il JSON come testo (non un `CallToolResult`);
  - strumento che solleva un'eccezione → **solleva `mcp.server.fastmcp.exceptions.ToolError`** («Error executing tool boom: kaboom»); argomenti non validi (tipi sbagliati) → `ToolError` con il testo della validazione pydantic. Nei test in-process occorre quindi gestire `ToolError`; attraverso HTTP lo stesso errore arriva invece come `CallToolResult(isError=True)` (vedi § 2).
  - Conseguenza per il design (§ 7): restituire sempre `CallToolResult` esplicito, come fa `rag/server_mcp.py`; i test in-process leggono `.isError` e `.content[0].text`.
- Fonte: `agente/.venv/Lib/site-packages/mcp/server/fastmcp/server.py`; prova eseguita con un server di prova su `127.0.0.1:8765`.

## 2. Client Streamable HTTP e ClientSession

**Esito: verificato** (prova reale: server `FastMCP` su HTTP + client).

- `mcp.client.streamable_http.streamablehttp_client(url: str, headers=None, timeout: float | timedelta = 30, sse_read_timeout: float | timedelta = 300, terminate_on_close=True, httpx_client_factory=..., auth=None)`: gestore di contesto asincrono che restituisce la terna `(read_stream, write_stream, get_session_id)`.
- Nella stessa versione esiste anche `streamable_http_client(url, *, http_client: httpx.AsyncClient | None = None, terminate_on_close=True)` (stessa terna, il timeout si configura sul client `httpx`). Il nome `streamablehttp_client` funziona in 1.30.0 ma è **deprecato** (genera un `DeprecationWarning`): si usa `streamable_http_client`, con il timeout di apertura gestito dal codice (`asyncio.timeout`).
- `ClientSession(read_stream, write_stream, read_timeout_seconds=None, ...)`, usato con `async with`. Metodi: `await initialize() -> InitializeResult`; `await list_tools(cursor=None, *, params=None) -> ListToolsResult` (`.tools[i].name`, `.description`, `.inputSchema` = JSON Schema con `properties`, `required`, `title`, `type`); `await call_tool(name, arguments=None, read_timeout_seconds=None, progress_callback=None, *, meta=None) -> CallToolResult`.
- `CallToolResult` ha i campi `meta`, `content`, `structuredContent`, `isError`. Provato via HTTP:
  - strumento OK → `isError=False`, `content=[TextContent(text='{"esito": "ok", ...}')]`, `structuredContent=None`;
  - `CallToolResult(isError=True, ...)` esplicito → `isError=True` con il **testo JSON esatto** dello strumento;
  - eccezione nello strumento → `isError=True`, testo libero `Error executing tool boom: kaboom` (non JSON);
  - argomenti non validi → `isError=True`, testo libero `Error executing tool eco: 2 validation errors for ecoArguments ...`;
  - strumento inesistente → `isError=True`, testo `Unknown tool: nonesiste`. **Nessuna eccezione lato client in nessun caso**: coerente con la regola del § 10.1 («`isError: true` testo JSON o libero → `errore`»).
- Osservazione: alla chiusura della sessione il server di prova ha scritto nel log un traceback `anyio.ClosedResourceError` (rumore di chiusura, non ha influito sui risultati); da tenere presente se si legge il log del server in Docker.
- Fonte: `agente/.venv/Lib/site-packages/mcp/client/streamable_http.py`, `mcp/client/session.py`, `mcp/types.py`.

## 3. LangGraph

**Esito: verificato** (prova: grafo di due nodi con ciclo e arresto condizionato, eseguito con `ainvoke`).

- `from langgraph.graph import StateGraph, START, END`; `StateGraph(state_schema: type, context_schema=None, *, input_schema=None, output_schema=None)` con `TypedDict` come stato.
- `add_node(node: str, action=None, *, defer=False, metadata=None, input_schema=None, retry_policy=None, cache_policy=None, error_handler=None, destinations=None, timeout=None, trace_policy=None)`; i nodi possono essere funzioni normali **o `async def`** e restituiscono un dizionario con gli aggiornamenti dello stato.
- `add_edge(start_key: str | list[str], end_key: str)`.
- `add_conditional_edges(source: str, path: Callable[..., Hashable | Sequence[Hashable]], path_map: dict | list | None = None)`: la funzione di instradamento restituisce il nome del nodo successivo oppure `END`; con `path_map` il valore restituito è mappato al nodo.
- `compile(checkpointer=None, *, cache=None, store=None, interrupt_before=None, interrupt_after=None, debug=False, name=None, ...)`.
- `await grafo.ainvoke(input, config=None, *, context=None, stream_mode='values', ..., version='v1')` restituisce il dizionario dello stato finale (nella prova `{'n': 12}`).
- Il limite di ricorsione di LangGraph (`recursion_limit` in `config`) non è la condizione di arresto voluta dal design (COM-02): il massimo di iterazioni resta nel codice dell'instradamento.
- Fonte: `agente/.venv/Lib/site-packages/langgraph/graph/state.py`.

## 4. Client `openai` asincrono e delta non standard

**Esito: verificato.**

- `openai.AsyncOpenAI(...).chat.completions.create(...)` (classe `openai.resources.chat.completions.AsyncCompletions`, versione `3.60.0`) accetta tra i parametri: `stream`, `stream_options`, `tools`, `tool_choice` (tipo `ChatCompletionToolChoiceOptionParam | Omit`) e `reasoning_effort` (tipo `Optional[ReasoningEffort] | Omit`).
- `ReasoningEffort = Optional[Literal["none", "minimal", "low", "medium", "high", "xhigh", "max"]]` (`openai/types/shared/reasoning_effort.py`): i valori del design (`none`, `low`, `medium`, `high`) sono tutti accettati dal client. Che LM Studio li accetti tutti è un altro tema: vedi § 5.
- `ChoiceDelta` ha `model_config = {'extra': 'allow', ...}`: un campo non standard come `reasoning_content` finisce in `delta.model_extra` (provato: `ChoiceDelta.model_validate({"reasoning_content": "pensa", ...}).model_extra == {'reasoning_content': 'pensa'}`) ed è leggibile anche come attributo (`delta.reasoning_content`). Per portabilità nel codice: `getattr(delta, "reasoning_content", None) or getattr(delta, "reasoning", None)`, oppure `(delta.model_extra or {}).get(...)`.
- L'ultimo pezzo con `usage` e `choices=[]` si valida come `ChatCompletionChunk` (provato): `chunk.choices == []`, `chunk.usage.completion_tokens` leggibile; si controlla `choices` prima di leggere `choices[0]` (§ 9.4).
- Fonte: `agente/.venv/Lib/site-packages/openai/resources/chat/completions/completions.py`, `openai/types/chat/chat_completion_chunk.py`.

## 5. LM Studio

**Esito: parzialmente** (lettura e documentazione verificate; due punti da verificare nel Task 14 con un modello vero). In questo Task non si sono caricati né scaricati modelli e non si sono chiamati gli endpoint di chat.

- **Caricamento con contesto**: documentazione ufficiale `https://lmstudio.ai/docs/developer/rest/load`: `POST /api/v1/models/load` con corpo JSON `{"model": "<key>", "context_length": <int>, "echo_load_config": true}` (altri campi facoltativi: `eval_batch_size`, `flash_attention`, `num_experts`, `offload_kv_cache_to_gpu`). Risposta: `{"type": "llm", "instance_id": "...", "load_time_seconds": n, "status": "loaded", "load_config": {...}}` (`load_config` solo con `echo_load_config: true`). **Esito documentazione: verificato; chiamata reale non fatta** (caricherebbe un modello): da provare nel Task 14.
- **Elenco modelli**: `GET /api/v1/models` provato in lettura sull'LM Studio installato. Ogni modello ha `type` (`llm`/`embedding`), `key`, `display_name`, `loaded_instances` (lista; vuota se non caricato), `max_context_length`, `capabilities` (assente per gli embedding) con `vision`, `trained_for_tool_use`, e `reasoning` solo per alcuni modelli: `{"allowed_options": ["off", "on"], "default": "on"}` (osservato sul modello 27B e su Gemma 4 E2B; i modelli Qwen3 4B 2507, LFM2 non hanno la chiave `reasoning`). Un modello caricato (`liquid/lfm2-24b-a2b`) mostra `loaded_instances[0].config.context_length == 8192` (con `eval_batch_size`, `parallel`, `flash_attention`, ...). **Conferma del design § 8.2 e § 9.2**: `key`, `display_name`, `loaded_instances[].config.context_length`, `capabilities.trained_for_tool_use`, `capabilities.reasoning.{allowed_options,default}`. Nota: le opzioni osservate sono `off`/`on`; la documentazione elenca anche `low`, `medium`, `high`, quindi l'agente non deve assumere i quattro livelli per ogni modello (già coerente con il design: i livelli arrivano da `allowed_options`). Un modello di embedding caricato ha `loaded_instances[0].config.context_length` ma niente `capabilities`: `/models` filtra su `type == "llm"`.
- **Testo dell'errore a contesto superato**: **da verificare nel Task 14 con un modello vero**. La documentazione ufficiale (pagine chat-completions e tools) non lo riporta. Il riconoscimento di `contesto_superato` va quindi scritto in modo tollerante e confermato con una prova reale.
- **`tool_choice: "none"`**: **da verificare nel Task 14 con un modello vero**. La pagina «Chat Completions» della documentazione elenca tra i parametri supportati solo `model, top_p, top_k, messages, temperature, max_tokens, stream, stop, presence_penalty, frequency_penalty, logit_bias, repeat_penalty, seed` e non cita `tool_choice`, `reasoning_effort` né `stream_options`; la pagina sugli strumenti dice solo che «tutti i parametri riconosciuti da `/v1/chat/completions` sono rispettati». Quindi anche `reasoning_effort` e `stream_options` (usati nel design § 9.1) vanno confermati dal vivo nel Task 14. Se `tool_choice: "none"` non è rispettato, ripiego: togliere gli strumenti dalla richiesta di chiusura oppure istruirlo solo a parole.
- **Caricamento automatico (JIT) e scaricamento automatico**: documentazione `https://lmstudio.ai/docs/developer/core/ttl-and-auto-evict`: «JIT loading» (attivo di default) carica il modello alla prima richiesta; **«Auto-Evict»** (attivo di default; impostazione nella scheda Developer, Server Settings) scarica i modelli caricati in JIT prima di caricarne uno nuovo (al massimo un modello JIT in memoria; i modelli caricati a mano non sono toccati); TTL a riposo di 60 minuti per i modelli JIT (campo `ttl` per richiesta). Conferma la raccomandazione del README di caricare a mano chat e `text-embedding-bge-m3` (spec § 19.3). **Esito: verificato sulla documentazione.**
- Versione di LM Studio installata: non rilevata da un endpoint in lettura; il formato della risposta di `/api/v1/models` (campi `capabilities.reasoning`, `loaded_instances[].config`) è quello documentato per la serie 0.4.x.
- Fonti: `http://localhost:1234/api/v1/models` (GET); https://lmstudio.ai/docs/developer/rest/load ; https://lmstudio.ai/docs/developer/rest/list ; https://lmstudio.ai/docs/developer/core/ttl-and-auto-evict ; https://lmstudio.ai/docs/developer/openai-compat/chat-completions ; https://lmstudio.ai/docs/developer/openai-compat/tools .

## 6. FastAPI `StreamingResponse` e chiusura della connessione

**Esito: verificato** (prova reale con `uvicorn 0.55.0` e `fastapi 0.165.0`: endpoint `POST` che emette un evento ogni 0,5 s; un client `httpx` legge 4 righe e chiude).

- Alla chiusura da parte del client, il generatore passato a `StreamingResponse` riceve **`asyncio.CancelledError`** nel punto in cui sta aspettando (qui `await asyncio.sleep`), poi esegue i blocchi `finally`. Output del server: `GEN: CancelledError`, `GEN: finally`. (`GeneratorExit` **non** è stato osservato in questo caso.)
- Conseguenza per il design § 8.3: nel generatore della risposta il blocco `try/finally` (o `except asyncio.CancelledError: ...; raise`) è il punto giusto per cancellare il task del turno (che a sua volta chiude la richiesta a LM Studio). Il `CancelledError` va sempre rilanciato.
- La rilevazione avviene mentre il generatore è in attesa (nei turni reali: `coda.get()` con timeout, che copre anche i silenzi lunghi grazie al `ping`).
- Fonte: prova eseguita (script usa e getta); `starlette.responses.StreamingResponse` in `agente/.venv/Lib/site-packages/starlette/responses.py`.

## 7. API Open Food Facts v2

**Esito: parzialmente** (solo documentazione; nessuna richiesta all'API di OFF, per rispettare i limiti dell'aula).

Fonti: https://openfoodfacts.github.io/documentation/docs/Product-Opener/v2/search/get-search/ ; https://openfoodfacts.github.io/openfoodfacts-server/api/ ; https://openfoodfacts.github.io/openfoodfacts-server/api/tutorial-off-api/ ; https://openfoodfacts.github.io/openfoodfacts-server/api/ref-cheatsheet/ .

- `GET /api/v2/search`:
  - filtri a tag: `categories_tags`, `allergens_tags`, `traces_tags`, `brands_tags`, `nutrition_grades_tags`, `labels_tags`, ...; variante con lingua `<tag>_tags_<lingua>` (es. `categories_tags_en`). Più valori con virgola = AND, con `|` = OR, prefisso `-` per escludere; i tag con prefisso lingua (`en:biscuits`) sono consigliati;
  - **attenzione**: l'elenco della documentazione riporta `countries_tags_en` (non `countries_tags` nudo). Lo script della base (`catalogo-off`) usa `countries_tags=en:italy`: il filtro con il nome senza lingua potrebbe funzionare come sinonimo, ma **non è confermato dalla documentazione**. Da controllare con la prima (unica) esecuzione reale dello script di acquisizione (guardare se tutti i prodotti risultano venduti in Italia); in caso di dubbio usare `countries_tags_en=italy`;
  - `fields`: elenco di campi separati da virgola (solo lettere, cifre, `_`, `.`, `-`); la documentazione raccomanda di usarlo sempre;
  - `page_size` (intero) e `page` (intero, numero di pagina);
  - `sort_by` ammessi: `product_name`, `last_modified_t`, `scans_n`, **`unique_scans_n`**, `created_t`, `completeness`, `popularity_key`, `nutriscore_score`, `nova_score`, `nothing`, `ecoscore_score` (senza `sort_by` il default è la popolarità);
  - la ricerca a testo libero non esiste in v2 (solo per tag e valori nutrizionali).
- `GET /api/v2/product/{codice}?fields=campo1,campo2` (es. `?fields=product_name,nutriscore_data`): `fields` limita i campi restituiti. Letto sulla pagina tutorial; la lettura prodotto per codice è anche in v3 (`/api/v3.6/product/{codice}.json`).
- Verifica del 2026-12-01 (ricerche mirate, spec § 6.1): `states_tags` è **documentato** come filtro della ricerca (più valori con virgola = AND, `-` davanti al valore per escludere). In `https://static.openfoodfacts.org/data/taxonomies/states.json` esistono `en:ingredients-to-be-completed`, `en:ingredients-completed`, `en:nutrition-facts-completed`, `en:nutrition-facts-to-be-completed`. `ingredients_tags` **non** è nell'elenco esplicito dei filtri (solo campo del prodotto; forse accettato dalla regola generica sui `_tags`) e la pagina `world.openfoodfacts.org/ingredient/almond` ha risposto 503: `en:almond` **non confermato**, per questo lo script controlla il testo degli ingredienti. `countries_tags` senza suffisso di lingua **non** è documentato (lo è `countries_tags_en`), ma il catalogo scaricato contiene prodotti tipicamente italiani (Baiocchi, Gocciole, Kinder), segno che il filtro è stato applicato.
- **Tag degli allergeni sui dati reali** (Task 2, passo 4; catalogo del 2026-12-01, 101 prodotti): i 14 tag della tabella di `allergeni.py` sono i tag standard usati da OFF; compaiono `en:nuts` (22 allergeni / 32 tracce), `en:milk` (52/21), `en:gluten` (53/10), `en:soybeans` (22/23), `en:eggs` (10/5), `en:peanuts` (2/9), `en:sesame-seeds` (1/19), `en:mustard` (2/15), `en:lupin` (1/4), `en:sulphur-dioxide-and-sulphites` (1/0); `en:fish`, `en:crustaceans`, `en:molluscs`, `en:celery` non compaiono (normale per biscotti, cereali, yogurt e bevande). Tag non standard in 28 prodotti (es. `fr:avoine`, `en:Fruits à coque`, `en:Lait`, `de:MILCHEIWEISS`): con la tassonomia di OFF (spec § 6.3) cambiano 2 risposte su 1414, entrambe corrette (Cruesli: frutta a guscio `assente` → `tracce`; Fiocchi d'avena integrale: senape `non verificabile` → `tracce`). La tassonomia `allergens.json` scaricata il 2026-12-01 ha 27 voci (14 UE + altre come `en:orange`, `en:none`), un nome per lingua (30–35 lingue per allergene), nessun nome condiviso tra due allergeni UE.
- Limiti documentati: **10 richieste/minuto per IP per le ricerche**, 15/minuto per IP per le letture di prodotto; superarli può portare al blocco dell'IP; esistono limiti globali con risposta HTTP 503. User-Agent personalizzato obbligatorio nella forma `NomeApp/Versione (Contatto)`. La pausa di 8 s del design (§ 6.1) dà circa 7,5 richieste al minuto: sotto il limite di 10, ma con poco margine se l'IP dell'aula è condiviso; meglio non lanciare lo script in parallelo tra membri.
