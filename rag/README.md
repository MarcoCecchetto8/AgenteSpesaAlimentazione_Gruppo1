# Componente `rag/` — Documenti e retrieval (membro 2)

Contiene:
- l'ingestion delle **Linee guida per una sana alimentazione – CREA, revisione 2018** in ChromaDB;
- la funzione `cerca_linee_guida`, che il server MCP espone come strumento;
- la valutazione del retrieval (`tests/eval_compare.py`, lista di domande congelata).

Il catalogo prodotti Open Food Facts **non** fa parte di questa cartella: resta in `retrieval/`
finché il gruppo non decide a quale ruolo assegnarlo (vedi `bozze-docs/domande-aperte-proposte.md`).

Bozze dei documenti di ruolo, da spostare in `docs/agenti/` quando sarà disponibile il repository
del gruppo: `bozze-docs/contratto-risultati-ricerca.md`, `bozze-docs/brief-ruolo-rag.md`.

## Prerequisiti
- **LM Studio** con il modello di embedding **`text-embedding-bge-m3` caricato** e il **server attivo**
  (porta predefinita 1234). Serve per l'ingestion e per ogni ricerca; se è spento, `cerca_linee_guida`
  restituisce `errore` entro circa 15 secondi.
- Se i container non raggiungono `host.docker.internal:1234`, attivare **"Serve on Local Network"** nelle
  **Server Settings** di LM Studio (altrimenti il server ascolta solo su `localhost` dell'host).
- **Docker Desktop** per l'avvio in container; **Python 3.12+** solo per l'esecuzione e i test in locale.

## Corpus documentale
- File: `data/linee-guida/linee_guida_2018.pdf` nella radice del repository (231 pagine), scaricato da
  https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf; provenienza e SHA-256 in
  `data/linee-guida/FONTE.md`
- Pagine indicizzate: Introduzione e direttive 1–13 (esclusi crediti, presentazione, prefazione in inglese
  e pagine di copertina dei capitoli). Gli intervalli di pagine sono in `direttive.py`.

| n. | Direttiva |
|---|---|
| 0 | Introduzione (non è una direttiva CREA) |
| 1 | Controlla il peso e mantieniti sempre attivo |
| 2 | Più frutta e verdura |
| 3 | Più cereali integrali e legumi |
| 4 | Bevi ogni giorno acqua in abbondanza |
| 5 | Grassi: scegli quali e limita la quantità |
| 6 | Zuccheri, dolci e bevande zuccherate: meno è meglio |
| 7 | Il sale? Meno è meglio |
| 8 | Bevande alcoliche: il meno possibile |
| 9 | Varia la tua alimentazione: come e perché |
| 10 | Consigli speciali per... (gravidanza, allattamento, bambini, anziani, sportivi) |
| 11 | Attenti alle diete e all'uso degli integratori senza basi scientifiche |
| 12 | La sicurezza degli alimenti dipende anche da te |
| 13 | Sostenibilità delle diete: tutti possiamo contribuire |

## Pipeline di ingestion (`ingest.py`)
1. **Estrazione** con PyMuPDF, riga per riga con informazioni sul font.
2. **Pulizia**: rimozione dei numeri di pagina, correzione dei caratteri errati del PDF (`͘`→`.`, `ϰ`→`4`…),
   punti elenco Wingdings/Symbol → `•`, ricomposizione delle parole spezzate a fine riga.
3. **Metadati**: la direttiva si ricava dalla pagina; la **sezione** è l'ultimo titolo in grassetto incontrato
   (con filtri per escludere le intestazioni di tabelle e figure).
4. **Chunking**: il testo di ogni sezione viene diviso in frasi e raggruppato in chunk di circa 900 caratteri,
   con 150 caratteri di sovrapposizione. Un chunk non supera mai il confine di una sezione. Risultato: 1094 chunk.
5. **Embedding** con LM Studio, modello `text-embedding-bge-m3` (multilingue, senza prefissi), a lotti di 32
   con 3 tentativi per lotto e timeout di 120 s.
6. **Indicizzazione** in ChromaDB (distanza coseno), con id stabili (`d06_p092_c00` = direttiva 6,
   pagina PDF 92, primo chunk). Il nome del modello viene salvato nei metadati della collezione.
   L'ingestion è **idempotente**: prima di calcolare gli embedding confronta l'indice esistente con i chunk attesi.

   | Stato dell'indice | `python -m rag.ingest` | `python -m rag.ingest --reset` |
   |---|---|---|
   | aggiornato (stesso modello e stessi id dei chunk) | **nessuna operazione** (pochi secondi, LM Studio non serve) | ricostruisce |
   | assente o vuoto | costruisce | costruisce |
   | incompleto (stesso modello, id diversi: ingestion interrotta, PDF o chunking cambiati) | ricostruisce | ricostruisce |
   | sorgenti cambiate (stesso modello, impronta di PDF o codice della pipeline diversa, anche con id uguali) | ricostruisce | ricostruisce |
   | creato con un altro modello, o senza indicazione del modello | **si ferma con errore** | ricostruisce |

   La costruzione avviene in una collezione temporanea che sostituisce quella esistente solo a costruzione
   completata: se l'ingestion fallisce, l'indice precedente resta intatto.

## Interfaccia: strumento `cerca_linee_guida`
Contratto completo: `docs/agenti/contratti/contratto-risultati-ricerca.md` (stato: proposta).

```python
from rag.search import cerca_linee_guida, ErroreRicerca
cerca_linee_guida(query: str, direttiva: str | int | None = None, k: int = 4) -> dict
```

| Parametro | Tipo | Descrizione |
|---|---|---|
| `query` | str, obbligatorio | domanda in linguaggio naturale |
| `direttiva` | str `"0"`–`"13"`, facoltativo | filtro sulla direttiva (`"0"` = Introduzione); un intero è convertito in stringa |
| `k` | int 1–10, default 4 | numero massimo di passaggi; fuori intervallo = errore `parametri_non_validi` |

Risultato (`esito` `"ok"`, oppure `"vuoto"` con `risultati: []` e `motivo`):
```json
{"esito": "ok", "query": "Con quale frequenza è opportuno consumare dolci?", "direttiva": null,
 "risultati": [{"chunk_id": "crea2018-d06-p092-00", "documento": "Linee guida per una sana alimentazione (CREA 2018)",
                "direttiva": "6", "direttiva_titolo": "Zuccheri, dolci e bevande zuccherate: meno è meglio",
                "sezione": "Come comportarsi", "pagina": 92, "punteggio": 0.6612,
                "url": "https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf#page=92",
                "testo": "• Modera il consumo di alimenti e bevande dolci nella giornata, …"}]}
```
- `pagina` è la pagina **del file PDF** (da 1). Il numero **stampato** sulla pagina è `pagina - 1`
  (pagina 92 = pagina stampata 91): chi consulta la copia cartacea deve cercare quel numero.
  La pagina stampata resta nei metadati dell'indice (`pagina_stampata`).
- `punteggio` = similarità coseno, **senza arrotondamento**. I passaggi sotto `SOGLIA_PERTINENZA`
  (**0.607**, scelta per bge-m3) vengono scartati; risultati ordinati per punteggio decrescente.

Errori: eccezione `ErroreRicerca` con `codice` e `messaggio` (il server MCP la restituisce come
risultato con `isError: true` e testo JSON `{"codice", "messaggio"}`).

| `codice` | Quando |
|---|---|
| `direttiva_inesistente` | filtro non tra `"0"`–`"13"` (il messaggio elenca quelli validi) |
| `parametri_non_validi` | query vuota; `k` fuori da 1–10 o non intero |
| `indice_non_pronto` | indice non creato o vuoto; indice creato con un modello diverso da quello configurato |
| `embedding_non_disponibile` | LM Studio non risponde o modello non caricato (entro ~15 s) |
| `database_non_raggiungibile` | ChromaDB non risponde |

Indicazioni per il prompt dell'agente: citare **direttiva, sezione e pagina** solo dai `risultati`;
con `vuoto` dichiarare che le Linee guida non trattano l'argomento; con un errore segnalarlo
senza inventare; rifiutare comunque le domande estranee alla traccia (la soglia da sola non basta).

## Configurazione
Le variabili sono documentate in `.env.example`; i valori predefiniti di `config.py` coincidono con quelli.

| Variabile | Predefinito | Note |
|---|---|---|
| `EMBEDDING_MODEL` | `text-embedding-bge-m3` | deve essere caricato in LM Studio |
| `EMBEDDING_PREFISSO_DOC` / `EMBEDDING_PREFISSO_QUERY` | vuoti | solo nomic richiede `search_document: ` / `search_query: ` |
| `SOGLIA_PERTINENZA` | `0.607` | va ricalibrata se si cambia modello (metodo in `tests/eval_compare.py`) |
| `EMBEDDING_TIMEOUT` / `EMBEDDING_TIMEOUT_INGESTION` | 15 / 120 s | domanda singola, senza tentativi ripetuti / lotto di ingestion, 3 tentativi |
| `LMSTUDIO_BASE_URL` | `http://localhost:1234/v1` | dai container: `http://host.docker.internal:1234/v1` |
| `CHROMA_HOST` | vuoto | vuoto = indice locale in `rag/data/chroma/`; in Docker: `chroma` |

Cambiando modello bisogna rifare l'ingestion con `--reset` e ricalibrare la soglia con `eval_compare`.

## Comandi (dalla radice del repository)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r rag/requirements.txt
python -m rag.ingest --dry-run           # controlla estrazione e chunk (senza LM Studio)
python -m rag.ingest                     # indicizza solo se serve (LM Studio acceso con text-embedding-bge-m3)
python -m rag.ingest --reset             # ricostruisce comunque (obbligatorio dopo un cambio di modello)
python -m rag.search "quante volte mangiare dolci" --direttiva 6
python -m pytest rag/tests               # test automatici, senza LM Studio
python -m rag.tests.eval_compare --collezione-produzione   # valuta l'indice di produzione (sola lettura)
python -m rag.tests.eval_compare --modello <id> [--ricostruisci]   # valuta un modello in una collezione separata
python -m rag.tests.casi_rapporto        # esegue i casi di prova del rapporto (bozze-docs/rapporto-valutazione-rag.md)
```

## Valutazione del retrieval
- Domande: `tests/eval_queries.json`, 15 pertinenti (con direttiva e pagine attese) e 9 fuori tema, di cui 4
  "vicine" (cibo e sport non trattati dalle Linee guida). **La lista è congelata**: non va modificata
  dopo aver visto i risultati.
- Metriche: top-1 e top-3 corretti, top-1 nella direttiva giusta, punteggio minimo delle pertinenti,
  massimo delle fuori tema, margine tra i due, soglia calibrata dai dati.
- Le collezioni di valutazione stanno in `rag/data/chroma_eval/` (una per modello) e non toccano la produzione.
  I risultati vengono salvati in `tests/eval_results/`.

## Docker Compose — proposta per il ruolo Applicazione
Il file `docker-compose.yml` è del ruolo Applicazione: questo blocco è solo una **proposta**.
Il servizio `ingest` raggiunge LM Studio, che gira sull'host, tramite `host.docker.internal`, non tramite `localhost`.
```yaml
services:
  chroma:
    image: chromadb/chroma:1.5.9          # stessa versione del client in rag/requirements.txt
    volumes:
      - chroma_data:/data                 # indice persistente tra i riavvii
    healthcheck:                          # l'immagine non ha curl/wget/python: richiesta HTTP con bash e /dev/tcp
      test: ["CMD", "bash", "-c", "exec 3<>/dev/tcp/127.0.0.1/8000 && printf 'GET /api/v2/heartbeat HTTP/1.0\r\nHost: localhost\r\n\r\n' >&3 && grep -q 'HTTP/1.[01] 200' <&3"]
      interval: 5s
      timeout: 3s
      retries: 12
      start_period: 5s

  ingest:                                 # porta l'indice allo stato atteso e termina (idempotente)
    build: { context: ., dockerfile: rag/Dockerfile }
    # comando predefinito: python -m rag.ingest (senza --reset)
    #  - primo avvio: costruisce l'indice (circa 4-11 minuti, serve LM Studio con bge-m3)
    #  - avvii successivi: indice gia' aggiornato -> termina in pochi secondi, senza chiamare LM Studio
    env_file: .env
    environment:
      CHROMA_HOST: chroma
      CHROMA_PORT: "8000"
      LMSTUDIO_BASE_URL: http://host.docker.internal:1234/v1
    extra_hosts:
      - "host.docker.internal:host-gateway"   # necessario su Linux, innocuo su Windows/macOS
    depends_on:
      chroma:
        condition: service_healthy        # parte solo quando Chroma risponde all'heartbeat
    restart: on-failure                   # riprova se LM Studio non e' ancora pronto al primo avvio

volumes:
  chroma_data:
```
Per cambiare modello di embedding: aggiornare `.env` ed eseguire una volta
`docker compose run --rm ingest python -m rag.ingest --reset`. Senza `--reset` il servizio `ingest` si ferma
con un errore esplicito invece di mescolare vettori di modelli diversi.

Il blocco è stato provato con `rag/docker-compose.prova.yml` (stessi servizi, volume di prova): l'indice in
`/data` resta dopo `down`/`up`, al secondo avvio l'ingestion termina in pochi secondi, e l'ingestion parte solo
quando l'healthcheck di Chroma è `healthy`.

Il container dell'agente o del server MCP, se importa `rag.search`, deve installare `rag/requirements.txt`
e avere le stesse variabili `LMSTUDIO_BASE_URL`, `EMBEDDING_*`, `SOGLIA_PERTINENZA` e `CHROMA_*`.

## Limiti noti
Dettagli e numeri in `bozze-docs/rapporto-valutazione-rag.md`.
- **Nessuna soglia separa pertinenti e fuori tema "vicine"**: sulle tre liste di valutazione la domanda fuori tema
  più alta (G06, «Quanti passi al giorno…», 0.661) supera 20 pertinenti su 23. La soglia 0.607 non scarta
  pertinenti ma accetta 2 fuori tema su 17 (G05, G06); è calibrata sulle stesse domande con cui è misurata.
  Il rifiuto delle domande fuori ambito spetta anche al prompt dell'agente.
- **Tabelle**: 6 tabelle con celle spezzate restano testo lineare (1.3, 2.3, 5.1, 5.2, prima pagina della 9.1, 11.2);
  nelle tabelle strutturate alcune intestazioni di colonna si ripetono.
- **Sezioni**: riconosciute dal grassetto; «Consumi fuori casa e prodotti trasformati» è un'etichetta di grafico
  (Figura 7.1) usata come sezione.
- **Prima indicizzazione**: da 4 a 11 minuti (estrazione delle tabelle ~3 minuti + embedding); gli avvii successivi
  con le stesse sorgenti la saltano in pochi secondi.
