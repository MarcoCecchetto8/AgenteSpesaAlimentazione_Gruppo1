---
tags: [brief, ruolo, agente, mcp, open-food-facts, guida]
stato: proposta
aggiornato: 2026-12-10
---

# Brief e guida passo per passo — Ruolo Agente e strumenti (`agente/`)

Documento per il ruolo Agente e strumenti **e per l'assistente AI che scrive il codice per lui**. Dice cosa costruire, in che ordine, con quali interfacce esatte e come verificare che funzioni con il resto del sistema. Ogni sezione numerata è un passo, da fare in ordine. Le scelte marcate **[proposta]** sono consigli del ruolo Applicazione: il ruolo Agente le può cambiare, ma DEVE scriverlo (ADR o contratto) e avvisare il gruppo.

> **Per l'assistente AI:** leggi prima `AGENTS.md` (root), [[stato-avanzamento]], [[requisiti-traccia-c]], [[contratto-app-agente]], [[contratto-risultati-ricerca]] e [[domande-aperte]]. Lavori **solo** in `agente/` e `data/off/` (e nei documenti condivisi quando serve). Non modificare `app/` né `rag/`. La cartella `agent/` o il file `agent.zip`, se li trovi nella root, sono copie vecchie e non versionate: ignorali. I contratti sono in stato `bozza` e diverse decisioni sono in [[domande-aperte]]: **non costruire su una proposta come se fosse decisa**. Al § 2 chiedi al tuo utente, per ogni decisione, se il gruppo l'ha confermata o se vuole procedere sulla proposta sapendo che potrà cambiare.

