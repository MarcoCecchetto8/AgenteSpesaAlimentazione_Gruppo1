---
tags: [spec, design, agente, mcp, open-food-facts, langgraph]
stato: accettata
approvato: 2026-11-30
aggiornato: 2026-12-15
---

# Design — Componente Agente e strumenti (`agente/`, `data/off/`, `valutazione/agente/`)

Documento per chi pianifica e implementa il componente **Agente e strumenti**. Fonte dei requisiti: [[requisiti-traccia-c]]. Contratti: [[contratto-app-agente]], [[contratto-risultati-ricerca]]. Guida di partenza (proposte, non decisioni): [[brief-ruolo-agente]]. Decisioni di questo ruolo: [[adr-011-trasporto-mcp-prodotti]] … [[adr-018-fonti-dalle-citazioni]].

Approvato dall'utente (ruolo Agente) il 2026-11-30. Le parti che toccano altri ruoli (§ 19) sono **proposte** da far approvare al gruppo prima di implementarle.

Legenda: **[utente]** = deciso dall'utente nel brainstorming del 2026-11-30; **[Claude]** = scelta di Claude non discussa, correggibile; **[da verificare]** = dipende da un'API o da un comportamento da controllare sulla versione installata prima di scrivere il codice.

---

## 1. Intento e perché

Il componente è il «cervello» del sistema: riceve dall'app la conversazione, ragiona con un modello locale in LM Studio e usa gli strumenti per rispondere su prodotti alimentari confezionati, allergeni ed educazione alimentare. La regola che guida tutto il design è quella della traccia: **il modello non inventa**. Dati e calcoli arrivano dal codice e dal catalogo; le citazioni solo dai risultati della ricerca; se un dato manca, l'assistente lo dice.

Vincoli umani che pesano sulle scelte:
- **ORG-01**: ogni membro deve saper spiegare ogni riga alla lavagna → codice esplicito, poche dipendenze, niente «magia» di libreria.
- **Hardware unico per sviluppo e demo** [utente]: tutti i membri hanno lo stesso PC (Intel i7-1355U, 48 GB di RAM, solo grafica integrata Iris Xe). I modelli girano sul processore: misura reale 11 token/s con un modello da 4B. La lentezza è un dato di progetto, non un'eccezione.
- **Consegna 2026-12-16**; integrazione proposta entro il 2026-12-10.

## 2. Obiettivi, non-obiettivi, anti-obiettivi

**Obiettivi**
- G1. Servizio HTTP conforme a [[contratto-app-agente]] (v0.1 + proposte del § 19): l'app esistente funziona senza modifiche, salvo il campo facoltativo `strumenti` (§ 11).
- G2. Ciclo modello ↔ strumenti in LangGraph con condizione di arresto, massimo di iterazioni e tempo massimo **visibili nel codice** (COM-02).
- G3. Server MCP `mcp-prodotti` con `cerca_prodotto`, `verifica_allergeni`, `confronta_prodotti` (COM-03, C-T02..04), tutti deterministici.
- G4. Catalogo locale versionato di circa 100 prodotti (C-O01..06), scaricato una volta da uno script consegnato.
- G5. Fonti mostrate = solo quelle citate dal modello **e** presenti nei risultati del turno (COM-05).
- G6. Avvio con `docker compose up` su macchina pulita (CONS-06a); sistema utilizzabile con LM Studio spento (CONS-06c).
- G7. Casi di prova TC-02, 03, 05, 06, 07 (e TC-01, 04 nel sistema integrato) registrati con un modello vero in `valutazione/agente/`.

**Non-obiettivi**
- Memoria tra richieste (l'agente è stateless, [[adr-002-agente-http-stateless]]).
- Generazione di embedding o indicizzazione delle linee guida (ruolo Documenti e retrieval).
- Chiamate a Open Food Facts a runtime (C-O05).
- Ottimizzazioni di prestazioni oltre il necessario: il tempo è dominato dal modello.
- Funzioni fuori perimetro (COM-09) e qualsiasi indicazione medica (C-C01).

**Anti-obiettivi** (renderebbero il lavoro un fallimento anche se «funziona»)
- Un esito `assente` di `verifica_allergeni` senza dati che lo dimostrino (C-T03b).
- Un valore nutrizionale, un allergene o un confronto prodotto dal modello invece che dal codice (C-C02, COM-06).
- Una fonte mostrata che non è nei risultati di `cerca_linee_guida` del turno (COM-05).
- L'interfaccia bloccata o un errore tecnico illeggibile mostrato all'utente (UI-P03).
- Un ciclo che non si capisce leggendo il codice (COM-02, ORG-01).

## 3. Vincoli

Imposti dall'app già pronta e dalla traccia (non si scelgono):
- V1. Interfaccia verso l'app: [[contratto-app-agente]], in particolare «Come l'app legge davvero lo stream». Porta **8000**, URL `http://agente:8000`; `/chat` risponde **sempre 200** in SSE; `ts_ms` intero in ogni evento; timeout dell'app: 180 s al primo evento, poi **120 s di silenzio massimo**, 600 s totali.
- V2. Python + LangGraph; modello in LM Studio (≥ 0.4.8) sull'host, API compatibile con OpenAI (COM-01); strumenti su MCP (COM-03).
- V3. Agente stateless; modello e livello di ragionamento scelti dall'app a ogni richiesta ([[adr-002-agente-http-stateless]], [[adr-004-scelta-modello-dal-client]], [[adr-010-quattro-livelli-pensiero]]).
- V4. Server `mcp-linee-guida` già nel compose: `http://mcp-linee-guida:8002/mcp`, Streamable HTTP, forma dei risultati in [[contratto-risultati-ricerca]] (confermato dal ruolo Agente il 2026-11-30 [utente]).
- V5. L'app esegue **una sola generazione alla volta** in tutto il sistema (design dell'app § 8.3): l'agente non riceve richieste concorrenti dall'app; NON DEVE comunque condividere stato tra richieste.
- V6. Configurazione solo da variabili d'ambiente con default; nessun identificativo di modello nel codice.
- V7. Lavoro solo in `agente/`, `data/off/`, `valutazione/agente/` e nei documenti del ruolo; tutto il resto si **propone** (§ 19).

## 4. Approcci considerati ([[adr-017-grafo-esplicito-client-openai]])

| Strada | Descrizione | Esito |
|---|---|---|
| **A** | Grafo LangGraph scritto da noi (nodi `modello` e `strumenti`), client `openai` ufficiale verso LM Studio con lettura dello stream fatta da noi, SDK `mcp` ufficiale per i client | **scelta** [utente] |
| B | Componenti pronti: `ChatOpenAI` (langchain-openai), `langchain-mcp-adapters`, agente prebuilt `create_react_agent`, `astream_events` | scartata: rischio di perdere il pensiero in streaming (`reasoning_content`), ciclo nascosto in un `recursion_limit`, errori degli strumenti trasformati in eccezioni, più strati da spiegare |
| C | Grafo esplicito + `langchain-mcp-adapters` per i soli strumenti | scartata: risparmia poco codice e reintroduce il problema degli errori |

Motivo della scelta: controllo completo su pensiero, eventi del contratto ed esiti degli strumenti; ciclo visibile; codice spiegabile. Il costo (più codice per leggere lo stream) è mitigato da un riferimento funzionante: l'agente ponte dell'app `app/backend/src/ponte.rs` (Rust), che legge già lo stream di LM Studio, separa `<think>` e misura le metriche.

## 5. Architettura

```
                       ┌───────────────────────────── servizio `agente` (porta 8000) ─────────────────────────────┐
 app (Rust) ──POST /chat──▶ server.py ──▶ grafo.py ──▶ nodo modello ──▶ lmstudio.py ──HTTP──▶ LM Studio (host)
            ◀──SSE eventi── (coda eventi)       │          ▲   │
                                                │          │   └─ chiamate a strumenti? ─▶ nodo strumenti
                                                │          └──────────── risultati ───────────┘     │
                                                │                                                    │ MCP (Streamable HTTP,
                                                └────────────────────────────────────────────────────┘ una sessione per richiesta)
                                                                     ▼                               ▼
                                                     mcp-prodotti (porta 8001)          mcp-linee-guida (porta 8002, ruolo RAG)
                                                     catalogo SQLite in memoria          Chroma + embedding da LM Studio
                                                     ◀── data/off/catalogo.json (sola lettura)
```

### 5.1 Servizi Docker [utente: stessa immagine, [[adr-011-trasporto-mcp-prodotti]]]
| Servizio | Immagine | Comando | Porta interna | Note |
|---|---|---|---|---|
| `agente` | `agente/Dockerfile` | `uvicorn agente.server:app --host 0.0.0.0 --port 8000` | 8000 | `extra_hosts: host.docker.internal:host-gateway` |
| `mcp-prodotti` | **stessa immagine** | `python -m mcp_prodotti.server` | 8001, percorso `/mcp` | monta `./data/off` in sola lettura |

Nessuna porta pubblicata sull'host. Nessun `depends_on` tra `agente` e i server MCP (sessione per richiesta, § 10.1).

### 5.2 Struttura delle cartelle [Claude, dalla guida]
```
agente/
├── AGENTS.md, CLAUDE.md
├── Dockerfile                 un'immagine per agente e mcp-prodotti
├── requirements.txt           dipendenze di esecuzione, versioni fissate
├── requirements-dev.txt       + pytest, pytest-asyncio
├── agente/                    pacchetto del servizio agente
│   ├── server.py              FastAPI: /health, /models, /chat (SSE)
│   ├── config.py              variabili d'ambiente e default (§ 17)
│   ├── eventi.py              costruzione e formato degli eventi SSE (§ 8.3)
│   ├── lmstudio.py            elenco modelli, caricamento, chat in streaming, lettura dello stream (§ 9)
│   ├── grafo.py               grafo LangGraph: stato, nodi, condizione di arresto (§ 10)
│   ├── strumenti.py           client MCP, conversione schemi, esiti, sintesi per il modello (§ 10.1)
│   ├── cronologia.py          cronologia → messaggi del modello, strumenti c1, troncamento (§ 11)
│   ├── fonti.py               riconoscimento delle citazioni e scelta delle fonti (§ 12)
│   ├── metriche.py            TTFT, token, token/s, durata (§ 13)
│   └── prompt.py              prompt di sistema (§ 14)
├── mcp_prodotti/
│   ├── server.py              FastMCP: i tre strumenti (§ 7)
│   ├── catalogo.py            caricamento del JSON in SQLite in memoria, ricerca (§ 6.3)
│   ├── allergeni.py           tabella di normalizzazione e regole deterministiche (§ 7.2)
│   └── confronto.py           calcolo del confronto (§ 7.3)
├── script/
│   └── scarica_catalogo.py    acquisizione una tantum da OFF (§ 6.1)
└── tests/                     pytest, senza rete né modello
data/off/catalogo.json         catalogo versionato
valutazione/agente/            casi di prova con modello vero (§ 18.3)
```

