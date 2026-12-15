# AGENTS.md — Componente Agente e strumenti (`agente/`)

Valgono anche le regole comuni di `AGENTS.md` nella root del repository.
Questo file riguarda solo il lavoro del ruolo Agente e strumenti.

- Ruolo proprietario: **Agente e strumenti**.
- Guida passo per passo (proposte, non decisioni): `docs/agenti/brief-ruolo-agente.md`.
- Contratti: `docs/agenti/contratti/contratto-app-agente.md`,
  `docs/agenti/contratti/contratto-risultati-ricerca.md`.

## Struttura e comandi

Moduli di `agente/agente/` (servizio HTTP e grafo):
- `server.py`: servizio FastAPI con `/health`, `/models`, `/chat` in SSE.
- `grafo.py`: grafo LangGraph (modello, strumenti, chiusura), instradamento, turno completo.
- `lmstudio.py`: client di LM Studio, lettura dello stream, chiamate scritte come testo.
- `strumenti.py`: client MCP, esiti, sintesi, promemoria, controllo dei codici a barre.
- `numeri.py`: controllo dei numeri della risposta e avviso in coda.
- `fonti.py`: fonti dalle citazioni `[direttiva N, pag. P]` (ADR-018).
- `cronologia.py`: cronologia in formato OpenAI e troncamento.
- `prompt.py`: prompt di sistema.
- `metriche.py`: TTFT, token al secondo, durata.
- `eventi.py`: formato degli eventi SSE e ping.
- `errori.py`: codici e messaggi degli errori fatali.
- `config.py`: configurazione da variabili d'ambiente.

Moduli di `agente/mcp_prodotti/` (server MCP `mcp-prodotti`):
- `server.py`: i tre strumenti e le loro descrizioni (porta 8001).
- `catalogo.py`: catalogo Open Food Facts in SQLite in memoria, `cerca_prodotto`.
- `allergeni.py`: `verifica_allergeni`, regole deterministiche.
- `confronto.py`: `confronta_prodotti`.
- `errori.py`: errore tecnico degli strumenti.
- `testo.py`: normalizzazione del testo di ricerca.

Altro: `script/` (catalogo, `esegui_casi.py`), `tests/`. Studio per la lavagna: `docs/umani/studio-agente.md`.