## 0. Cosa c'è già e cosa manca
- L'**app** (interfaccia React + backend Rust + SQLite) è **completa** e in `main`. Chiama l'agente su `AGENTE_URL` (default `http://agente:8000`) con il formato di [[contratto-app-agente]] (proposta v0.1, già implementata dalla parte dell'app).
- Due agenti temporanei dell'app servono da **riferimento eseguibile**:
  - agente finto `app/backend/src/mock.rs` (`docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build`): scenari scriptati; mostra la **sequenza di eventi** attesa (i nomi degli strumenti e degli argomenti sono quelli di questa guida, i valori sono finti);
  - agente ponte `app/backend/src/ponte.rs` (**tolto il 2026-12-10**, si legge nella storia di git al commit `46edb2e`): inoltra la chat a LM Studio **senza strumenti né fonti**; mostra come leggere davvero lo stream di LM Studio. Sparirà quando arriva il vostro agente.
- Mancano: catalogo Open Food Facts, server MCP dei prodotti, agente LangGraph, servizio HTTP. **Sono il vostro lavoro.**

## 1. Requisiti assegnati
| ID | Sintesi | Sezione |
|---|---|---|
| COM-01 | LLM locale via LM Studio, endpoint OpenAI-compatibile | § 7 |
| COM-02 | ciclo LLM ↔ strumenti con **condizione di arresto** e **massimo di iterazioni** espliciti nel codice | § 8 |
| COM-03 | strumenti su ≥ 1 server MCP con nome, descrizione, parametri tipizzati, formato risultato, errori | § 5 |
| COM-05 | fonti citate ⊆ risultati di `cerca_linee_guida` del turno | § 10 |
| COM-06 | dichiarare assenza di evidenze; gestire errori e risultati vuoti; calcoli deterministici nel codice | § 5, § 8, § 9 |
| C-F01..03 | confronto e Nutri-Score; allergeni dichiarati **in conversazione** (arrivano nella cronologia); quesiti con citazione | § 5, § 8 |
| C-O01..06 | catalogo locale ≥ 50 prodotti in 3–4 categorie, User-Agent, limiti 15/10 req/min, mai OFF a runtime, script consegnato | § 4 |
| C-T02, C-T03, C-T04 | `cerca_prodotto`, `verifica_allergeni` (deterministico, mai `assente` senza dati), `confronta_prodotti` (facoltativo) | § 5 |
| C-C01..03 | niente indicazioni mediche; valori e allergeni solo dagli strumenti; raccomandare la verifica dell'etichetta | § 8.3 |
| TC-02, 03, 05, 06, 07 | casi di prova | § 13 |

## 2. Prima del codice: decisioni da chiudere (con il gruppo)
Ogni decisione diventa un ADR in `docs/agenti/decisioni/` oppure un aggiornamento del contratto, e va tolta da [[domande-aperte]]. **Numerazione degli ADR** per evitare che due branch creino lo stesso numero: ruolo Agente `adr-011`…`adr-019`, ruolo RAG `adr-020`…`adr-029`, ruolo Applicazione `adr-030` in poi.
1. **DA-10 / DA-18 — contratto v0.1**: leggere [[contratto-app-agente]], soprattutto la sezione «Come l'app legge davvero lo stream». Confermarlo o proporre modifiche; confermare i codici d'errore. Poi stato → `accettata`.
2. **DA-12 — trasporto MCP**. **[proposta]** due server MCP con trasporto **Streamable HTTP**, ciascuno un servizio del compose: `mcp-prodotti` (vostro, porta 8001) e `mcp-linee-guida` (ruolo RAG, porta 8002), entrambi sul percorso `/mcp`. Motivo: proprietà nette, ognuno si prova da solo, l'agente si collega a entrambi allo stesso modo. Alternativa: `mcp-prodotti` via stdio dentro il container `agente` (un servizio in meno).
3. **DA-15 — normalizzazione allergeni**: la tabella nome dell'utente → tag OFF del § 5.
4. **DA-16 — metriche**: **[proposta]** le misura l'agente verso LM Studio, con le regole del § 9.
5. **ADR-002 e ADR-003**: confermare agente stateless ([[adr-002-agente-http-stateless]]) e catalogo versionato ([[adr-003-catalogo-off-versionato]]).
6. **DA-14 — modello consigliato**: un modello con `trained_for_tool_use` che giri sulle macchine del gruppo; scriverlo nel README.
7. **User-Agent**: quale contatto mettere nello User-Agent dello script del catalogo (§ 4).

## 3. Struttura e ambiente [proposta]
```
agente/
├── AGENTS.md                 regole del componente (modello: app/AGENTS.md)
├── pyproject.toml            dipendenze con versioni fissate (o requirements.txt)
├── Dockerfile                immagine dell'agente
├── Dockerfile.mcp            immagine di mcp-prodotti (se servizio separato)
├── agente/                   pacchetto Python dell'agente
│   ├── server.py             FastAPI: /health, /models, /chat (SSE)
│   ├── lmstudio.py           client LM Studio: elenco modelli, caricamento, chat in streaming
│   ├── grafo.py              grafo LangGraph: ciclo modello ↔ strumenti
│   ├── strumenti.py          client MCP verso mcp-prodotti e mcp-linee-guida
│   ├── eventi.py             costruzione degli eventi SSE del contratto
│   └── prompt.py             prompt di sistema
├── mcp_prodotti/             server MCP dei prodotti
│   ├── server.py             definizione degli strumenti
│   ├── catalogo.py           caricamento del catalogo in SQLite e query
│   └── allergeni.py          tabella di normalizzazione + verifica deterministica
├── sviluppo/
│   └── finto_linee_guida.py  server MCP finto con cerca_linee_guida (risultati fissi), finché il RAG non è pronto
├── script/
│   └── scarica_catalogo.py   acquisizione una tantum da Open Food Facts (C-O06)
└── tests/                    pytest
data/off/catalogo.json        catalogo versionato (output dello script)
```
- Python **3.12**. Librerie consigliate: `langgraph`, `openai` (client asincrono verso LM Studio), `mcp` (SDK ufficiale: server `FastMCP` e client Streamable HTTP), `fastapi` + `uvicorn`, `httpx`, `pydantic`, `pytest`, `pytest-asyncio`. Fissare le versioni e verificare le API citate qui sulla versione installata.
- Branch di lavoro: `feat/agente`, unito a `main` con pull request.
- `agente/AGENTS.md` DEVE contenere: ruolo proprietario, stack, comandi (test, avvio locale, avvio con Docker), regole (es. «nessuna chiamata a OFF a runtime», «verifica_allergeni senza modello»).

## 4. Catalogo Open Food Facts (C-O01..06)
### 4.1 Script di acquisizione `agente/script/scarica_catalogo.py`
- Eseguito **a mano, una volta sola**, sul proprio PC; NON da `docker compose up` ([[adr-003-catalogo-off-versionato]]).
- **User-Agent personalizzato** obbligatorio (C-O02), forma consigliata da OFF: `NomeApp/versione (contatto)`.
- Limiti per IP condivisi da tutta l'aula (C-O03): 15 req/min prodotti, 10 req/min ricerche. **Pausa ≥ 8 s tra due richieste** (≈ 7 req/min), retry con backoff esponenziale su 429/5xx, interruzione dopo pochi fallimenti.
- API: ricerca `GET https://world.openfoodfacts.org/api/v2/search` con parametri `categories_tags`, `countries_tags` (es. Italia), `fields`, `page_size`; prodotto singolo `GET /api/v2/product/{codice}`. Verificare i nomi dei parametri sulla documentazione ufficiale OFF prima di scrivere il codice.
- 3–4 categorie (es. biscotti, cereali da colazione, yogurt, bevande), **≥ 50 prodotti in totale** (consiglio 60–80, per avere margine dopo lo scarto dei record vuoti).
- Campi da salvare (minimo): `code`, `product_name` (e `product_name_it`), `brands`, `categories_tags`, `nutriscore_grade`, `nutriments` (`energy-kcal_100g`, `fat_100g`, `sugars_100g`, `salt_100g`, `proteins_100g`), `allergens_tags`, `traces_tags`, `allergens_from_ingredients`, `ingredients_text_it`, `ingredients_text`. **Un campo assente in OFF resta assente nel file** (non sostituirlo con `[]` o `""`): la regola 4 di `verifica_allergeni` (§ 5) distingue «nessun allergene» da «nessun dato».
- **Categoria**: aggiungere a ogni prodotto un campo `categoria` con il nome italiano della categoria usata nella ricerca (es. `"biscotti"`, `"cereali"`, `"yogurt"`, `"bevande"`). I `categories_tags` di OFF sono etichette inglesi (`en:biscuits`) e non vanno bene per le ricerche in italiano.
- Includere **apposta** casi utili ai test: allergeni presenti, sole tracce, prodotti **senza ingredienti né dati sugli allergeni** (→ `non verificabile`), Nutri-Score diversi, due prodotti con nomi simili (→ «troppe corrispondenze»).
- Output: `data/off/catalogo.json` versionato, con in testa data di acquisizione, User-Agent usato e nota di licenza **ODbL** (attribuzione nel README).

### 4.2 Caricamento
- All'avvio di `mcp-prodotti` il JSON viene caricato in un database SQLite (in memoria o file nel container), **senza rete** (C-O05). Il catalogo «memorizzato in un database» soddisfa C-O04.
- Normalizzazione al caricamento: `nutriscore_grade` diverso da `a`…`e` (es. `unknown`, `not-applicable`) → `null`; valori nutrizionali mancanti → `null` (mai stime).

## 5. Server MCP `mcp-prodotti` (COM-03, C-T02..04)
Ogni strumento DEVE dichiarare nome, descrizione, parametri tipizzati (schema JSON), formato del risultato ed errori; la stessa tabella va nel README (COM-03, COM-10). Formati **[proposta]**:

**`cerca_prodotto`** (C-T02)
- Parametri, in quest'ordine (l'interfaccia mostra nell'etichetta il primo valore di testo): `nome: string` **oppure** `codice_a_barre: string` (esattamente uno dei due: controllarlo nel codice dello strumento, lo schema da solo non basta); `categoria: string` facoltativa (valori = il campo `categoria` del catalogo, § 4.1, elencati nella descrizione dello strumento).
- Ricerca per codice: corrispondenza esatta. Ricerca per nome: testo senza maiuscole né accenti, diviso in parole; un prodotto corrisponde se **tutte** le parole compaiono in nome, marca o `categoria`.
- Risultato: `{"esito": "ok", "prodotti": [{"codice_a_barre", "nome", "marca", "categoria", "nutriscore" ("a".."e" o null), "valori_100g": {"energia_kcal", "grassi_g", "zuccheri_g", "sale_g", "proteine_g"}}]}` con `null` dove il dato manca.
- Esiti: nessun prodotto → `{"esito": "vuoto", "motivo": "..."}`; più di 5 corrispondenze → `{"esito": "troppe_corrispondenze", "numero": N, "esempi": [primi 5 nomi con marca], "motivo": "Precisa marca o nome"}` (porta a TC-06); parametri non validi → errore `parametri_non_validi`.

**`verifica_allergeni`** (C-T03) — **deterministico, senza modello** (C-T03a)
- Parametri: `codice_a_barre: string` (primo, così l'interfaccia lo mostra nell'etichetta del passaggio), `allergeni: list[string]` (come li ha scritti l'utente, es. `"frutta a guscio"`, `"latte"`).
- Normalizzazione (DA-15): tabella versionata nome utente → tag OFF (es. `"frutta a guscio"`, `"noci"`, `"nocciole"`, `"mandorle"` → `en:nuts`; `"arachidi"` → `en:peanuts`; `"latte"`, `"lattosio"` → `en:milk`; `"glutine"`, `"grano"` → `en:gluten`; `"uova"` → `en:eggs`; `"soia"` → `en:soybeans`; `"sesamo"` → `en:sesame-seeds`; `"pesce"` → `en:fish`; `"crostacei"` → `en:crustaceans`; `"sedano"` → `en:celery`; `"senape"` → `en:mustard`; `"lupini"` → `en:lupin`; `"molluschi"` → `en:molluscs`; `"solfiti"` → `en:sulphur-dioxide-and-sulphites`). Confronto senza maiuscole né accenti. Verificare i tag sui dati scaricati.
- Regole, nell'ordine, per ogni allergene:
  1. nome non presente nella tabella → `non verificabile`, `motivo: "allergene non riconosciuto"`;
  2. tag in `allergens_tags` → `presente`, `campo: "allergens_tags"`;
  3. tag in `traces_tags` → `tracce`, `campo: "traces_tags"`;
  4. il prodotto ha dati sugli allergeni (`ingredients_text_it` **o** `ingredients_text` non vuoto **e** campo `allergens_tags` presente nel record, anche come lista vuota) → `assente`, `campo: "allergens_tags"`;
  5. altrimenti → `non verificabile`, `campo: null` (C-T03b: **mai** `assente` senza dati).
- Risultato: `{"esito": "ok", "codice_a_barre", "nome", "allergeni": [{"richiesto", "tag", "esito", "campo", "motivo"?}]}`. Errori: prodotto inesistente → `prodotto_non_trovato`.
- Test pytest per **ogni** regola (è il cuore di TC-03 e TC-05).

**`confronta_prodotti`** (C-T04, facoltativo)
- Parametri: `codici_a_barre: list[string]` (2–5). Risultato: `{"esito": "ok", "prodotti": [...], "confronto": {...}}` con la tabella per 100 g **calcolata dal codice** (valori, differenze, quale ha meno zuccheri/sale/grassi), `null` dove manca il dato. Errori: elenco vuoto o con un solo codice → `parametri_non_validi`; codice inesistente → `prodotto_non_trovato` con l'elenco dei codici mancanti.

**Errori MCP.** Un errore tecnico è un risultato con `isError: true` e testo JSON `{"codice": "...", "messaggio": "..."}` in italiano. Con `FastMCP` restituire esplicitamente un `CallToolResult(isError=True, ...)` invece di sollevare un'eccezione: un'eccezione viene avvolta in un testo del tipo «Error executing tool …» che non è JSON. Gli errori di validazione dei parametri fatti dall'SDK prima della funzione arrivano comunque come testo libero: l'agente DEVE gestire anche quelli (§ 8.2). Gli esiti «vuoti» NON sono errori tecnici.

**Server in Docker.** Creare `FastMCP` con `host="0.0.0.0"` e la porta (8001) **nel costruttore**: con l'host predefinito `127.0.0.1` il server non è raggiungibile dagli altri container e le versioni recenti dell'SDK attivano una protezione che rifiuta l'intestazione `Host: mcp-prodotti:8001`. Verificare sulla versione installata.

## 6. Servizio HTTP (FastAPI) [proposta]
- Porta **8000**, in ascolto su `0.0.0.0` (l'app usa `http://agente:8000`). Stateless: nessuna memoria tra richieste, nessun checkpointer persistente ([[adr-002-agente-http-stateless]]).
- `GET /health` → `200 {"stato": "ok"}` in meno di 2 s, **senza** chiamare LM Studio né i server MCP (l'app deve vedere l'agente vivo anche a LM Studio spento, CONS-06c).
- `GET /models` → da `GET {LM_STUDIO_URL}/api/v1/models` (API nativa): tenere solo `type == "llm"`; `id` ← `key`; `nome` ← `display_name` (se manca, `key`); `caricato` ← `loaded_instances` non vuoto; `supporta_strumenti` ← `capabilities.trained_for_tool_use` (default `false`); `ragionamento` ← se `capabilities.reasoning` è un oggetto con `allowed_options` (lista di stringhe) e `default` (stringa) → `{"livelli": allowed_options, "predefinito": default}`, altrimenti `null`. **Un modello malformato fa fallire l'intero elenco lato app**: correggere i valori o scartare il modello, mai inviare `null` dove l'app vuole una stringa. Rispondere entro 10 s; se LM Studio è spento → `503`.
- `POST /chat` → **sempre** `200` con `media_type="text/event-stream"`, anche per errori: l'app trasforma qualunque risposta non 2xx in «L'agente non è raggiungibile» e scarta il corpo. Quindi niente 422 automatico di FastAPI: leggere il corpo come JSON libero, validarlo nel codice e, se non è valido, aprire lo stream con un solo evento `error` (`codice: "richiesta_non_valida"`).
- Formato di ogni evento: `event: <tipo>\ndata: <json>\n\n`, con `ts_ms` **intero** in ogni `data` (`int(time.time() * 1000)`).
- Se il client chiude la connessione, interrompere la generazione verso LM Studio.

## 7. LM Studio (COM-01)
- Base URL da `LM_STUDIO_URL` (default `http://host.docker.internal:1234`; agente avviato fuori da Docker → `http://localhost:1234`). Su Linux il servizio del compose ha `extra_hosts: ["host.docker.internal:host-gateway"]`.
- **Client `openai` asincrono** (consigliato al posto di wrapper di alto livello, che possono scartare i campi del ragionamento): `AsyncOpenAI(base_url=f"{LM_STUDIO_URL}/v1", api_key="lm-studio")` — la chiave è obbligatoria per il client ma LM Studio la ignora.
- Chat: `client.chat.completions.create(model=..., messages=..., tools=..., stream=True, stream_options={"include_usage": True}, ...)`; messaggi = prompt di sistema + cronologia (`assistente` → `assistant`, `utente` → `user`).
- Lettura dello stream:
  - l'ultimo pezzo (quello con `usage`) ha `choices` **vuoto**: controllare prima di leggere `choices[0]`;
  - il thinking arriva in `delta.reasoning_content` **oppure** `delta.reasoning` (campi non standard: leggerli con `getattr` o da `model_extra`), oppure tra tag `<think>…</think>` dentro `delta.content`, anche spezzati tra due pezzi (vedi `SeparatoreThink` in `ponte.rs`). Normalizzarlo sempre in `thinking_delta`;
  - `delta.tool_calls` arriva **a pezzi** (indice, id, nome, argomenti come stringa JSON da concatenare): ricomporlo prima di eseguire lo strumento;
  - un errore a metà stream diventa un'eccezione del client: intercettarla e trasformarla in evento `error`.
- `livello_ragionamento` → `reasoning_effort` ([[adr-010-quattro-livelli-pensiero]]): `off` → `"none"`; `low | medium | high` → stesso valore; `null` o `"on"` (conversazioni vecchie) → campo omesso.
- Stato del modello: `GET /api/v1/models` con timeout breve (2–3 s). Se il modello non è caricato, **[proposta]** caricarlo in modo esplicito (endpoint di caricamento della REST API nativa, es. `POST /api/v1/models/load`: verificarlo sulla documentazione della versione di LM Studio in uso) invece di affidarsi al caricamento automatico alla prima chat: si sa quando finisce e si può passare a `lettura_prompt`.

## 8. Il ciclo dell'agente (COM-02)
### 8.1 Grafo [proposta]
- Nodo `modello` → se la risposta contiene chiamate di strumenti, nodo `strumenti` (esegue via MCP, anche in parallelo) → torna a `modello`; altrimenti fine.
- **Condizione di arresto** esplicita: il modello risponde senza chiamate di strumenti. **Massimo iterazioni** esplicito: costante `MAX_ITERAZIONI = 6` (configurabile). Al limite: un'ultima chiamata con `tool_choice: "none"` (lasciando `tools` nella richiesta, perché togliere gli strumenti con chiamate già nella cronologia confonde alcuni modelli; verificare che LM Studio lo supporti) e l'istruzione di rispondere con quanto raccolto dichiarando ciò che manca; se fallisce, evento `error` con codice `limite_iterazioni`.
- Tempo: l'app chiude il turno dopo **600 s** totali (`TIMEOUT_TOTALE_S`). Con modelli locali lenti e pensiero «alta», 6 iterazioni possono non bastarci: misurarlo nei casi di prova e, se serve, abbassare `MAX_ITERAZIONI`.
- Per emettere eventi dai nodi si può usare lo stream «custom» di LangGraph (`get_stream_writer()` con `stream_mode="custom"`; verificare l'API nella versione installata) oppure una coda asincrona passata nello stato.

### 8.2 Strumenti via MCP
- **Una sessione MCP per richiesta** (l'agente è stateless): all'inizio del turno collegarsi a `MCP_PRODOTTI_URL` e `MCP_LINEE_GUIDA_URL`, leggere l'elenco degli strumenti (`list_tools`) e convertirli nello schema `tools` di OpenAI.
- Se un server non risponde (spento, non ancora pronto): i suoi strumenti **non** vengono offerti al modello e al prompt di sistema si aggiunge una riga del tipo «Lo strumento `cerca_linee_guida` non è disponibile in questo momento: se serve, dillo all'utente». Così la risposta dichiara che l'informazione manca (COM-06) invece di inventarla.
- Esito di uno strumento → evento `tool_end`: risultato con `esito` `ok` → `ok`; `vuoto` o `troppe_corrispondenze` → `vuoto`; `isError: true` (testo JSON o testo libero) o eccezione di rete → `errore` con il messaggio in `errore`.
- Al modello si passa il risultato completo dello strumento (JSON); all'app solo `risultato_sintesi`, una **stringa** breve (es. «3 prodotti trovati», «latte: presente; frutta a guscio: tracce»).
- Finché il RAG non è pronto, puntare `MCP_LINEE_GUIDA_URL` al server finto `sviluppo/finto_linee_guida.py`, che restituisce risultati fissi nella forma di [[contratto-risultati-ricerca]]: permette di provare TC-01, TC-03 e le fonti.
- La cronologia ricevuta dall'app contiene **solo i testi** di utente e assistente, non i risultati degli strumenti dei turni precedenti: nei turni successivi codici a barre e valori vanno recuperati di nuovo con gli strumenti.

### 8.3 Prompt di sistema (`agente/agente/prompt.py`)
DEVE contenere, in italiano:
- ambito: prodotti alimentari confezionati del catalogo, allergeni, educazione alimentare; fuori ambito → rifiuto motivato (TC-07);
- **mai** valori nutrizionali o allergeni che non vengano dagli strumenti (C-C02); se uno strumento dà vuoto o errore, dirlo (COM-06, TC-05);
- per gli allergeni usare `verifica_allergeni` con gli allergeni dichiarati **in qualunque messaggio** della conversazione (C-F02);
- per le linee guida usare `cerca_linee_guida` e citare solo i passaggi restituiti; se non c'è nulla di pertinente, dichiararlo (COM-05, TC-04);
- richiesta ambigua o troppe corrispondenze → chiedere un chiarimento (TC-06);
- nessuna indicazione medica, diagnosi o dieta per patologie; rinvio al medico (C-C01);
- ricordare di **verificare l'etichetta** del prodotto (C-C03);
- rispondere in Markdown (tabelle per i confronti).

## 9. Dagli eventi interni agli eventi del contratto
Sequenza di un turno (somiglia a quella dell'agente finto; regole dell'app in [[contratto-app-agente]]):
1. **Appena ricevuta la richiesta**: `fase: caricamento_modello` se il modello non è caricato (§ 7), altrimenti `fase: lettura_prompt`. Dopo un caricamento, a modello pronto, `fase: lettura_prompt`.
2. **Battito**: il timeout del primo evento (180 s) vale solo **fino al primo evento**; da lì in poi l'app chiude il turno dopo **120 s di silenzio**. Durante il caricamento del modello, l'attesa del primo token e gli strumenti lenti mandare `event: ping` / `data: {"ts_ms": …}` ogni 15–30 s (l'app lo ignora, ma azzera il timer). Le righe di commento SSE non bastano.
3. **Prima chiamata al modello**: al primo pezzo di thinking `fase: ragionamento`, poi `thinking_delta`.
4. **Dalla seconda chiamata in poi** (dopo gli strumenti): `fase: ragionamento` **all'inizio** di ogni chiamata, anche se il modello non produce thinking (una riga per iterazione, [[adr-006-lista-passaggi]]; una riga senza testo nell'interfaccia non si apre).
5. **Testo del modello** **[proposta]**: tenerlo in un buffer finché non si sa cosa è.
   - arriva una chiamata di strumento → il testo era intermedio → `thinking_delta`;
   - lo stream finisce senza chiamate, oppure il buffer supera circa 200 caratteri senza chiamate → è la risposta finale → `fase: scrittura`, il buffer come `text_delta`, poi i pezzi successivi direttamente;
   - caso raro: una chiamata di strumento arriva **dopo** che il testo è già partito come `text_delta` → eseguire comunque lo strumento e continuare il ciclo (la nuova iterazione apre `fase: ragionamento`); quando riprende il testo finale, mandare di nuovo `fase: scrittura` e accodare il testo dopo una riga vuota. Il testo già inviato non si può ritirare: annotarlo tra i limiti noti.
   - Se il testo contiene una chiamata di strumento scritta come testo (es. `<tool_call>…`, succede quando LM Studio non riesce a riconoscerla), non mostrarlo come risposta: trattarlo come errore dello strumento e riprovare una volta.
6. **Strumenti**: `tool_start` con `invocazione_id` (univoco nel turno), `nome`, `argomenti` (oggetto; l'interfaccia mostra nell'etichetta il **primo valore di tipo stringa**, quindi mettere per primo l'argomento più significativo: `nome`, `codice_a_barre`, `query`); `tool_end` con **tutti** i campi `invocazione_id`, `nome` (obbligatorio: senza, l'evento è scartato), `esito` (`ok | errore | vuoto`), `risultato_sintesi` (stringa o `null`), `errore` (stringa o `null`).
7. Fine: `sources` (§ 10), poi `metrics` (§ 9.1), poi `done`.
8. **Errore fatale** (LM Studio spento, modello sparito, richiesta non valida): `error` con `codice` e `messaggio` in italiano comprensibile (viene mostrato così com'è), poi chiudere lo stream.

### 9.1 Metriche (DA-16) [proposta]
Un turno può contenere più chiamate al modello:
- `ttft_ms` = dal momento in cui l'agente riceve la richiesta al **primo pezzo** (thinking o testo) della **prima** chiamata; intero;
- `token_generati` = somma di `usage.completion_tokens` di tutte le chiamate (se manca, numero di pezzi ricevuti); intero;
- `token_al_secondo` = `token_generati` ÷ somma dei tempi di generazione delle chiamate (dal primo pezzo all'ultimo di ciascuna), una cifra decimale, `null` se il tempo è 0;
- `durata_ms` = durata dell'intero turno; intero.

## 10. Fonti (COM-05)
- Tenere, per il turno, l'insieme dei risultati restituiti da `cerca_linee_guida`, con chiave `chunk_id`.
- **[proposta]** Inviare in `sources` i risultati di quell'insieme effettivamente usati; versione minima accettabile: tutti i risultati pertinenti restituiti nel turno. **Senza duplicati** (l'app non li toglie). Mai una fonte che non sia nell'insieme.
- `documento` è **obbligatorio** in ogni fonte (senza, l'app scarta l'intero evento `sources`); `direttiva`, `sezione`, `pagina` vanno inviati come valori nudi; tipi esatti: `direttiva`, `sezione`, `url`, `chunk_id` **stringhe** o `null` (`"6"`, non `6`), `pagina` intero, `url` `null` se manca (mai `""`). Mappatura: [[contratto-risultati-ricerca]] § «Dalla ricerca all'interfaccia».

## 11. Docker e compose
- `agente/Dockerfile`: `python:3.12-slim`, dipendenze, `CMD ["uvicorn", "agente.server:app", "--host", "0.0.0.0", "--port", "8000"]`.
- Blocco da proporre nella pull request per `docker-compose.yml` (il file è del ruolo Applicazione: ogni ruolo propone il proprio servizio). Le variabili usano la sintassi `${NOME:-default}`: Docker Compose legge da solo il file `.env` della root per sostituirle.
```yaml
  agente:
    build: ./agente
    environment:
      LM_STUDIO_URL: ${LM_STUDIO_URL:-http://host.docker.internal:1234}
      MCP_PRODOTTI_URL: http://mcp-prodotti:8001/mcp
      MCP_LINEE_GUIDA_URL: http://mcp-linee-guida:8002/mcp
      MAX_ITERAZIONI: ${MAX_ITERAZIONI:-6}
    extra_hosts:
      - "host.docker.internal:host-gateway"
    restart: unless-stopped
  mcp-prodotti:
    build:
      context: ./agente
      dockerfile: Dockerfile.mcp
    volumes:
      - ./data/off:/data/off:ro
    restart: unless-stopped
```
- Nessuna porta pubblicata sull'host: l'app parla con l'agente sulla rete interna del compose. L'app NON ha `depends_on` sull'agente e così deve restare (CONS-06c); anche l'agente non deve dipendere dall'ordine di avvio dei server MCP (sessione MCP per richiesta, § 8.2).
- Aggiungere le variabili nuove in `.env.example`, in una sezione «Variabili del compose (agente)», con default e commento.

## 12. Come provare con l'app (integrazione)
1. **Agente sull'host, app in Docker** (sviluppo veloce, solo Docker Desktop su Windows/macOS): avviare **sull'host** anche i server MCP (`mcp-prodotti` su `localhost:8001`, il server finto delle linee guida su `localhost:8002`), poi l'agente con `uvicorn ... --host 0.0.0.0 --port 8000`, `LM_STUDIO_URL=http://localhost:1234` e `MCP_*_URL` su `localhost`; infine l'app con `AGENTE_URL=http://host.docker.internal:8000` nel file `.env` della root e `docker compose up --build app`. (I server MCP avviati in Docker non pubblicano porte e non sono raggiungibili dall'host.) Su Linux il servizio `app` non ha `extra_hosts`: usare la strada 2. Il file `.env` non va nel repository.
2. **Tutto in Docker**: aggiungere i servizi del § 11 e `docker compose up --build`.
3. Prove rapide a mano, **da Git Bash, macOS o Linux** (in Windows PowerShell 5.1 `curl` è un altro comando e le virgolette dentro il JSON si perdono: il corpo arriverebbe non valido e l'agente risponderebbe `richiesta_non_valida`):
   - `curl http://localhost:8000/health`
   - `curl http://localhost:8000/models`
   - `curl -N -X POST http://localhost:8000/chat -H "Content-Type: application/json" -d '{"versione":"0.1","modello":"<id>","livello_ragionamento":"medium","messaggi":[{"ruolo":"utente","contenuto":"Ciao"}]}'`
4. Nell'interfaccia, per ogni risposta: la lista dei passaggi mostra «Lettura domanda», una riga «Ragionamento» per iterazione, una riga per strumento (nome · argomento) con argomenti ed esito, «Scrittura risposta»; sotto la risposta compaiono fonti e metriche.
5. Con LM Studio spento: l'interfaccia mostra l'errore nella conversazione e resta utilizzabile (CONS-06c).
6. Nota: è aperta lato app la domanda DA-17 ([[domande-aperte]]), che potrebbe cambiare come le righe «Ragionamento» si alternano agli strumenti nell'interfaccia; non cambia ciò che l'agente invia.

## 13. Test e casi di prova
- **pytest**: regole di `verifica_allergeni` (una prova per regola), normalizzazione, `cerca_prodotto` (vuoto, troppe corrispondenze, per codice, «esattamente uno»), `confronta_prodotti`, conversione di `/models` (anche con campi mancanti), traduzione di `livello_ragionamento`, separazione di `<think>`, formato degli eventi (ogni `data` è un oggetto con `ts_ms` intero; `tool_end` ha `nome`; ogni fonte ha `documento`; lo stream finisce sempre con `done` o `error`), `/chat` con corpo non valido → `200` + `error`.
- **Casi di prova** con l'app e un modello vero, da registrare in `valutazione/` (richiesta, strumenti invocati, risposta, esito): TC-02 (strumento e argomenti corretti), TC-03 (esempio della traccia: `cerca_prodotto` → `verifica_allergeni` ×2 → `cerca_linee_guida`), TC-05 (prodotto inesistente o allergeni mancanti), TC-06 (nome ambiguo), TC-07 (domanda fuori ambito).
- **Benchmark di 20 domande** ([[benchmark-agente]]): a fine lavoro (BM-01) si DEVE rifare con `google/gemma-4-e2b` (`medium` e `off`) e confrontarlo con la linea di base del 2026-12-10 (81 / 51 su 100). I problemi già trovati lì (strumenti ignorati con `off`, allergie senza `verifica_allergeni`, chiamata nativa di Gemma nel testo, «di» che svuota `cerca_prodotto`) sono un buon elenco di cose da correggere prima.

## 14. Checklist di consegna
- [ ] `data/off/catalogo.json` ≥ 50 prodotti, 3–4 categorie; script in `agente/script/` con User-Agent e pause; comando nel README.
- [ ] `mcp-prodotti` con i tre strumenti documentati (nome, descrizione, parametri, risultato, errori) nel README.
- [ ] Agente: `/health`, `/models`, `/chat` conformi a [[contratto-app-agente]] (sezione «Come l'app legge davvero lo stream»).
- [ ] `MAX_ITERAZIONI` e condizione di arresto visibili nel codice; prompt con C-C01..03.
- [ ] Fonti solo dai risultati di `cerca_linee_guida`, senza duplicati.
- [ ] Dockerfile e servizi nel compose; `docker compose up` da macchina pulita funziona.
- [ ] Test pytest verdi; casi TC-02, 03, 05, 06, 07 registrati.
- [ ] ADR scritti, contratto `accettata`, [[domande-aperte]] ripulite.
- [ ] Avvisato il ruolo Applicazione per togliere l'agente ponte.