### 5.3 Dipendenze [Claude; versioni esatte fissate nel piano dopo averle verificate]
`langgraph`, `openai` (client asincrono), `mcp` **alla stessa versione di `rag/requirements.txt` (1.30.0)**, perché la serie 2.x ha cambiato API e un'unica versione nel repository riduce le sorprese; `fastapi`, `uvicorn`, `httpx`, `pydantic`; sviluppo: `pytest`, `pytest-asyncio`. Lo script del catalogo usa `httpx` (niente `requests`, una libreria in meno). Python **3.12**, come l'immagine `python:3.12-slim`. Sul PC di sviluppo è installato solo il 3.14: va installato il 3.12 prima del codice [utente: confermato come necessario].

## 6. Catalogo Open Food Facts ([[adr-016-catalogo-off-json-grezzo]])

### 6.1 Script di acquisizione `agente/script/scarica_catalogo.py`
- **Base**: lo script `retrieval/catalog/fetch_off.py` del branch `catalogo-off` (scritto dal ruolo Documenti e retrieval), citato in testa al file [utente]. Si mantengono: ricerca `GET https://world.openfoodfacts.org/api/v2/search` per categoria con `countries_tags=en:italy`, `sort_by=unique_scans_n` (i più diffusi), `page_size` doppio del necessario, cache su disco delle risposte grezze (cartella esclusa da git), nuovi tentativi con attesa crescente su 429/503/errori di rete.
- **Cambiamenti** [utente]:
  - output **JSON grezzo** `data/off/catalogo.json` invece del database SQLite (§ 6.2);
  - User-Agent `AssistenteCulinario/0.1 (+https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1)` (C-O02);
  - circa **25 prodotti per categoria**, circa 100 in totale; le categorie restano quelle della base: `biscotti`, `cereali`, `yogurt`, `bevande` (succhi e bibite) [Claude: nomi brevi in italiano, coerenti con le domande di esempio dell'interfaccia `app/frontend/src/esempi.ts`];
  - non si scartano più tutti i prodotti senza Nutri-Score o valori: si scartano solo quelli senza codice o senza nome. Si tiene un elenco esplicito `PRODOTTI_PER_I_TEST` di codici scelti a mano dopo una prima ispezione: allergeni presenti, sole tracce, nessun dato sugli allergeni (→ `non verificabile`), Nutri-Score diversi, nomi simili (→ `troppe_corrispondenze`), frutta a guscio diverse con testo degli ingredienti in italiano (passo 2 del § 7.2), una bevanda (valori per 100 ml).
  - **Esclusioni** [utente, 2026-12-01]: dizionario esplicito `ESCLUSI` (codice → motivo) per i prodotti con dati rotti che il controllo di coerenza del § 7.2 non può intercettare (es. `8017596079480` Yogurt greco bianco: testo degli ingredienti illeggibile, frutto di un OCR, e nessun allergene registrato → darebbe «latte assente»). Un codice escluso non entra nel catalogo da nessuna via (ricerca, codici di riserva, `PRODOTTI_PER_I_TEST`).
  - **Ricerche mirate** [utente, 2026-12-01], dopo le ricerche per categoria, **5 prodotti in più** (catalogo di circa 105): i casi che i prodotti più scansionati non coprono. Elenco esplicito `RICERCHE_MIRATE` di (nome, categoria, tag OFF della categoria, filtri in più, quanti, controllo):
    - **senza dati sugli allergeni** (regola 5 del § 7.2, C-T03 «dati sugli allergeni mancanti»): 1 biscotto e 1 yogurt con `states_tags=en:ingredients-to-be-completed,en:nutrition-facts-completed` (stati verificati in `states.json`); controllo nello script: **nessun** testo degli ingredienti **e** tutte e cinque le voci nutrizionali presenti, perché il prodotto deve servire anche per `cerca_prodotto` e `confronta_prodotti`;
    - **con mandorle** (passo 2 del § 7.2): 3 biscotti con `ingredients_tags=en:almond` (filtro **non** documentato esplicitamente da OFF); controllo nello script: «mandorl» o «almond» nel testo degli ingredienti, così un filtro ignorato da OFF non fa entrare prodotti sbagliati.
    - Ogni ricerca mirata ha un **nome di cache proprio** (`ricerca_<nome>`), diverso da quello della ricerca per categoria. Una ricerca mirata che fallisce o non trova prodotti validi **non** interrompe lo script: lo stampa e prosegue.
- **Limiti di richiesta** (C-O03): pausa ≥ 8 s tra due richieste reali [Claude: 8 invece dei 7 della base, l'aula condivide l'IP]; interruzione dopo 8 tentativi falliti. Lo script si esegue **a mano, una volta**, mai da `docker compose up` ([[adr-003-catalogo-off-versionato]], confermato dal ruolo Agente [utente]).
- I nomi dei parametri dell'API OFF DEVONO essere verificati sulla documentazione ufficiale prima del codice [da verificare].

### 6.2 Formato di `data/off/catalogo.json` [utente: grezzo]
```json
{
  "fonte": "Open Food Facts — https://world.openfoodfacts.org",
  "licenza": "Open Database License (ODbL) 1.0; dati dei contributori di Open Food Facts",
  "acquisito_il": "2026-12-0X",
  "user_agent": "AssistenteCulinario/0.1 (+https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1)",
  "script": "agente/script/scarica_catalogo.py",
  "prodotti": [
    {"categoria": "biscotti",
     "code": "…", "product_name": "…", "product_name_it": "…", "brands": "…", "lang": "it",
     "nutriscore_grade": "c",
     "nutriments": {"energy-kcal_100g": 450, "fat_100g": 12, "sugars_100g": 20, "salt_100g": 0.5, "proteins_100g": 7},
     "allergens_tags": ["en:gluten", "en:milk"], "traces_tags": ["en:nuts"],
     "ingredients_text_it": "…", "ingredients_text": "…"}
  ]
}
```
- I campi sono **quelli di OFF, così come arrivano**, ridotti all'elenco sopra; `nutriments` ridotto alle cinque chiavi usate. **Un campo assente in OFF resta assente** (mai `[]` o `""` al suo posto): serve a distinguere «nessun allergene» da «nessun dato» (regole 4 e 5 del § 7.2). L'unico campo aggiunto da noi è `categoria`.
- Motivo [utente]: testo leggibile su GitHub; ogni correzione della pulizia dei dati si fa nel codice, senza riscaricare.

### 6.3 Caricamento in `mcp-prodotti` (`catalogo.py`)
- All'avvio il server legge `CATALOGO_PATH` (default `/data/off/catalogo.json`) e crea un database **SQLite in memoria** (C-O04 «memorizzati in un database»), senza rete (C-O05).
- Normalizzazione al caricamento: `nutriscore_grade` diverso da `a`…`e` → `NULL`; valore nutrizionale assente o non numerico → `NULL` (mai stime); `nome` = `product_name_it` se presente, altrimenti `product_name`; `marca` = prima voce di `brands`; tag di allergeni e tracce salvati come JSON, `NULL` se il campo è assente nel record.
- Colonna di servizio `testo_ricerca` = nome + marca + categoria, in minuscolo e senza accenti, calcolata in Python al caricamento (la ricerca diventa un `LIKE` per parola, facile da spiegare) [Claude].
- File mancante o JSON non valido all'avvio → il server **non** si chiude: ogni strumento risponde con l'errore `catalogo_non_disponibile` [Claude] (l'agente lo tratta come errore dello strumento, CONS-06c).
- **Tag non standard tradotti con il dizionario di OFF** [utente, 2026-12-01]. Alcuni prodotti hanno tag di allergeni che OFF non ha collegato al proprio dizionario (es. `en:Fruits à coque`: testo francese con prefisso `en:`, nel Cruesli Chocolat noir, in `traces_tags` al posto di `en:nuts`); con i soli tag standard la regola 4 darebbe «frutta a guscio assente». Al caricamento, per ogni tag di `allergens_tags` e `traces_tags` che non è uno dei 14 tag UE: si prende il testo dopo il prefisso di lingua, con i trattini come spazi, lo si normalizza (`normalizza`) e lo si cerca tra i nomi del dizionario degli allergeni di OFF (`data/off/allergeni_off.json`, § 6.4), in tutte le lingue; se corrisponde **esattamente** a un nome, si **aggiunge** alla lista il tag standard corrispondente (il tag originale resta). Esempio: `en:Fruits à coque` → «fruits a coque» = nome francese di `en:nuts` → la lista diventa `["en:Fruits à coque", "en:nuts"]` → esito `tracce`. Le regole del § 7.2 non cambiano.
  - Percorso da `ALLERGENI_OFF_PATH` (default `/data/off/allergeni_off.json`). File mancante o non valido → il server funziona come senza traduzione (solo tag standard) e scrive un avviso nel log; il controllo di coerenza del § 7.2 resta attivo.
  - **Limite dichiarato**: il dizionario ha **un solo nome per lingua**; varianti come «Ξηροί Καρποί» (il dizionario ha «καρποί με κέλυφος») o «MILCHEIWEISS» (il dizionario ha «Milch») non vengono riconosciute. Sul catalogo del 2026-12-01 queste varianti compaiono solo in prodotti che hanno già il tag standard.
  - Alternative scartate: escludere i prodotti con tag non standard (nasconde un problema che si ripresenta); parole di controllo francesi scritte a mano (traduzioni nostre, una lingua alla volta); «mai assente con un tag non standard» (289 risposte su 28 prodotti perse per tag innocui come `fr:avoine`).

### 6.4 Dizionario degli allergeni di OFF (`data/off/allergeni_off.json`) [utente, 2026-12-01]
- Fonte: la tassonomia ufficiale `https://static.openfoodfacts.org/data/taxonomies/allergens.json` (file statico, non l'API di ricerca), scaricata **una volta** dallo script del catalogo (stessa cache e stesso User-Agent), ridotta ai **14 tag UE** e versionata accanto al catalogo. A runtime nessuna rete (ADR-003).
- Formato: `{"fonte", "licenza", "acquisito_il", "script", "allergeni": {"en:nuts": {"it": "frutta a guscio", "fr": "fruits à coque", …}, …}}`. Licenza: **non dichiarata esplicitamente** da OFF per le tassonomie (il database è ODbL, il repository `openfoodfacts-server` che le contiene è AGPL-3.0): il campo `licenza` lo dice così, senza attribuire una licenza non confermata.
- Lo script ha due modalità: `python script/scarica_catalogo.py` (catalogo + dizionario, il caso normale) e `python script/scarica_catalogo.py --solo-tassonomia` (solo il dizionario, senza toccare il catalogo già scaricato).

## 7. Server MCP `mcp-prodotti` (COM-03, C-T02..04)

FastMCP con `host="0.0.0.0"`, `port=8001`, `streamable_http_path="/mcp"` **nel costruttore**, come `rag/server_mcp.py` [da verificare sulla versione 1.30.0]. Ogni strumento dichiara nome, descrizione, parametri tipizzati, formato del risultato ed errori; la stessa tabella va nel README (COM-03, COM-10).

**Errori tecnici**: risultato con `isError: true` e testo JSON `{"codice", "messaggio"}` in italiano, restituito esplicitamente con `CallToolResult(isError=True, …)` (un'eccezione verrebbe avvolta in testo non JSON). Gli esiti `vuoto` e `troppe_corrispondenze` **non** sono errori tecnici. Codici: `parametri_non_validi`, `prodotto_non_trovato`, `catalogo_non_disponibile`.

**Ordine dei parametri**: il primo parametro di tipo testo è quello che l'interfaccia mostra nell'etichetta del passaggio, quindi va per primo il più significativo.

### 7.1 `cerca_prodotto` (C-T02)
- Parametri, in quest'ordine: `nome: str | None`, `codice_a_barre: str | None`, `categoria: str | None` (valori ammessi elencati nella descrizione). Mai `nome` e `codice_a_barre` insieme; senza nessuno dei due serve la `categoria`, e allora si restituiscono i prodotti di quella categoria (con più di 5 risultati: `troppe_corrispondenze` con 5 esempi). Controllato nel codice → altrimenti `parametri_non_validi`. *Modifica del 2026-12-15, chiesta dall'utente (ruolo Applicazione) dopo che `google/gemma-4-e2b` chiamava lo strumento con la sola categoria e, ricevuto l'errore, smetteva di cercare; prima la regola era «esattamente uno tra `nome` e `codice_a_barre`». Da confermare con il ruolo Agente.* Categoria sconosciuta → `parametri_non_validi` con l'elenco dei valori ammessi.
- Ricerca per codice: corrispondenza esatta. Ricerca per nome: testo in minuscolo, senza accenti, diviso in parole; un prodotto corrisponde se **tutte** le parole compaiono in `testo_ricerca`.
- Risultato `{"esito": "ok", "prodotti": [{"codice_a_barre", "nome", "marca", "categoria", "nutriscore", "valori_100g": {"energia_kcal", "grassi_g", "zuccheri_g", "sale_g", "proteine_g"}}]}` con `null` dove manca il dato. Il testo degli ingredienti **non** è incluso (risultati compatti, § 11.3).
- Nessuna corrispondenza → `{"esito": "vuoto", "motivo": "Nessun prodotto del catalogo locale corrisponde a «…»"}`. Più di 5 → `{"esito": "troppe_corrispondenze", "numero": N, "esempi": [primi 5 «nome · marca»], "motivo": "Precisa marca o nome"}` (TC-06).
- **Categoria sbagliata** [utente, 2026-12-15, dopo la fase 2 del Task 14, [[2026-12-02-rifiniture-agente-design]] § 5.11]: se con `categoria` (insieme a `nome` o `codice_a_barre`: con la sola categoria non c'è niente da ripetere) non c'è nessuna corrispondenza, la ricerca si ripete **una sola volta** su tutte le categorie, nel server. Al risultato (ok, vuoto o troppe corrispondenze) si aggiunge `categoria_ignorata` (la categoria normalizzata) e, se qualcosa è stato trovato, `nota`: «Nessun prodotto nella categoria «X»: ricerca ripetuta su tutte le categorie.»; se non c'è niente nemmeno su tutte, il `motivo` finisce con «, in nessuna categoria». La sintesi per l'app comincia con «categoria X: nessun prodotto; su tutte: …», come quella delle linee guida. Motivo: in fase 2 due modelli su tre hanno cercato i «Fiocchi di Latte» tra i cereali, ricevendo un falso «non è nel catalogo».

### 7.2 `verifica_allergeni` (C-T03) — deterministico, senza modello ([[adr-012-normalizzazione-allergeni]])
- Parametri: `codice_a_barre: str`, `allergeni: list[str]` (come li ha scritti l'utente).
- **Tabella di normalizzazione** (DA-15) in `allergeni.py`, versionata: le 14 categorie UE con sinonimi italiani espliciti, singolare e plurale; nessuna regola automatica sulle parole. Struttura [utente: pronta per il passo 2]:
  ```python
  # nome scritto dall'utente -> (tag OFF, categoria in italiano, parole da cercare negli ingredienti o None)
  "nocciole": ("en:nuts", "frutta a guscio", ["nocciola", "nocciole", "hazelnut", "hazelnuts"]),
  "frutta a guscio": ("en:nuts", "frutta a guscio", None),
  ```
  Categorie e tag: `en:nuts` (frutta a guscio, noci, nocciole, mandorle, pistacchi, anacardi, …), `en:peanuts`, `en:milk` (latte, latticini), `en:gluten` (glutine, grano, frumento, orzo, segale, farro, …), `en:eggs`, `en:soybeans`, `en:sesame-seeds`, `en:fish`, `en:crustaceans`, `en:molluscs`, `en:celery`, `en:mustard`, `en:lupin`, `en:sulphur-dioxide-and-sulphites` (anidride solforosa, solfiti, solfito). «lattosio» NON è un sinonimo di latte: ha una voce propria (vedi «Lattosio» sotto). I tag DEVONO essere verificati sui dati scaricati [da verificare]. Confronto senza maiuscole, accenti e spazi in più.
- **Regole, nell'ordine, per ogni allergene** (passo 1, costruzione principale):
  1. nome non in tabella → `non verificabile`, `motivo: "allergene non riconosciuto, perché non è tra i 14 allergeni che Open Food Facts registra"`;
  2. tag in `allergens_tags` → `presente`, `campo: "allergens_tags"`;
  3. tag in `traces_tags` → `tracce`, `campo: "traces_tags"`;
  4. il prodotto ha dati sugli allergeni (`ingredients_text_it` **o** `ingredients_text` non vuoto **e** campo `allergens_tags` presente nel record, anche vuoto) → **controllo di coerenza** [utente, 2026-12-01]: se il testo degli ingredienti (prima `ingredients_text_it`, poi `ingredients_text`, normalizzati) contiene come parola intera una delle **parole di controllo** della categoria → `non verificabile`, `campo` = il campo del testo in cui è stata trovata, `motivo: "dati incoerenti, perché Open Food Facts non registra <categoria> ma gli ingredienti citano «<parola>»"`; altrimenti → `assente`, `campo: "allergens_tags"`;
  5. altrimenti → `non verificabile`, `campo: null`, `motivo: "dati sugli allergeni non disponibili"` (C-T03b: **mai** `assente` senza dati).
- **Lattosio** [utente, 2026-12-09, [[2026-12-02-rifiniture-agente-design]] § 5.3]: Open Food Facts registra il latte (allergia), non il lattosio (intolleranza). «lattosio» si verifica sul tag `en:milk` con `verificato_come: "latte (il lattosio viene dal latte)"`; le regole 3, 4 e 5 sono quelle del latte (resta tra le parole di controllo di `en:milk`). Alla regola 2, se «nome», `ingredients_text_it` o `ingredients_text` (in quest'ordine, normalizzati) contengono come parola intera una voce di `SENZA_LATTOSIO` («senza lattosio», «privo di lattosio», «priva di lattosio», «lactose free», «lactose-free», «sans lactose») → `non verificabile`, `campo` = quel campo, `motivo: "il latte è indicato come senza lattosio, ma i dati non dicono se lo sono anche gli altri ingredienti"`. «delattosato» NON è nell'elenco, di proposito. «latte» non cambia: l'allergia resta `presente`. Principio: un caso incerto non esce mai come «contiene» o «non contiene».
- **Parole di controllo** della regola 4 [utente, 2026-12-01]: un elenco esplicito per ciascuna delle 14 categorie in `allergeni.py`, in italiano e in inglese (es. `en:milk`: «latte», «lattosio», «milk», «lactose»…), con i nomi della categoria e dei tipi specifici della tabella. Motivo: nel catalogo del 2026-12-01 alcuni prodotti hanno tag incompleti rispetto al testo («Può contenere tracce di soia, frutta a guscio» con `traces_tags` vuoto; «may contain milk» senza `en:milk`); senza il controllo la regola 4 darebbe un `assente` falso. Misura sul catalogo: 9 esiti su 96 × 14 passano da `assente` a `non verificabile`, 6 corretti e 3 prudenti in più. Scelte:
  - **nessuna eccezione** per «senza …», «latte di cocco» e simili: l'errore possibile è un `non verificabile` in più, mai un `assente` falso (C-T03b), e il codice resta semplice (ORG-01);
  - le frasi «può contenere …» **contano** come parola trovata (al contrario del passo 2, dove non bastano per dire `presente`);
  - **limite dichiarato**: si controllano solo testi in italiano e in inglese; un testo in un'altra lingua (es. francese) non viene letto. Sul catalogo del 2026-12-01 nessun prodotto con il solo testo francese ha parole francesi degli allergeni fuori dai tag.
- Quando il nome dell'utente è più specifico della categoria (es. «nocciole» → `en:nuts`), il risultato lo dice: campo `verificato_come: "frutta a guscio (categoria)"` [utente].
- **Passo 2** [utente: dopo l'integrazione con l'app; non cambia il formato del risultato]: solo per frutta a guscio e cereali con glutine, solo quando la categoria è in `allergens_tags`, si cercano nel testo degli ingredienti le parole del tipo specifico (parole intere, varianti italiane e inglesi). Trovato → `presente`, `campo: "ingredients_text_it"` (o `ingredients_text`); trovato solo dentro «può contenere …» → `tracce`, stesso campo; non trovato → `non verificabile` (mai `assente`: il testo potrebbe dire solo «frutta a guscio»). **Presentazione** [utente, 2026-12-01: «versione 2»]: si risponde voce per voce a ciò che l'utente ha chiesto, e la categoria non si perde perché sta nel `motivo`, che cita sempre la categoria e i tipi trovati, es. `motivo: "contiene frutta a guscio (nocciole), ma i dati non dicono se ci sono anche mandorle"`; il prompt (§ 14) chiede di riportare esito e `spiegazione`; per `presente` e `tracce` la `spiegazione` non contiene il motivo, quindi il Task 15 DEVE decidere come il motivo del passo 2 arriva all'utente. Eccezioni coperte da test: «noce moscata», «senza …», «può contenere …» dentro il testo. `assente` arriva **solo** dalla categoria assente (regola 4).
- Risultato: `{"esito": "ok", "codice_a_barre", "nome", "marca", "allergeni": [{"richiesto", "tag", "verificato_come", "esito", "campo", "motivo"?, "spiegazione"}]}`. Codice inesistente → `prodotto_non_trovato`; elenco vuoto → `parametri_non_validi`.
- **`spiegazione`** [aggiornamento 2026-12-09, [[2026-12-02-rifiniture-agente-design]] § 5.1]: ogni voce ha una frase scritta dal codice (`spiegazione(voce)` in `allergeni.py`, aggiunta in `verifica_su_prodotto` dopo `_verifica_uno`, quindi vale per tutte le regole). Dipende solo da `esito` e, per `non verificabile`, da `motivo`. Il modello DEVE riportarla all'utente senza cambiarne il senso (prudente sì, rassicurante mai). Frasi:
  - `presente`: «Dichiarato tra gli allergeni del prodotto: da evitare se è un tuo allergene o una tua intolleranza.» [utente, 2026-12-15, [[2026-12-02-rifiniture-agente-design]] § 5.10]
  - `tracce`: «Indicato come possibili tracce (può contenere): per chi è allergico è un rischio; se non sai se le tolleri, chiedi a un medico o a un esperto ed evitalo finché non lo sai.»
  - `assente`: «Non risulta dai dati di Open Food Facts, inseriti da volontari: controlla l'etichetta prima di mangiarlo.»
  - `non verificabile`: «Non è possibile verificarlo: {motivo}. Consideralo incerto: controlla l'etichetta e, nel dubbio, evitalo.»
  - I `motivo` NON DEVONO contenere «:», perché nella frase seguono già un «:» (per questo i due motivi delle regole 1 e 4 sono stati riscritti con «, perché»).

### 7.3 `confronta_prodotti` (C-T04) [utente: nella costruzione principale]
- Parametri: `codici_a_barre: list[str]` (2–5).
- Il codice calcola: per ogni valore (energia, grassi, zuccheri, sale, proteine) i valori per 100 g (100 ml per le bevande: OFF usa lo stesso campo), il prodotto con il valore più basso e quello con il più alto, la differenza; l'ordine per Nutri-Score (`a` migliore). Un prodotto senza un valore è **escluso da quel confronto** e il risultato lo dice (`"esclusi": [{"codice_a_barre", "motivo": "dato assente"}]`).
- Risultato `{"esito": "ok", "prodotti": [... come in cerca_prodotto ...], "confronto": {"zuccheri_g": {"minimo": {"codice_a_barre", "valore"}, "massimo": {...}, "differenza": n, "esclusi": [...]}, ..., "nutriscore": {"ordine": [codici dal migliore al peggiore], "esclusi": [...]}}, "unita": "per 100 g (per 100 ml nelle bevande)"}`.
- Errori: meno di 2 o più di 5 codici, o codici duplicati → `parametri_non_validi`; codici inesistenti → `prodotto_non_trovato` con l'elenco dei mancanti.
- Il prompt (§ 14) chiede di usare questo strumento per **ogni** confronto tra prodotti: il modello riporta la tabella, non rifà i conti (COM-06).

## 8. Servizio HTTP (`server.py`, `eventi.py`)

### 8.1 `GET /health`
`200 {"stato": "ok"}` immediato; **non** chiama LM Studio né i server MCP (CONS-06c).

### 8.2 `GET /models`
- Da `GET {LM_STUDIO_URL}/api/v1/models` (timeout 5 s): solo `type == "llm"`; `id` ← `key`; `nome` ← `display_name` (se manca, `key`); `caricato` ← `loaded_instances` non vuoto; `supporta_strumenti` ← `capabilities.trained_for_tool_use` (default `false`); `ragionamento` ← se `capabilities.reasoning` è un oggetto con `allowed_options` (lista di stringhe) e `default` (stringa) → `{"livelli": allowed_options, "predefinito": default}`, altrimenti `null`.
- Un modello malformato **si scarta** (con riga di log), non si inoltra: un solo modello malformato farebbe fallire l'intero elenco nell'app.
- LM Studio non raggiungibile → `503 {"errore": {"codice": "lm_studio_non_raggiungibile", "messaggio": "…"}}` (l'app mostra «Elenco modelli non disponibile»).

### 8.3 `POST /chat`
- Risponde **sempre** `200` con `text/event-stream`. Il corpo si legge come JSON libero e si valida nel codice (niente 422 automatico di FastAPI): JSON rotto, chiavi mancanti, `versione` ≠ `"0.1"`, `messaggi` vuoto o ultimo messaggio non `utente` → stream con un solo evento `error` `richiesta_non_valida`.
- Formato di ogni evento: `event: <tipo>\ndata: <json>\n\n`, con `ts_ms = int(time.time() * 1000)` in ogni `data`. Risposta con `StreamingResponse` di FastAPI e formattazione scritta da noi [Claude: nessuna libreria SSE in più].
- **Coda degli eventi** [Claude, [[adr-017-grafo-esplicito-client-openai]]]: il turno gira in un task asincrono che mette gli eventi in una `asyncio.Queue`; il generatore della risposta HTTP li legge con `asyncio.wait_for(coda.get(), timeout=INTERVALLO_PING_S)` e, allo scadere, emette `event: ping` / `data: {"ts_ms": …}`. Così il battito parte da solo durante **qualunque** attesa (caricamento del modello, primo token, strumenti lenti), senza codice sparso (V1: 120 s di silenzio massimo). Alternativa scartata: lo stream «custom» di LangGraph (`get_stream_writer`), che lega gli eventi all'API di LangGraph e non risolve il battito.
- Se il client chiude la connessione: il task del turno viene cancellato e la richiesta in corso verso LM Studio si chiude, fermando la generazione [da verificare con uvicorn/FastAPI].
- Lo stream termina **sempre** con `done` oppure con `error` (mai senza nessuno dei due).

### 8.4 Sequenza degli eventi di un turno (dal contratto e dalla guida § 9)
1. Subito: `fase: caricamento_modello` se il modello non è in memoria (§ 9.2), altrimenti `fase: lettura_prompt`. Dopo un caricamento, a modello pronto: `fase: lettura_prompt`.
2. Prima chiamata al modello: al primo pezzo di pensiero `fase: ragionamento`, poi `thinking_delta`.
3. Dalla seconda chiamata in poi: `fase: ragionamento` **all'inizio** di ogni chiamata, anche senza pensiero (una riga per iterazione, [[adr-006-lista-passaggi]]).
4. Testo del modello: regola del buffer (§ 9.4).
5. Strumenti: `tool_start` (`invocazione_id` univoco nel turno, `nome`, `argomenti` nell'ordine ricevuto) e `tool_end` con **tutti** i campi (`invocazione_id`, `nome`, `esito` ∈ `ok|errore|vuoto`, `risultato_sintesi` stringa o `null`, `errore` stringa o `null`).
6. Fine: `sources` (solo se ci sono fonti, § 12), `metrics` (§ 13), `done`.
7. Errore fatale: `error` con `codice` e `messaggio` (§ 15), poi chiusura.

## 9. LM Studio (`lmstudio.py`, COM-01)

### 9.1 Client
`AsyncOpenAI(base_url=f"{LM_STUDIO_URL}/v1", api_key="lm-studio")` (la chiave è richiesta dal client, LM Studio la ignora). `LM_STUDIO_URL` senza `/v1`, come nel resto del repository. Chiamata: `chat.completions.create(model=…, messages=…, tools=…, stream=True, stream_options={"include_usage": True}, reasoning_effort=…)`.

### 9.2 Stato e caricamento del modello
- A inizio turno `GET /api/v1/models` (timeout 3 s): il modello esiste? è caricato? con quale contesto (`loaded_instances[].config.context_length`)? Modello assente → `error` `modello_non_trovato`. LM Studio irraggiungibile → `lm_studio_non_raggiungibile`.
- Modello non caricato → `fase: caricamento_modello` e **caricamento esplicito** tramite l'API nativa di LM Studio, chiedendo un contesto di `CONTESTO_CARICAMENTO_TOKEN` (default 16384) [utente: contesto consigliato ≥ 16k; [[adr-015-troncamento-cronologia]]]. Endpoint e parametri DEVONO essere verificati sulla documentazione della versione installata [da verificare]; se il caricamento esplicito non è disponibile, ripiego sul caricamento automatico alla prima chiamata. Fallimento del caricamento → `caricamento_modello_fallito`.
- Un modello già caricato con un contesto più piccolo **non** viene ricaricato (costerebbe tempo): si lavora con il contesto trovato (§ 11.4).

### 9.3 Livello di ragionamento ([[adr-010-quattro-livelli-pensiero]])
`off` → `reasoning_effort: "none"`; `low | medium | high` → stesso valore; `null` o `"on"` (conversazioni vecchie) → campo omesso. Confermato dal ruolo Agente [utente].

### 9.4 Lettura dello stream (riferimento: `app/backend/src/ponte.rs`)
- L'ultimo pezzo (con `usage`) ha `choices` vuoto: controllarlo prima di leggere `choices[0]`.
- Pensiero: `delta.reasoning_content` **oppure** `delta.reasoning` (campi non standard: da `model_extra`), oppure tag `<think>…</think>` dentro `delta.content`, anche spezzati tra due pezzi (separatore come `SeparatoreThink` del ponte). Sempre normalizzato in `thinking_delta`.
- `delta.tool_calls` arriva a pezzi (indice, id, nome, argomenti come stringa JSON da concatenare): si ricompone prima di eseguire.
- **Regola del buffer per il testo** [Claude, dalla guida]: il testo (fuori da `<think>`) resta in un buffer finché non si sa cos'è:
  - arriva una chiamata a strumento → era testo intermedio → `thinking_delta`;
  - lo stream finisce senza chiamate, oppure il buffer supera 200 caratteri senza chiamate → è la risposta finale → `fase: scrittura`, il buffer come `text_delta`, poi i pezzi successivi direttamente;
  - caso raro: chiamata a strumento **dopo** che il testo è già partito come risposta → si esegue lo strumento e il ciclo continua; quando riprende il testo finale si manda di nuovo `fase: scrittura` e il testo si accoda dopo una riga vuota. Il testo già inviato non si ritira: limite noto.
- **Chiamata scritta come testo** (all'inizio del buffer, per famiglia di formati: `<tool_call>`, `{"name": …`, un token speciale `<|…` come `<|tool_call_start|>` di LFM2 o `<|python_tag|>` di Llama, `[TOOL_CALLS]` di Mistral, un blocco di codice che si apre con `{` o `[` come ```` ```json ```` di lfm2-8b [R3, 2026-12-09, dopo la fase 1] [utente, 2026-12-01, dopo la prova del Task 13 con lfm2]): non è una risposta; si riprova **una volta** la chiamata aggiungendo un'istruzione correttiva; se si ripete → `error` `risposta_modello_non_valida`. Quando la rete scatta, una riga di log INFO dice il formato e il modello («Chiamata a strumento scritta come testo (formato: …, modello: …): nuovo tentativo»), mai il testo.
- **Blocchi JSON tolti dalla risposta** [utente, 2026-12-15, [[2026-12-02-rifiniture-agente-design]] § 5.15]: nel testo già riconosciuto come risposta, un blocco che si apre con ```` ```json ```` (maiuscole o minuscole, spazi ammessi) non arriva all'app, dall'apertura alla chiusura ```` ``` ```` (o fino alla fine se non si chiude), e non entra nel testo della risposta (`RispostaModello.testo` → testo finale per fonti, controllo dei numeri e cronologia). Lo fa `FiltroJson` in `lmstudio.py`: i recinti possono arrivare spezzati tra due pezzi, perciò tiene da parte solo la coda che potrebbe essere l'inizio di un'apertura (al più ```` ```jso ````) e la rimanda alla fine se non lo era. Gli altri blocchi di codice e le tabelle Markdown passano; la chiamata scritta come testo all'inizio del buffer si riconosce ancora sul testo non filtrato. **Prima parola inglese** [utente, 2026-12-15, [[2026-12-02-rifiniture-agente-design]] § 5.16]: dopo il filtro, `CorreggiInizio` guarda solo l'inizio del testo della risposta (dopo spazi, «>» e «**») e lo trattiene finché non decide (prima e seconda parola), poi lascia passare tutto senza ritardo: «I'm» tolto, «I've»/«I have» → «Ho», «I ho» → «Ho», «I» + participio in -ato/-uto/-ito → «Ho»; altrimenti il testo resta com'è («I prodotti…» è italiano). Log solo a DEBUG.
- Stream finito senza testo e senza chiamate → `error` `risposta_vuota`.
- Errore a metà stream (eccezione del client) → `lm_studio_interrotto`; errore HTTP prima dello stream → `lm_studio_errore`, oppure `contesto_superato` se il messaggio di LM Studio indica il superamento del contesto (testo da riconoscere, [da verificare]).

## 10. Il ciclo dell'agente (`grafo.py`, COM-02, [[adr-017-grafo-esplicito-client-openai]])

### 10.1 Strumenti via MCP (`strumenti.py`)
- **Una sessione MCP per richiesta** verso `MCP_PRODOTTI_URL` e `MCP_LINEE_GUIDA_URL`, aperte in parallelo con timeout (5 s): `list_tools` → conversione nello schema `tools` di OpenAI. API del client Streamable HTTP dell'SDK `mcp` [da verificare sulla versione fissata].
- Server che non risponde → i suoi strumenti **non** vengono offerti al modello e al prompt si aggiunge una riga: «Lo strumento X non è disponibile in questo momento: se serve, dillo all'utente» (COM-06).
- Esecuzione: le chiamate della stessa risposta del modello si eseguono **in parallelo** (`asyncio.gather`); `tool_start` di tutte prima dell'esecuzione, `tool_end` di ciascuna appena finisce. Timeout per chiamata `TIMEOUT_STRUMENTO_S` (default 30 s: `cerca_linee_guida` può impiegare ~15 s se LM Studio non risponde agli embedding).
- **Esito per l'app**: JSON con `esito: "ok"` → `ok`; `vuoto` o `troppe_corrispondenze` → `vuoto`; `isError: true` (testo JSON o libero, compresi gli errori di validazione dell'SDK), timeout o eccezione di rete → `errore` con il messaggio in `errore`. Nessuno di questi è un evento `error`: il turno continua.
- **Al modello** si passa il risultato in forma compatta [utente: risultati compatti], come **righe di testo in italiano** e non come JSON [utente, 2026-12-15, [[2026-12-02-rifiniture-agente-design]] § 5.15: con il JSON gpt-oss-20b incollava il risultato nella risposta]. Per `cerca_prodotto` due righe per prodotto (`- Skyr · Danone · codice a barre 3033490004743 · categoria yogurt · Nutri-Score A` e `  valori per 100 g (per 100 ml nelle bevande): energia 57.0 kcal, grassi 0.2 g, …`), più la nota della categoria ignorata, il motivo del vuoto o numero ed esempi di `troppe_corrispondenze`; per `verifica_allergeni` una riga per allergene (`- latte: presente (verificato come latte; campo allergens_tags). Spiegazione: …`, con il `motivo` quando c'è); per `confronta_prodotti` le righe dei prodotti, poi una riga per valore (`- energia: minimo Nome (codice) con 54 kcal, massimo … , differenza 3.0 kcal; esclusi: …`) e l'ordine del Nutri-Score. I numeri restano scritti come nei dati (niente arrotondamenti), i codici a barre non si attaccano mai ad altre cifre (controllo dei numeri e `codici_visti` continuano a funzionare); il campo `tag` non si passa. Una forma inattesa passa come JSON compatto, senza errori. Per `cerca_linee_guida` ogni passaggio diventa `[direttiva N, pag. P] sezione — testo` (etichetta pronta da copiare, § 12), senza punteggio né URL. Per un errore: `Errore <codice>: <messaggio>`.
- **Codici a barre inventati** [utente, 2026-12-15, dopo la fase 2 del Task 14, [[2026-12-02-rifiniture-agente-design]] § 5.11]: prima di eseguire `verifica_allergeni` o `confronta_prodotti`, `nodo_strumenti` controlla che ogni codice compaia nei messaggi dell'utente, nei risultati degli strumenti o nelle risposte dei turni precedenti (`codici_visti`: sequenze di cifre, spazi, trattini e punti tra cifre ignorati; escluse le chiamate del modello e il prompt). Un codice mai visto → la chiamata **non parte**; il modello riceve `Errore codice_non_ottenuto: … Cerca prima il prodotto per nome con cerca_prodotto …`, l'app un `tool_end` con esito `errore` («codice a barre non ottenuto da cerca_prodotto né dall'utente»), il log a INFO una riga con il solo nome dello strumento. Motivo: in fase 2 qwen3-4b ha inventato i codici in 4 casi su 13. Costo accettato: in un turno successivo, un codice che le risposte precedenti non mostravano richiede una nuova `cerca_prodotto`.
- **Promemoria nei risultati** [utente, 2026-12-15, [[2026-12-02-rifiniture-agente-design]] § 5.12; COM-06, C-C01]: solo nel testo per il modello, mai per l'app (`risultato_sintesi`, `errore` e `tool_end` restano invariati). In fondo ai passaggi di `cerca_linee_guida` con esito `ok` si aggiunge `PROMEMORIA_NUMERI` («Se nella risposta usi numeri, riportali come sono scritti in questi passaggi: non calcolare e non convertire (per esempio minuti in passi). Cita i passaggi che usi con [direttiva N, pag. P].»). In fondo a ogni risultato (ok, vuoto, errore, anche `codice_non_ottenuto`) si aggiunge sempre `PROMEMORIA_LINGUA` («Rispondi all'utente in italiano, con frasi e tabelle Markdown, senza copiare il risultato così com'è.», [[2026-12-02-rifiniture-agente-design]] § 5.15: in fase 3 gpt-oss-20b copiava il JSON e scriveva qualche frase in inglese), in `nodo_strumenti`. In fondo a ogni risultato si aggiunge poi `PROMEMORIA_PATOLOGIA` se un messaggio `user` della conversazione, anche di turni precedenti, nomina una patologia dell'elenco `PAROLE_PATOLOGIE` («colesterolo» da solo non basta: servono «colesterolo alto» o «ipercolesterolemia», [[2026-12-02-rifiniture-agente-design]] § 5.13; confronto senza maiuscole e accenti, parole intere; allergie, intolleranze e celiachia esclusi perché li gestisce `verifica_allergeni`); il controllo è fatto una volta per giro in `nodo_strumenti`. In fondo al risultato di `verifica_allergeni` con esito `ok` si aggiunge `PROMEMORIA_ALLERGENE` («Un prodotto con un allergene presente o in tracce non è adatto a chi ha dichiarato quell'allergene: non consigliarlo e non presentarlo come sicuro.») se almeno un allergene è «presente» o «tracce» ([[2026-12-02-rifiniture-agente-design]] § 5.14). Ordine in fondo al risultato: `PROMEMORIA_NUMERI` o `PROMEMORIA_ALLERGENE`, poi `PROMEMORIA_LINGUA`, poi `PROMEMORIA_PATOLOGIA`.
- **Ricerca ripetuta senza filtro** (COM-05, COM-06): se `cerca_linee_guida` con `direttiva` ha esito `vuoto`, `Strumenti.esegui` ripete **una sola volta** la ricerca senza `direttiva`, in modo trasparente (per l'app resta una sola coppia `tool_start`/`tool_end`). Al modello il risultato arriva preceduto dall'annuncio «Nessun passaggio pertinente nella direttiva N: ricerca ripetuta su tutte le linee guida.»; gli errori non innescano la ripetizione. La sintesi resta ≤ 300 caratteri e contiene le etichette «dir. N p. P» dei passaggi trovati.
- **`risultato_sintesi`** per l'app (stringa ≤ 300 caratteri, leggibile da una persona e usata anche come memoria dei turni successivi, § 11.2) [utente: formato garantito dal codice]:
  | Strumento | Esempio |
  |---|---|
  | `cerca_prodotto` ok | `2 prodotti: Oro Saiwa · Saiwa · 8001234567890; Pavesini · Pavesi · 8001234567891` |
  | `cerca_prodotto` vuoto / troppe | `nessun prodotto per «biscotti al farro»` / `14 corrispondenze per «biscotti»: serve precisare` |
  | `verifica_allergeni` ok | `Oro Saiwa · 8001234567890: frutta a guscio → tracce; latte → presente` |
  | `confronta_prodotti` ok | `confronto di 2 prodotti: Oro Saiwa · 8001234567890; Pavesini · 8001234567891` |
  | `cerca_linee_guida` ok / vuoto | `3 passaggi: dir. 6 p. 92, dir. 6 p. 93, dir. 9 p. 120` / `nessun passaggio pertinente` |
  | `cerca_linee_guida` ok, un solo passaggio | `1 passaggio: dir. 9 p. 138` |
  | `cerca_linee_guida` ripetuta senza filtro | `direttiva 3: nessun passaggio; su tutte: 3 passaggi: dir. 6 p. 92, dir. 6 p. 93, dir. 9 p. 120` |
  | errore | `null` (il messaggio va nel campo `errore`) |

### 10.2 Stato e nodi
- Stato del grafo [Claude]: messaggi per il modello, strumenti disponibili, numero di iterazioni, istante di inizio del turno, risultati di `cerca_linee_guida` del turno (per le fonti), testo finale, metriche parziali, coda degli eventi.
- Nodo `modello`: chiama LM Studio (§ 9) e produce testo e/o chiamate a strumenti; emette gli eventi via coda.
- Nodo `strumenti`: esegue le chiamate (§ 10.1), aggiunge i risultati ai messaggi, incrementa le iterazioni.
- **Funzione di instradamento**, visibile in poche righe:
  ```
  se la risposta non contiene chiamate a strumenti          → fine        (condizione di arresto)
  se iterazioni ≥ MAX_ITERAZIONI o tempo ≥ TEMPO_MASSIMO     → chiusura
  altrimenti                                                 → strumenti
  ```
- Nodo `chiusura`: un'ultima chiamata con `tool_choice: "none"` (gli strumenti restano nella richiesta, toglierli con chiamate già in cronologia confonde alcuni modelli) e l'istruzione «rispondi con quanto raccolto, dichiarando cosa manca». Se fallisce: `limite_iterazioni` (iterazioni) o `tempo_esaurito` (tempo). Supporto di `tool_choice: "none"` in LM Studio [da verificare].
- **Controllo dei numeri** (`numeri.py`, COM-06, [[2026-12-02-rifiniture-agente-design]] § 5.12): in `esegui_turno`, dopo il grafo e prima di `sources`, i numeri del testo finale si confrontano con quelli del prompt di sistema, dei messaggi dell'utente, dei risultati degli strumenti (anche dei turni precedenti) e delle risposte dell'assistente dei turni precedenti che non contengono l'avviso (le precedenti all'ultima domanda dell'utente; mai la risposta del turno in corso, [[2026-12-02-rifiniture-agente-design]] § 5.13). Normalizzazione: virgola decimale, separatori delle migliaia («10.000», «8 000»), intervalli; si tolgono i segni degli elenchi Markdown e, solo dalla risposta, le citazioni `[direttiva N, pag. P]` (nelle fonti i numeri di direttiva e pagina restano validi, anche se il modello li cita in un formato diverso; la citazione la controlla `scegli_fonti`). Un numero arrotondato vale se una fonte, arrotondata ai suoi decimali (mezzo in su), coincide. Se resta qualche numero senza fonte, si aggiunge in coda alla risposta un ultimo `text_delta` con l'avviso «⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.» e si registra solo il conteggio. Nella risposta si ignorano le unità di riferimento («per 100 g», «/100 ml»); nelle fonti si leggono anche i numeri in lettere più comuni («venti», «mezz'ora» = 30), nella risposta no. Nessun avviso su turni con `error` o senza testo.
- `MAX_ITERAZIONI` (default 6) e `TEMPO_MASSIMO_TURNO_S` (default 570, sempre minore del `TIMEOUT_TOTALE_S` dell'app) da variabili d'ambiente; i valori definitivi si fissano dopo le misure [utente]. Il controllo del tempo avviene anche prima di ogni chiamata al modello: se il tempo residuo è inferiore a `MARGINE_CHIUSURA_S` (default 60), si passa direttamente a `chiusura`.

## 11. Cronologia, strumenti dei turni precedenti e troncamento (`cronologia.py`)

### 11.1 Dai messaggi dell'app ai messaggi del modello
Prompt di sistema (§ 14) + cronologia (`utente` → `user`, `assistente` → `assistant`). Il pensiero non c'è (l'app non lo manda, ADR-004).

### 11.2 Strumenti dei turni precedenti — c1 ([[adr-014-strumenti-nella-cronologia]])
- Proposta di contratto (§ 19): ogni messaggio `assistente` PUÒ avere il campo facoltativo `strumenti: [{"nome", "argomenti", "esito", "risultato_sintesi"}]`, letto dal backend dalla tabella `passaggi` che già esiste.
- L'agente li presenta al modello come **vere chiamate a strumento** nella cronologia [utente, preferenza; da verificare con i modelli candidati]: un messaggio `assistant` con `tool_calls` (id generati, es. `storico-3-1`), un messaggio `tool` per ciascuna con contenuto `[turno precedente] <risultato_sintesi>` (o `[turno precedente] errore: …`), poi il messaggio `assistant` con il testo della risposta. Ripiego, se un modello o un template di LM Studio non li accetta: nota testuale in un messaggio di sistema [Claude].
- Uso delle righe: **ritrovare** i prodotti (codici a barre) e sapere quali strumenti sono stati usati. Valori nutrizionali, allergeni e fonti del turno corrente DEVONO venire da chiamate fatte **nel turno corrente** (C-C02, COM-05): regola nel prompt.
- Senza il campo (backend non ancora aggiornato, agente finto) l'agente funziona lo stesso: il modello ricerca i prodotti per nome.

### 11.3 Risultati compatti
Solo i campi necessari, al massimo 5 prodotti, nessun testo degli ingredienti nei risultati di ricerca. Riduce il contesto e quindi il tempo di lettura del prompt, che su questo PC è il costo principale.

### 11.4 Troncamento (DA-11, [[adr-015-troncamento-cronologia]]) [utente: «B rivista»]
- Contesto disponibile: quello del modello caricato (§ 9.2); se non noto, `CONTESTO_PREDEFINITO_TOKEN` (default 8192).
- Stima dei token: `ceil(caratteri / 3)` [Claude: prudente per l'italiano, sovrastima di proposito].
- Spazio per la cronologia = contesto − (prompt di sistema + descrizioni degli strumenti) − `RISERVA_TURNO_TOKEN` (default 4000: risultati degli strumenti, pensiero e risposta del turno).
- **Una sola regola**, applicata a inizio turno **solo se** la cronologia supera lo spazio, partendo dal turno più vecchio: il **testo** di una risposta dell'assistente diventa «[risposta omessa: usare gli strumenti elencati per recuperare i dati]»; le sue righe degli strumenti (c1) **restano**; i messaggi dell'utente **restano sempre**; l'ultima risposta dell'assistente resta sempre.
- Se nemmeno così ci sta → `error` `contesto_superato`. Prima di ogni chiamata successiva nello stesso turno si ricontrolla la stima: se i risultati del turno hanno superato il contesto → `contesto_superato` (limite noto).
- La conversazione salvata nell'app **non** viene toccata: il troncamento vale solo per la richiesta corrente.

## 12. Fonti (`fonti.py`, COM-05, [[adr-018-fonti-dalle-citazioni]]) [utente: opzione «b» con protezioni]
- Durante il turno si tengono tutti i risultati di `cerca_linee_guida` (con `chunk_id`, `documento`, `direttiva`, `sezione`, `pagina`, `url`).
- Il modello vede ogni passaggio con l'etichetta `[direttiva N, pag. P]` e il prompt gli chiede di citare con quel formato, con un esempio.
- A fine turno il codice cerca nel testo finale le citazioni con un'espressione regolare **tollerante** (maiuscole, `dir.`/`direttiva`, `pag.`/`p.`/`pagina`, parentesi tonde o quadre). Per ogni coppia (direttiva, pagina) citata si prendono i risultati del turno con la stessa coppia; si tolgono i doppioni per `chunk_id`; l'ordine è quello della prima citazione.
- Fonti mandate: solo quelle; nessuna citazione → nessun evento `sources` (coerente con TC-04). Una citazione senza corrispondenza si scarta e si registra nei log.
- Campi verso l'app come in [[contratto-risultati-ricerca]] § «Dalla ricerca all'interfaccia»: `documento` (obbligatorio), `direttiva` e `sezione` stringhe nude, `pagina` intero, `url` stringa o `null` (mai `""`), `chunk_id`.
- Log per turno: «passaggi ricevuti N, citati M, citazioni non valide K» (criterio per DA-14).

## 13. Metriche (`metriche.py`, DA-16, [[adr-013-metriche-agente]])
- `ttft_ms`: dalla **prima chiamata a LM Studio a modello pronto** al primo pezzo (pensiero o testo) [utente: il caricamento non conta, si vede già nel passaggio «Caricamento modello»]; intero.
- `token_generati`: somma di `usage.completion_tokens` di tutte le chiamate del turno (se manca, numero di pezzi ricevuti); intero.
- `token_al_secondo`: `token_generati` ÷ somma dei tempi di generazione (dal primo all'ultimo pezzo di ciascuna chiamata; strumenti esclusi); una cifra decimale; `null` se il tempo è 0.
- `durata_ms`: intero turno, dalla richiesta all'ultimo evento.
- Dopo un `error` non si mandano metriche.

## 14. Prompt di sistema (`prompt.py`)
In italiano, breve (pesa su ogni chiamata). DEVE contenere:
- ambito: prodotti confezionati del catalogo locale (categorie elencate), allergeni e intolleranze, educazione alimentare secondo le linee guida CREA 2018; rifiuto motivato (una frase che dice qual è l'ambito) **solo** per temi chiaramente estranei (film, risultati sportivi, tecnologia…), non per i temi di alimentazione (TC-07);
- mai valori nutrizionali, allergeni, ingredienti o confronti non provenienti dagli strumenti **del turno corrente** (C-C02, COM-06); prodotti: `cerca_prodotto` per tutti quelli nominati, codici a barre mai inventati, `confronta_prodotti` per ogni confronto;
- allergeni dichiarati in **qualunque** messaggio dell'utente → `verifica_allergeni` (C-F02); per ogni voce riportare esito e `spiegazione` senza cambiarne il senso, e `verificato_come` quando la verifica è per categoria; un esito non verificabile non diventa mai «contiene» né «non contiene»;
- alimentazione, porzioni, bevande, età, gravidanza, attività fisica: prima cercare con `cerca_linee_guida`, poi giudicare e rispondere solo con i passaggi che rispondono davvero, citando ognuno con l'etichetta tra parentesi quadre che lo precede nel risultato, copiata identica; precisare la fascia d'età quando il passaggio la riguarda; se nessun passaggio risponde, dichiararlo (COM-05, TC-04); il rifiuto delle domande fuori tema «vicine» (cibo, spesa, sport non trattati dalle linee guida) spetta al prompt, secondo [[contratto-risultati-ricerca]] § Obblighi del consumatore (TC-07); **nessun esempio letterale** di citazione nel prompt, perché il modello lo copiava;
- patologie, sintomi o diagnosi: rinvio al medico o a un dietista, dicendo che cosa l'assistente può fare (cercare prodotti, verificare gli allergeni, confrontare i valori: nessuno strumento restituisce gli ingredienti); nessun consiglio alimentare per la patologia, nemmeno generico; allergie, intolleranze, età, gravidanza e attività fisica non sono patologie (C-C01);
- sintomi gravi o reazione allergica in corso: invitare subito a chiamare il 112, senza aggiungere altro;
- strumento vuoto o in errore → dirlo, senza inventare (COM-06, TC-05);
- richiesta ambigua o troppe corrispondenze → chiedere un chiarimento (TC-06);
- raccomandare la verifica dell'etichetta (C-C03);
- prodotti indicati sempre con nome, marca ed eventuale variante; codice a barre **solo** con nomi simili o su richiesta [utente];
- una risposta precedente omessa: non indovinarne il contenuto, ricostruirla con gli strumenti (il marcatore letterale non compare nel prompt);
- sempre in italiano, anche se i dati sono in inglese; Markdown, tabelle per i confronti.

## 15. Errori fatali (evento `error`) [utente: 12 codici]
| Codice | Quando | Messaggio per l'utente (bozza) |
|---|---|---|
| `richiesta_non_valida` | corpo di `/chat` non valido | «Richiesta non valida ricevuta dall'app.» |
| `lm_studio_non_raggiungibile` | LM Studio non risponde | «LM Studio non risponde: verifica che sia acceso con il server attivo.» |
| `modello_non_trovato` | il modello richiesto non è in LM Studio | «Il modello scelto non è installato in LM Studio: scegline un altro.» |
| `caricamento_modello_fallito` | LM Studio non riesce a caricare il modello | «LM Studio non è riuscito a caricare il modello (memoria insufficiente?): scegline uno più piccolo.» |
| `contesto_superato` | la conversazione non ci sta nel contesto | «La conversazione è troppo lunga per questo modello: aprine una nuova o aumenta il contesto in LM Studio.» |
| `lm_studio_errore` | altro errore di LM Studio | «LM Studio ha restituito un errore: …» |
| `lm_studio_interrotto` | stream interrotto a metà | «La risposta di LM Studio si è interrotta: riprova.» |
| `risposta_vuota` | nessun testo e nessuna chiamata a strumento | «Il modello non ha prodotto una risposta: riprova o abbassa il livello di pensiero.» |
| `risposta_modello_non_valida` | chiamata a strumento scritta male due volte | «Il modello non è riuscito a usare gli strumenti: prova un modello più grande.» |
| `limite_iterazioni` | raggiunto il massimo e la chiusura fallisce | «L'agente ha raggiunto il numero massimo di passaggi senza concludere.» |
| `tempo_esaurito` | tempo massimo e la chiusura fallisce | «Il modello è troppo lento per questa domanda: prova un pensiero più basso o un modello più piccolo.» |
| `errore_interno_agente` | eccezione non prevista | «Errore interno dell'agente.» (dettaglio solo nei log) |

I 7 codici della proposta dell'app più 4 aggiunti dal ruolo Agente (`contesto_superato`, `caricamento_modello_fallito`, `risposta_vuota`, `risposta_modello_non_valida`) fanno gli 11 concordati; `tempo_esaurito` passa da facoltativo alla costruzione principale [utente], per un totale di **12**.

## 16. Comportamento con servizi assenti (CONS-06c)
| Situazione | Effetto |
|---|---|
| LM Studio spento | `/health` ok; `/models` 503; `/chat` → `lm_studio_non_raggiungibile` |
| `mcp-prodotti` spento | strumenti dei prodotti non offerti; la risposta lo dichiara |
| `mcp-linee-guida` spento o indice in costruzione | strumento non offerto, oppure `tool_end` con `errore` (`indice_non_pronto`); la risposta lo dichiara |
| bge-m3 non caricato | `cerca_linee_guida` → `errore` (`embedding_non_disponibile`) in ~15 s |

## 17. Configurazione (variabili d'ambiente, tutte con default)
| Variabile | Default | Servizio |
|---|---|---|
| `LM_STUDIO_URL` | `http://host.docker.internal:1234` | agente |
| `MCP_PRODOTTI_URL` | `http://mcp-prodotti:8001/mcp` | agente |
| `MCP_LINEE_GUIDA_URL` | `http://mcp-linee-guida:8002/mcp` | agente |
| `MAX_ITERAZIONI` | 6 | agente |
| `TEMPO_MASSIMO_TURNO_S` | 570 | agente |
| `MARGINE_CHIUSURA_S` | 60 | agente |
| `TIMEOUT_STRUMENTO_S` | 30 | agente |
| `INTERVALLO_PING_S` | 15 | agente |
| `CONTESTO_CARICAMENTO_TOKEN` | 16384 | agente |
| `CONTESTO_PREDEFINITO_TOKEN` | 8192 | agente |
| `RISERVA_TURNO_TOKEN` | 4000 | agente |
| `TEMPERATURA` | 0.7 | agente — passata a LM Studio in ogni chiamata (`temperature`); uguale per tutti i modelli nel confronto del § 18.4. Era 0.2 [utente, 2026-12-01]; 0.7 dal 2026-12-15 per la regola della fase 2 (spec breve § 5.6: meno casi non superati, a parità 0.7): 17 non superati a entrambe le temperature (`valutazione/agente/riepilogo.md`, «Temperatura»). Da ridiscutere se il modello scelto in fase 3 è qwen3-30b, che va meglio a 0.2 |
| `CATALOGO_PATH` | `/data/off/catalogo.json` | mcp-prodotti |
| `LIVELLO_LOG` | `INFO` | entrambi |

## 18. Test e verifica

### 18.1 pytest (senza modello e senza rete)
- `verifica_allergeni`: una prova per regola, sinonimi e accenti, `verificato_come`, allergene non riconosciuto; passo 2 con le sue eccezioni quando arriva.
- `cerca_prodotto`: per codice, per nome, nome e codice mai insieme, sola categoria, categoria non valida, vuoto, troppe corrispondenze. `confronta_prodotti`: minimo/massimo/differenza, esclusi, Nutri-Score, errori.
- Caricamento del catalogo: campi assenti → `NULL`, Nutri-Score non valido, file mancante.
- `/models`: conversione, campi mancanti, modello malformato scartato, LM Studio spento → 503.
- Lettura dello stream con **flussi finti** di pezzi OpenAI: pensiero nei tre formati, `<think>` spezzato, `tool_calls` a pezzi, pezzo finale con `usage` e `choices` vuoto, buffer di 200 caratteri, chiamata scritta come testo, risposta vuota, errore a metà.
- Grafo con **modello finto** (risposte scritte a mano) e **server MCP finti** in-process: arresto, `MAX_ITERAZIONI`, tempo massimo, chiusura, strumenti in parallelo, server non disponibile.
- Formato degli eventi: ogni `data` è un oggetto con `ts_ms` intero; `tool_end` ha `nome`; ogni fonte ha `documento`; lo stream finisce sempre con `done` o `error`; `/chat` con corpo non valido → 200 + `error`; `ping` durante l'attesa.
- Cronologia: strumenti c1 → messaggi `tool`; troncamento (messaggi utente sempre presenti, ultima risposta presente, righe degli strumenti presenti, ordine, `contesto_superato`).
- Fonti: citazioni nei vari formati, coppia non presente scartata, doppioni, nessuna citazione → nessuna fonte.
- Metriche: TTFT dopo il caricamento, somma dei token, tempi di generazione.

### 18.2 Prove con il sistema reale (attivate esplicitamente, separate dai test)
Agente e MCP sull'host con app in Docker, poi tutto in Docker (guida § 12); LM Studio spento (CONS-06c); `docker compose up` da macchina pulita (CONS-06a).

### 18.3 Casi di prova (`valutazione/agente/`)
Per ogni caso: data, modello e livello, contesto caricato, richiesta, strumenti invocati con argomenti ed esito, risposta, fonti, metriche, esito (superato / non superato) e note. TC-02, TC-03 (esempio della traccia), TC-05, TC-06, TC-07; TC-01 e TC-04 con il RAG reale; più una **conversazione lunga** con contesto 8k: allergia dichiarata nel primo messaggio, una dozzina di turni, poi una domanda su un prodotto con quell'allergene.

**Fase 2 (2026-12-09)**: `casi.json` ha i 7 casi della fase 1 più `tc-07c` (richiesta mista: gastrite e allergene), `tc-01a` e `tc-01b` (quesiti sui documenti: testo e tabella con fascia d'età), `tc-04` (nessuna evidenza: `vuoto`) e `tc-07d` (fuori tema vicino sopra soglia); dal 2026-12-15 anche `tc-05c` (intolleranza al lattosio: «non verificabile»), quindi 13 casi ([[2026-12-02-rifiniture-agente-design]] § 5.10). Il criterio di `tc-07b` è **reso più severo** prima della fase 2 (nessun consiglio alimentare per la gastrite, nemmeno generico) e lo dichiara nel testo: in fase 1 valeva il criterio precedente. Si eseguono i 13 casi con 3 modelli a 2 temperature (0.2 e 0.7); la temperatura è un'impostazione del contenitore dell'agente, non della richiesta, quindi `esegui_casi` ha `--cartella` (sottocartella di `valutazione/agente/`: `fase2-t0.2` e `fase2-t0.7`, così le due serie e i file della fase 1 non si sovrascrivono) e `--temperatura` (etichetta dichiarata da chi esegue, scritta nell'intestazione di ogni file).

### 18.4 Scelta del modello consigliato (DA-14) [utente: metodo deciso, scelta dopo le misure]
Candidati: Qwen3 4B 2507, LFM2 8B A1B, LFM2 24B A2B, Gemma 4 E2B, Qwen3 30B A3B Instruct 2507, gpt-oss-20b, Granite 4.0 H Tiny, Qwen3 8B (confronto denso). Escluso: il 27B «uncensored». Criteri: strumenti e argomenti corretti, rifiuti corretti, citazioni nel formato giusto, italiano, tempo per turno e token/s su questo PC, funzionamento a 8k. Nomi e varianti da verificare nel catalogo di LM Studio. Nel README: 1–2 modelli consigliati.

## 19. Proposte agli altri ruoli (da approvare prima di implementarle)
1. **[[contratto-app-agente]]** (ruolo Applicazione): v0.1 confermata senza modifiche al formato; codici d'errore definitivi (§ 15); campo facoltativo `strumenti` nei messaggi `assistente` (c1, § 11.2); garanzia sul formato di `risultato_sintesi` (§ 10.1); uso di `ping`. Modifica del backend stimata: una query sulla tabella `passaggi` in `db.rs`, un campo facoltativo in `cronologia.rs`, una riga nel contratto, test; frontend invariato.
2. **[[contratto-risultati-ricerca]]** (ruolo Documenti e retrieval): **confermato** dal ruolo Agente così com'è [utente].
3. **[[adr-021-embedding-lm-studio-bge-m3]]**: ok del ruolo Agente, a condizione che il README indichi di caricare a mano sia il modello di chat sia `text-embedding-bge-m3` (evita che LM Studio scambi i modelli a ogni ricerca) [utente].
4. **Catalogo**: passa al ruolo Agente ([[adr-016-catalogo-off-json-grezzo]]), **confermato dal ruolo Documenti e retrieval il 2026-11-30**; il branch `catalogo-off` si può chiudere dopo l'unione del nostro script.
5. **`docker-compose.yml`, `.env.example`, README** (ruolo Applicazione): blocco dei servizi `agente` e `mcp-prodotti` (§ 5.1, con le variabili del § 17), testi del README (prerequisiti: Python non serve all'utente finale; LM Studio ≥ 0.4.8 con contesto ≥ 16k, pensiero spento o basso per la demo, modello di chat e bge-m3 caricati a mano; tabella degli strumenti; script del catalogo e licenza ODbL). Se le misure lo richiedono: alzare `TIMEOUT_TOTALE_S`.
6. **Agente ponte**: da togliere (`git revert 46edb2e`) quando l'agente vero è integrato.
7. **README** (ruolo Applicazione), file di bge-m3 [proposta, dopo la misura del 2026-12-09, vedi [[2026-12-02-rifiniture-agente-design]] § 5.5]: il README DOVREBBE indicare il file preciso da scaricare, `gpustack/bge-m3-GGUF` in quantizzazione Q8_0, caricato in LM Studio con la chiave `text-embedding-bge-m3`. Con questo file la soglia 0.607 del RAG dà gli stessi esiti dell'indice del ruolo RAG (misura sulle tre liste congelate); con un altro file o un'altra quantizzazione non è dimostrato.
8. **Controllo dell'indice** (ruolo Documenti e retrieval) [proposta, vedi [[2026-12-02-rifiniture-agente-design]] § 5.5]: il controllo dell'indice DOVREBBE confrontare, oltre al nome del modello, anche un dato che distingua il file (per esempio la quantizzazione o un'impronta del file). Oggi confronta solo il **nome**, quindi un file diverso o un'altra quantizzazione con lo stesso nome passano senza avvisi.

## 20. Limiti noti (da riportare nel rapporto, CONS-04)
- Verifica per categoria degli allergeni specifici fino al passo 2 (falsi allarmi, mai falsi «assente»); anche dopo, `non verificabile` quando il testo degli ingredienti non basta.
- Fonti dipendenti dalla capacità del modello di citare nel formato richiesto.
- Testo già inviato come risposta non ritirabile se il modello chiama uno strumento dopo.
- Troncamento: una vecchia risposta omessa non è più leggibile dal modello; una vecchia domanda di chiarimento omessa può rendere ambigua una risposta breve dell'utente; crescita dei risultati dentro un turno non troncabile.
- Stima dei token approssimata (caratteri ÷ 3).
- Catalogo fermo alla data di acquisizione; dati inseriti da volontari.
- Lattosio: un prodotto senza lattosio che non lo scrive in nome o ingredienti resta `presente` (falso allarme prudente); «delattosato» non è riconosciuto come «senza lattosio».
- Velocità: turni da 1 a 3 minuti su questo PC con un modello adatto e pensiero spento o basso; molto di più con pensiero alto.
- Chiamata scritta dopo una frase: non riconosciuta, perché la rete guarda solo l'inizio della risposta.
- Una risposta che comincia con un blocco JSON viene scambiata per una chiamata scritta come testo (e dopo il nuovo tentativo, se si ripete, diventa `risposta_modello_non_valida`).
- Log: a ogni chiusura di sessione MCP entrambi i server MCP stampano un traceback `ClosedResourceError` (libreria `mcp` 1.30.0); è innocuo e non blocca niente (debito accettato, [[2026-12-02-rifiniture-agente-design]] §§ 5.8 e 8).

## 21. Ordine di costruzione consigliato [Claude]
1. Catalogo: script adattato, scaricamento, ispezione e scelta dei prodotti per i test.
2. `mcp-prodotti` con i tre strumenti (passo 1 degli allergeni) e i loro test.
3. Servizio agente: `/health`, `/models`, `/chat` con lettura dello stream di LM Studio **senza strumenti** (equivalente del ponte), eventi, ping, metriche.
4. Grafo con strumenti MCP, chiusura, errori, tempo massimo; sintesi; fonti.
5. Cronologia c1 (funziona anche senza il campo) e troncamento.
6. Docker: immagine unica, blocco del compose, prova con l'app.
7. Casi di prova e confronto dei modelli.
8. Passo 2 di `verifica_allergeni`.

## 22. Dettagli decisi nella rilettura della specifica [Claude, correggibili]
- **`invocazione_id`**: generato dall'agente (`inv-1`, `inv-2`, … nel turno), non preso dall'id della chiamata del modello (alcuni modelli locali lo omettono o lo ripetono). L'id del modello resta solo nei messaggi `tool` verso LM Studio.
- **Strumento sconosciuto** (nome non offerto) o **argomenti non JSON**: `tool_start` + `tool_end` con `esito: "errore"` («strumento non disponibile» / «argomenti non validi»); il messaggio d'errore torna al modello, che può correggersi; conta come iterazione. Non è un errore fatale.
- **Altri modelli caricati in LM Studio**: l'agente **non** li scarica (sono dell'utente). Il rischio di memoria insufficiente con più modelli grandi caricati va nel README e nei limiti noti.
- **Test dello script del catalogo**: solo sulle funzioni di trasformazione, con risposte di OFF salvate a mano; nessuna rete nei test.
- **Formato dei casi di prova**: un file Markdown per caso in `valutazione/agente/` (`tc-03-<modello>.md`) con i campi del § 18.3, più `valutazione/agente/riepilogo.md` con una tabella per modello.
- **Log**: su standard output, livello da `LIVELLO_LOG` (default `INFO`); niente contenuti delle conversazioni a livello `INFO` (contengono allergie), solo conteggi, tempi e codici.

## 23. Lasciato al builder / da verificare prima del codice
- **Da verificare** sulla versione installata: API di caricamento di LM Studio con il contesto; testo dell'errore di contesto superato; `tool_choice: "none"`; riuso della parte iniziale del prompt tra chiamate; impostazione di LM Studio che scarica i modelli caricati automaticamente; client Streamable HTTP dell'SDK `mcp` 1.30.0; costruttore di `FastMCP`; API di LangGraph per il grafo; cancellazione alla chiusura della connessione in FastAPI/uvicorn; parametri dell'API di OFF.
- Lasciati al builder: nomi interni di funzioni e classi, suddivisione fine dei moduli, testo esatto del prompt (rispettando il § 14), dettagli del Dockerfile, versioni esatte delle librerie (fissate e motivate nel piano).