- Codice dell'agente, dei server MCP del ruolo, script e test: in `agente/`.
- Catalogo Open Food Facts versionato: `data/off/`.
- Casi di prova con modello vero: `valutazione/agente/`.
- Dipendenze con versioni fissate in `requirements.txt` e `requirements-dev.txt`.
- File da non versionare in `agente/.gitignore` (`.venv/`, `__pycache__/`, `.pytest_cache/`).
- Comandi in PowerShell, dalla cartella `agente/`:
  - ambiente: `py -3.12 -m venv .venv`, `.\.venv\Scripts\Activate.ps1`,
    `pip install -r requirements-dev.txt`
  - test: `python -m pytest -q` (esclude i test marcati `integrazione`;
    configurazione in `pytest.ini`; verificato il 2026-12-15: 470 passati, 1 deselezionato)
  - verifiche delle API delle librerie e di LM Studio:
    `docs/agenti/piani/2026-11-30-agente-verifiche.md`
  - catalogo Open Food Facts (rete, **solo a mano**, mai da Docker):
    `python -m script.scarica_catalogo` (catalogo + dizionario degli allergeni,
    con cache in `script/cache_off/`) oppure
    `python -m script.scarica_catalogo --solo-tassonomia` (solo
    `data/off/allergeni_off.json`, il catalogo non si tocca)
  - altri comandi (avvio dei servizi, prova con l'app): da aggiungere
    quando verificati

## Obiettivo

Il servizio «agente» del sistema: riceve dall'app la conversazione, ragiona
con un modello locale e usa gli strumenti per rispondere su prodotti
alimentari confezionati, allergeni ed educazione alimentare.

- Servizio HTTP stateless (ADR-002) che rispetta `contratto-app-agente.md`:
  `/health`, `/models`, `/chat` con eventi SSE.
- Grafo LangGraph esplicito: ciclo modello ↔ strumenti con condizione di
  arresto e massimo di iterazioni visibili nel codice (COM-02).
- Modello servito da LM Studio sull'host, API compatibile con OpenAI (COM-01).
- Strumenti su server MCP: quelli sui prodotti (nostri) e `cerca_linee_guida`
  (ruolo RAG; un sostituto finto finché non è pronto) (COM-03).
- Catalogo locale di Open Food Facts: ≥ 50 prodotti in 3–4 categorie,
  scaricato una volta sola e versionato in `data/off/` (C-O01..06, ADR-003).
- `verifica_allergeni` deterministico, mai «assente» senza dati (C-T03).
- Fonti citate solo dai risultati di `cerca_linee_guida` del turno (COM-05);
  vuoti ed errori dichiarati, mai inventati (COM-06).
- Avvio con `docker compose up` insieme al resto del sistema (CONS-06a).
- Consegna: **2026-12-16**.

## Confini

- **Si lavora solo in `agente/`, `data/off/` e `valutazione/agente/`.** Non
  modificare `app/`, `rag/` né i file comuni della root (`AGENTS.md`,
  `CLAUDE.md`, `README.md`, `docker-compose*.yml`, `.env.example`, `.gitignore`).
  - I blocchi del compose, le variabili nuove di `.env.example` e i testi per
    il README si **propongono** nella pull request; li integra il ruolo
    Applicazione.
  - Se serve davvero cambiare qualcosa fuori da questi confini, fermarsi e
    chiedere all'utente.
- Documenti in `docs/agenti/`: solo i propri ADR (`adr-011`…`adr-019`),
  specifiche e piani del ruolo, le righe del ruolo in `stato-avanzamento.md`
  e le modifiche ai contratti **proposte** (proposta → approvazione del
  gruppo → implementazione).
- Decisioni aperte (DA-10..DA-18 in `domande-aperte.md`, guida § 2): non
  decidere da soli. Le scelte marcate [proposta] nella guida si possono
  seguire solo dicendolo all'utente, sapendo che possono cambiare.
- I contratti sono in stato `bozza`: non trattarli come definitivi.
- **Nessuna chiamata a Open Food Facts a runtime**: la rete verso OFF la usa
  solo lo script di acquisizione del catalogo, lanciato a mano.
- Niente funzioni fuori perimetro: autenticazione, utenti, profili,
  pubblicazione online (COM-09). Nessuna indicazione medica (C-C01).
- Il RAG (corpus, embedding, database vettoriale) non è compito nostro.
- Ignorare la cartella `agent/` e il file `agent.zip` nella root, se
  presenti: sono copie vecchie e non versionate.
- Lavorare a pezzi piccoli: niente blocchi grandi di codice in un solo
  passo, salvo diversa indicazione.
- Codice semplice: ogni membro deve saperlo spiegare alla lavagna (ORG-01).

## Vincoli e regole tecniche

Vincoli imposti dall'app già pronta e dalla traccia (non si scelgono):
- Interfaccia verso l'app: `docs/agenti/contratti/contratto-app-agente.md`,
  soprattutto «Come l'app legge davvero lo stream». Servizio sulla porta 8000,
  raggiunto dall'app come `http://agente:8000`; `/chat` risponde sempre 200
  in SSE. Ogni scostamento dal contratto va proposto al ruolo Applicazione.
- Python + LangGraph; modello in LM Studio sull'host, API compatibile con
  OpenAI (COM-01); strumenti su server MCP (COM-03); condizione di arresto e
  massimo di iterazioni espliciti nel codice (COM-02).
- Agente stateless (ADR-002); modello scelto dall'app a ogni richiesta (ADR-004).
- Nessuna chiamata a Open Food Facts a runtime (ADR-003).
- Calcoli deterministici nel codice, mai nel modello (COM-06, C-T03a).
- Deve partire con `docker compose up` su una macchina pulita (CONS-06a);
  LM Studio non va containerizzato.

Regole di lavoro:
- Le scelte di design si prendono nel brainstorming, vanno nella specifica e,
  se architetturali, in un ADR (`adr-011`…`adr-019`). La guida
  `brief-ruolo-agente.md` è un insieme di **proposte** da valutare, non di
  decisioni.
- Verificare sulla versione installata ogni API di libreria prima di usarla.
- Dipendenze motivate, concordate e con versioni fissate.
- Configurazione solo da variabili d'ambiente con default; nessun
  identificativo di modello scritto nel codice.
- Nessuna credenziale nel repository.

## Metodo: Superpowers

- Usare le skill di Superpowers per brainstorming, specifica, piano,
  implementazione e verifica.
- Non scrivere codice prima che io abbia approvato la specifica e poi il piano.
- Specifiche in `docs/agenti/specs/YYYY-MM-DD-<tema>-design.md`, piani in
  `docs/agenti/piani/YYYY-MM-DD-<tema>-piano.md`.
- Nel brainstorming partire dai documenti del repo: requisiti
  (`requisiti-traccia-c.md`), contratti, ADR, `domande-aperte.md` e le
  proposte di `brief-ruolo-agente.md`. Per ogni proposta dire se è un
  vincolo dell'app o una scelta ancora aperta.
- **Annuncio prima del codice**: prima di creare o modificare file di codice,
  dichiarare in chat «Ora inizio a scrivere il codice: …» e che cosa verrà
  scritto. Vale anche a ogni ripresa dopo una fase non di codice.
- Procedere per incrementi piccoli, ciascuno verificato prima del commit.

## Test e verifiche

- Test pytest ripetibili senza modello attivo e senza rete (modello e server
  MCP finti dove servono). Coprire in particolare le regole di
  `verifica_allergeni`, il formato degli eventi SSE del contratto e gli esiti
  vuoti e di errore degli strumenti.
- Prove reali con LM Studio, con l'app e con Docker tenute separate e
  attivate esplicitamente.
- Una risposta simulata non dimostra che il modello locale sappia usare gli
  strumenti: i casi di prova TC-02, 03, 05, 06, 07 vanno eseguiti con un
  modello vero e registrati in `valutazione/agente/` (richiesta, strumenti
  invocati, risposta, esito).
- Nel resoconto indicare che cosa è stato eseguito, con quale esito, e che
  cosa resta da provare.

## Git

- Branch di lavoro `feat/agente`, creato da `main`; si unisce a `main` con
  pull request.
- Conventional Commits in italiano con gli ID dei requisiti, come nel resto
  del repo: per esempio `feat(agente): ... (COM-02)`, `test(mcp): ... (C-T03)`,
  `docs: ...`.
- Prima di ogni commit: `git status`, controllo del diff, staging selettivo
  dei soli file pertinenti (mai file fuori dai confini di questo ruolo).
- Mai versionare credenziali, `.env`, ambienti virtuali, cache o pesi dei
  modelli; non includere `agent/` e `agent.zip`.
- Push e pull request soltanto su mia richiesta.

## Documentazione

- Documenti in `docs/` secondo le convenzioni di `AGENTS.md` della root:
  frontmatter (`tags`, `stato`, `aggiornato`), wikilink `[[nome-file]]`,
  nomi file unici in kebab-case, italiano.
- Decisioni architetturali in ADR `adr-011`…`adr-019`: `proposta` finché il
  gruppo non le conferma, poi `accettata`; le domande risolte si tolgono da
  `domande-aperte.md`.
- In `docs/agenti/stato-avanzamento.md` aggiornare **solo** le righe del ruolo
  Agente (ed eventuali righe nuove del ruolo) a ogni cambio di fase; non
  modificare le righe degli altri ruoli.
- Documentare ogni strumento MCP (nome, descrizione, parametri, risultato,
  errori) per il README (COM-03, COM-10): il testo si propone nella pull
  request.
- Aggiornare questo file quando cambiano convenzioni stabili (struttura,
  comandi, regole di lavoro), non per annotare l'avanzamento.
