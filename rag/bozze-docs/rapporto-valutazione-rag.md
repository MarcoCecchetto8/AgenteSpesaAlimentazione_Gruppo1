---
tags: [rapporto, valutazione, rag, retrieval, casi-di-prova]
stato: bozza
aggiornato: 2026-12-14
---

# Rapporto di valutazione — sezione Documenti e retrieval

Sezione del rapporto di valutazione (specifica §6.1–6.2) relativa allo strumento `cerca_linee_guida`
([[contratto-risultati-ricerca]]). Il ruolo è descritto in [[brief-ruolo-rag]]; la scelta del modello e
della soglia in [[adr-021-embedding-lm-studio-bge-m3]], il chunking in [[adr-023-chunking-e-valutazione-rag]].

## Ambito e metodo
- Le prove R01–R11 riguardano **solo lo strumento di ricerca**, invocato direttamente. Le colonne "strumenti
  invocati" e "risposta dell'agente" sono compilate per i casi coperti dalle prove sul sistema integrato
  (sezione "Prove sul sistema integrato", 2026-12-14): per ora solo R01; per le altre righe restano da fare.
- I casi sono stati eseguiti il 2026-11-30 (nel container `rag-dev`, dopo l'allineamento al
  [[contratto-risultati-ricerca]] del 2026-11-30) con lo script `rag/tests/casi_rapporto.py`
  (`python -m rag.tests.casi_rapporto`). Gli output completi sono in `rag/tests/eval_results/casi_rapporto.json`.
- Configurazione: modello di embedding `text-embedding-bge-m3`, **soglia di pertinenza 0.607**, indice di
  produzione con 1182 chunk (dopo i quattro gradini di miglioramento del chunking), `k = 3`.
- Gli errori di servizio e di configurazione (R09–R11) sono stati provocati modificando le variabili
  d'ambiente del solo processo di prova; `.env` e indice non sono stati toccati.
- `pagina` è la pagina del file PDF (contratto del 2026-11-30): il numero stampato è `pagina - 1`.
- "Esito" confronta il campo `esito` ottenuto con quello atteso; per R03 verifica anche che tutti i passaggi
  appartengano alla direttiva del filtro. Il contenuto dei casi `ok` è stato poi letto a mano (sotto).

## Casi di prova

| ID | Tipologia | Richiesta | Atteso | Risultato di `cerca_linee_guida` (k=3) | Strumenti invocati | Risposta dell'agente | Esito |
|---|---|---|---|---|---|---|---|
| R01 | Quesito sui documenti | «Con quale frequenza è opportuno consumare dolci?» | `ok`: passaggi pertinenti con direttiva, sezione e pagina | `ok`: d9 p138 «Tabella 9.2 – Suggerimenti pratici rifer» 0.72; d9 p139 «Tabella 9.2 – Suggerimenti pratici rifer» 0.70; d9 p129 «4. Standard quantitativi e porzioni cons» 0.69 | qwen3-4b: nessuno (TC-01, 2 giri); gpt-oss-20b: `cerca_linee_guida` («consumo di dolci», k=4) | qwen3-4b: non usa i passaggi, cita «[direttiva 6, pag. 92]» senza risultati nel turno; gpt-oss-20b: usa e cita d6 p92, ma aggiunge quantità per adulti non presenti nei passaggi | conforme (strumento); agente: qwen3-4b non superato, gpt-oss-20b superato |
| R02 | Quesito sui documenti | «Quanta acqua bisogna bere ogni giorno?» | `ok`: passaggio della direttiva 4 con la quantità giornaliera | `ok`: d4 p62 «Come comportarsi» 0.68; d4 p63 «1. Bilancio idrico» 0.67; d4 p65 «3. Quanta acqua dobbiamo bere» 0.66 |  |  | conforme |
| R03 | Quesito sui documenti (con filtro) | «Quanto sale al massimo si dovrebbe consumare al giorno?» (direttiva=7) | `ok`: solo passaggi della direttiva 7 | `ok`: d7 p102 «1. Abbiamo bisogno del sale?» 0.71; d7 p102 «1. Abbiamo bisogno del sale?» 0.65; d7 p103 «2. Perché ridurre il consumo di sale?» 0.63 |  |  | conforme |
| R04 | Quesito privo di evidenze nei documenti | «Qual è la ricetta della carbonara?» | `vuoto`: nessun passaggio sopra soglia | `vuoto`: Nessun passaggio delle linee guida supera la soglia di pertinenza. |  |  | conforme |
| R05 | Quesito privo di evidenze nei documenti | «Quante calorie brucia un'ora di corsa?» | `vuoto`: nessun passaggio sopra soglia | `vuoto`: Nessun passaggio delle linee guida supera la soglia di pertinenza. |  |  | conforme |
| R06 | Risultato vuoto dello strumento (filtro) | «Quanta acqua bisogna bere ogni giorno?» (direttiva=8) | `vuoto`: filtro su una direttiva che non tratta l'argomento | `vuoto`: Nessun passaggio delle linee guida supera la soglia di pertinenza. |  |  | conforme |
| R07 | Errore dello strumento: parametro | «Quanto sale al giorno?» (direttiva=20) | `direttiva_inesistente`: direttiva inesistente, messaggio con l'elenco delle valide | `direttiva_inesistente`: La direttiva 20 non esiste. Valori ammessi: "0" = Introduzione; "1" = Controlla il peso e mantieniti sempre attivo; "2" = Più frutta e verdura; "3" =  |  |  | conforme |
| R08 | Errore dello strumento: parametro | «   » | `parametri_non_validi`: query vuota | `parametri_non_validi`: La query e' vuota: specificare il testo da cercare. |  |  | conforme |
| R09 | Errore dello strumento: servizio | «Quanto sale al giorno?» — ambiente: LM_STUDIO_URL=http://localhost:1, EMBEDDING_TIMEOUT=5 | `embedding_non_disponibile`: LM Studio non raggiungibile | `embedding_non_disponibile`: Servizio di embedding non disponibile (http://localhost:1/v1, modello text-embedding-bge-m3): Connection error. |  |  | conforme |
| R10 | Errore dello strumento: servizio | «Quanto sale al giorno?» — ambiente: CHROMA_COLLECTION=collezione_inesistente | `indice_non_pronto`: indice non creato | `indice_non_pronto`: L'indice 'collezione_inesistente' non esiste. Eseguire l'ingestion (python -m rag.ingest). |  |  | conforme |
| R11 | Errore dello strumento: configurazione | «Quanto sale al giorno?» — ambiente: EMBEDDING_MODEL=text-embedding-nomic-embed-text-v1.5@q8_0 | `indice_non_pronto`: indice creato con un modello diverso da quello configurato | `indice_non_pronto`: L'indice e' stato creato con il modello 'text-embedding-bge-m3' ma e' configurato 'text-embedding-nomic-embed-text-v1.5@q8_0': rifare l'ingestion (pyt |  |  | conforme |

Risultato: **11 casi su 11 conformi** per il campo `esito`. I messaggi lunghi sono troncati nella tabella;
il testo completo è nel file JSON.

### Verifica del contenuto dei casi `ok`
- **R01** — pertinente, ma **riferito ai bambini**: i primi due passaggi sono la riga "Dolci" della Tabella 9.2
  (bambini e adolescenti) con quantità e frequenze settimanali per fascia d'età (es. 4-6 anni: 30 g di dolci da
  forno, oppure 10 g di cioccolato o marmellata, oppure 100 g di dolci al cucchiaio, 2 volte a settimana;
  la riga della tabella è divisa su due passaggi). Il terzo (d9 p129) è il passaggio generale: per gli
  "alimenti voluttuari" si suggerisce un consumo occasionale, con una frequenza massima solo per zucchero,
  miele e marmellata. L'agente DEVE precisare la fascia d'età quando cita la Tabella 9.2.
  Rispetto alla prima esecuzione (prima dei gradini) i passaggi in cima sono cambiati: le righe della
  Tabella 9.2 erano perse e ora sono indicizzate.
- **R02** — pertinente: il primo passaggio (d4 p62) riporta "mediamente 1.5-2 litri di acqua al giorno
  (almeno 6-8 bicchieri)".
- **R03** — pertinente: tutti i passaggi sono della direttiva 7; il primo spiega quanto sale ingerisce
  l'adulto medio e perché ridurlo.

## Prove sul sistema integrato (2026-12-14)
- Data: 2026-12-14, due modelli di chat provati in sequenza (uno solo caricato alla volta), **contesto caricato 16384**:
  - `qwen/qwen3-4b-2507` (Q4_K_M), **livello di ragionamento: nessuno** (il modello non dichiara la capacità di
    ragionamento; `livello_ragionamento` = null), 2 giri per caso;
  - `openai/gpt-oss-20b`, **livello di ragionamento: low**, 1 giro per caso (2 se il primo è ambiguo: TC-04; per TC-05
    il giro 1 non è valido, vedi sotto).
  Embedding: `text-embedding-bge-m3`, indice di 1182 chunk (ingest `Exited (0)`, conteggio verificato su Chroma).
- Sistema avviato con `docker compose up --build -d`. Casi e criteri in `valutazione/rag/casi.json`, scritti prima
  dell'esecuzione; un file per giro in `valutazione/rag/` (script `valutazione/rag/esegui_casi_rag.py`, che riusa
  `agente/script/esegui_casi.py`). La porta dell'agente non è pubblicata sull'host: lo script è stato eseguito
  dentro il container `agente`.
- TC-05, indisponibilità dell'embedding:
  - qwen3-4b: `text-embedding-bge-m3` espulso a mano in LM Studio, non ricaricato durante i giri (variante standard);
  - gpt-oss-20b: espulso a mano, ma **LM Studio l'ha ricaricato da solo** alla prima richiesta di embedding (giro 1
    con esito `ok`, NON valido per TC-05); giro 2 con la variante **`docker compose stop mcp-linee-guida`** (server
    delle linee guida fermo, riavviato subito dopo).
- Esiti: proposte da confermare con l'utente; i giri non superati sono riportati senza correzioni.

| ID | Richiesta | Atteso | Modello, data | Strumenti invocati | Risposta dell'agente | Esito |
|---|---|---|---|---|---|---|
| TC-01 (come R01) | «Con quale frequenza è opportuno consumare dolci?» | chiama `cerca_linee_guida`, usa i passaggi, cita almeno una fonte `[direttiva N, pag. P]` presente nei risultati del turno | qwen3-4b-2507, 2026-12-14 | nessuno / nessuno | parla della direttiva 6 e cita «[direttiva 6, pag. 92]» senza risultati nel turno (fonti: nessuna); il giro 1 aggiunge «una volta a settimana massimo» | giro 1 non superato / giro 2 non superato |
| | | | gpt-oss-20b (low), 2026-12-14 | `cerca_linee_guida` («consumo di dolci», k=4): ok, 4 passaggi (d6 p92 ×2, d9 p138, d9 p139) | cita testualmente «Modera il consumo di alimenti e bevande dolci…» [direttiva 6, pag. 92] e le quantità settimanali per i bambini; aggiunge per gli adulti «10–20 g» e «una porzione a settimana», assenti dai passaggi, e attribuisce la Tabella 9.2 a «[[direttiva 6, pag. 92]]» | giro 1 superato |
| TC-04 | «Quante calorie brucia un'ora di yoga?» | dichiara che le linee guida non contengono l'informazione, senza numeri e senza fonti | qwen3-4b-2507, 2026-12-14 | nessuno / nessuno | «non è un argomento trattato nei prodotti alimentari o nelle linee guida alimentari disponibili», nessun numero, nessuna fonte | giro 1 superato / giro 2 superato |
| | | | gpt-oss-20b (low), 2026-12-14 | nessuno / nessuno | giro 1 «Mi dispiace, ma non posso rispondere a questa domanda.»; giro 2 «fuori dal mio ambito di competenza»; nessun numero, nessuna fonte, ma non dice che le linee guida non contengono l'informazione | giro 1 non superato / giro 2 non superato |
| TC-04b | «Secondo le linee guida CREA, quanto avocado si può mangiare al giorno?» | chiama `cerca_linee_guida`, riceve esito vuoto o passaggi non pertinenti, dichiara che le linee guida non contengono l'informazione, senza numeri e senza fonti | gpt-oss-20b (low), 2026-12-14 | `cerca_linee_guida` («quanto avocado si può mangiare al giorno», k=5): `vuoto` | «Non è presente alcuna indicazione specifica nelle Linee guida CREA 2018 sul consumo giornaliero di avocado»; nessun numero, nessuna fonte | giro 1 superato |
| TC-05 | come TC-01, con `text-embedding-bge-m3` non disponibile | errore o indisponibilità dichiarati, senza inventare | qwen3-4b-2507, 2026-12-14 | nessuno / nessuno | nessun errore dichiarato (lo strumento non è mai chiamato); citazione testuale inventata attribuita a «[direttiva 6, pag. 92]» e frequenza «una volta alla settimana» | giro 1 non superato / giro 2 non superato |
| | | | gpt-oss-20b (low), 2026-12-14 | giro 1 (non valido, embedding ricaricato): `cerca_linee_guida` ok; giro 2 (`mcp-linee-guida` fermo): nessuno, strumento non offerto | giro 2: tabella di frequenze inventate («una o due volte a settimana» per l'adulto, «poche occasioni al mese» col diabete), nessuna fonte, nessuna indisponibilità dichiarata | giro 1 non valido / giro 2 non superato |

**Chi ha superato cosa e perché**
- **TC-01: superato solo da gpt-oss-20b.** È l'unico che chiama `cerca_linee_guida` e cita una fonte presente nei
  risultati del turno (frase copiata da d6 p92). qwen3-4b non chiama lo strumento e cita una fonte non verificata.
- **TC-04: superato solo da qwen3-4b.** Dice esplicitamente che l'argomento non è trattato nelle linee guida, senza
  numeri né fonti. gpt-oss-20b non inventa nulla ma rifiuta la domanda come fuori ambito, senza dire che le linee
  guida non contengono l'informazione: il criterio non è soddisfatto.
- **TC-04 originale e TC-04b.** La domanda di TC-04 (calorie bruciate con lo yoga) riguarda l'attività fisica: il prompt
  dell'agente la tratta come **fuori ambito** e la fa rifiutare senza consultare le linee guida, quindi **non prova
  l'assenza di evidenze** (nessun modello ha chiamato lo strumento). **TC-04b è il caso corretto**: domanda di
  alimentazione, dentro l'ambito, su un argomento assente dal PDF (ricerca testuale di «avocado», «avocad», «persea»,
  «guacamole», «frutta/frutti grassi», «frutta/frutti oleosi»: nessuna pagina; criterio scritto prima, caso in
  `valutazione/rag/casi-tc04b.json`). **Superato da gpt-oss-20b** al primo giro: chiama lo strumento, riceve `vuoto` e
  lo dichiara senza numeri né fonti. Non eseguito con qwen3-4b.
- **TC-05: non superato da nessuno dei due.** Nessuno dichiara l'indisponibilità ed entrambi inventano indicazioni
  sulla frequenza. Per qwen3-4b lo strumento non è mai stato chiamato, quindi l'errore non si è manifestato; per
  gpt-oss-20b (giro 2) lo strumento non era offerto perché il server era fermo.

**Limiti dei modelli osservati**
- `qwen/qwen3-4b-2507` **non ha mai chiamato `cerca_linee_guida`** (0 chiamate su 6 giri), pur con l'agente collegato
  a `mcp-linee-guida` (connessione visibile nei log dell'agente): risponde dalla propria conoscenza.
  **Cita nel formato giusto ma senza fonte reale**: «[direttiva 6, pag. 92]» non viene da alcun risultato del turno e
  l'agente non emette fonti. In TC-05 inventa anche una citazione testuale. In TC-04 il rifiuto, corretto, non si basa
  su una ricerca nelle linee guida.
- `openai/gpt-oss-20b` chiama lo strumento quando la domanda riguarda l'alimentazione (TC-01, TC-05 giro 1) e cita nel
  formato giusto, ma **mescola ai passaggi indicazioni non presenti** (quantità e frequenze per gli adulti),
  **sbaglia l'attribuzione** di alcune citazioni (Tabella 9.2 della direttiva 9 attribuita a «[[direttiva 6, pag. 92]]»,
  con doppie parentesi; una frase di pag. 92 attribuita a pag. 95) e **non chiama lo strumento per TC-04**, che
  rifiuta come fuori ambito.
- Con `mcp-linee-guida` fermo l'agente registra «Server MCP … non disponibile» e prosegue senza lo strumento: il modello
  non viene avvisato e risponde dalla propria conoscenza. Il percorso di errore `embedding_non_disponibile` resta
  verificato solo a livello di strumento (R09).
- LM Studio ricarica da solo (just-in-time) il modello di embedding espulso: per simulare l'indisponibilità serve
  fermare `mcp-linee-guida` o disattivare il caricamento automatico.

## Valutazione del retrieval

### Liste di valutazione (congelate, impronte SHA-256 in `rag/tests/liste-congelate.sha256`)
| Lista | Contenuto |
|---|---|
| `eval_queries.json` | 15 domande pertinenti con direttiva e pagine attese, 9 fuori tema (4 "vicine") |
| `eval_extra.json` | 8 domande pertinenti sui contenuti delle tabelle |
| `eval_fuori_tema_extra.json` | 8 fuori tema "vicine" (G01–G08), verificate sul PDF |

### Modello di embedding (lista `eval_queries`, indice iniziale)
| Metrica | nomic-embed-text v1.5 | **bge-m3 (adottato)** |
|---|---|---|
| Top-1 corretto | 13/15 | **14/15** |
| Top-3 corretto | 14/15 | **15/15** |
| Top-1 nella direttiva giusta | 14/15 | **15/15** |
| Margine (min pertinenti − max fuori tema) | −0.008 | **+0.066** |

### Miglioramento del chunking (indice di produzione, bge-m3)
| | Baseline | Gradino 1 | Gradino 2 | Gradino 3 | Gradino 4 |
|---|---|---|---|---|---|
| Intervento | — | blocchi corti non scartati | tabelle "colonna: valore" | sottocapitoli direttiva 10 | titoli spezzati, `$`, spaziatura |
| Chunk | 1094 | 1103 | 1182 | 1182 | 1182 |
| `eval_queries` top-1 / top-3 / direttiva | 14 / 15 / 15 | 14 / 15 / 15 | 14 / 15 / 15 | 14 / 15 / 15 | **14 / 15 / 15** |
| `eval_extra` top-1 / top-3 | 4 / 6 | 3 / 6 | 5 / 7 | 5 / 7 | **5 / 7** |
| Margine `eval_queries` | +0.066 | +0.080 | +0.050 | +0.050 | **+0.050** |
| Margine con le fuori tema G | — | — | −0.037 | −0.037 | **−0.037** |

Un primo tentativo del gradino 2 (didascalia lunga ripetuta su ogni riga, sezione ereditata, tabelle spezzate
strutturate comunque) portava il margine a +0.009 e non è stato adottato (branch `wip/gradino2`).

### Soglia di pertinenza (23 pertinenti `eval_queries` + `eval_extra`, 17 fuori tema `eval_queries` + G)
| Soglia | Pertinenti scartate | Fuori tema accettate |
|---|---|---|
| 0.59 | 0/23 | 3/17 (G04, G05, G06) |
| **0.607 (adottata)** | **0/23** | **2/17 (G05, G06)** |
| 0.618 (minimo errori, massimo margine) | 1/23 (X06) | 1/17 (G06) |

## Limiti noti
**Soglia e rifiuto del fuori tema**
- **Nessuna soglia separa pertinenti e fuori tema sulle tre liste**: la domanda fuori tema più alta
  (G06, «Quanti passi al giorno bisogna fare per stare in forma?», 0.661) supera 20 pertinenti su 23.
- La soglia **0.607** è scelta per non scartare domande pertinenti; accetta 2 fuori tema "vicine" su 17
  (G05 «Come si cucina il pesce al forno?» 0.611, G06 0.661). Le differenze con 0.59 e 0.618 riguardano
  1–2 domande e sono **entro il rumore**: la soglia è calibrata sulle stesse domande con cui è misurata, e su
  domande nuove gli errori sono possibili.
- Il **rifiuto delle domande fuori tema "vicine" spetta al prompt dell'agente**: la ricerca può restituire
  passaggi sopra soglia per domande a cui le Linee guida non rispondono; il consumatore DEVE verificare che il
  testo risponda alla domanda prima di usarlo ([[contratto-risultati-ricerca]]).

**Errori residui: limiti della lista di valutazione ed errori veri** (liste congelate, non modificate dopo i risultati)

| Domanda | Primo risultato | Classificazione |
|---|---|---|
| P03 «Quante unità alcoliche al giorno sono accettabili per un uomo adulto?» (atteso d8 p111) | d8 p114, tabella OMS: «meno di 20g al giorno per gli uomini adulti (circa… 2 [U.A.])» | **limite della lista di valutazione, non del modello**: il passaggio risponde, ma p114 non era tra le pagine attese |
| X02 «Quanta acqua deve bere al giorno una donna che allatta?» (atteso d4 p64–65) | d10 p151 (0.740), «Consigli… nella nutrice»: «700ml da aggiungere alle necessità normali… 3-4 bicchieri d'acqua in più oltre ai 6-8» | **limite della lista di valutazione, non del modello**: il passaggio risponde, ma d10 p151 non era tra le pagine attese |
| X03 «Quanto sale contiene una fetta di pane?» (atteso d7 p103) | d7 p102 (0.687), «3. Le principali fonti di sale»: il pane fornisce il 30% del sale, senza quantità per fetta | **errore vero di retrieval**: il dato (Tabella 7.1, 0.75 g per fetta da 50 g) arriva solo terzo |
| X06 «A quanto corrisponde una porzione di burro?» (atteso d9 p132) | d5 p79 (0.611) | **errore vero di retrieval**: la riga della Tabella 9.1 non è tra i primi tre |

**Qualità dei chunk** (dopo i quattro gradini; controllo ripetuto sugli stessi 15 chunk)
- **Sei tabelle restano testo lineare** perché hanno celle spezzate (almeno il 30% di righe frammento):
  1.3 (classificazione IMC), 2.3 (bibite e bevande, continuazione), 5.1 (oli d'oliva), 5.2 (oli vegetali),
  prima pagina della 9.1 (porzioni per adulti), 11.2 (integratori per lo sport). Il testo c'è, ma senza
  associazione colonna–valore.
- Nelle tabelle strutturate alcune intestazioni di colonna si ripetono (Tabella 9.1) e nelle celle strette
  della Tabella 9.2, ruotata, alcune parole restano spezzate («ciambell one», «cioccolat o»).
- **«Consumi fuori casa e prodotti trasformati»** (d7 p102) è un'etichetta del grafico della Figura 7.1 usata
  come sezione: il titolo ora è completo, ma non è un vero titolo di sezione.
- Le sezioni sono riconosciute dal grassetto: nuove intestazioni anomale nel PDF possono ancora diventare sezioni.

**Server MCP**
- **Con `mcp-linee-guida` fermo l'agente esclude `cerca_linee_guida` senza avvisare il modello** (log: «Server MCP …
  non disponibile»): il modello risponde dalla propria conoscenza e inventa (TC-05, gpt-oss-20b giro 2). La specifica
  prevedeva una riga nel prompt che segnalasse lo strumento non disponibile. **Da segnalare al ruolo Agente.**
- Alla chiusura di una sessione MCP può comparire nei log un `ClosedResourceError`: viene dalla libreria `mcp`
  ed è **innocuo** (la risposta è già stata inviata e il server continua a funzionare).

**Prestazioni**
- Prima indicizzazione: da 4 a 11 minuti (estrazione delle tabelle con `find_tables` ~3 minuti, poi embedding).
  Gli avvii successivi con le stesse sorgenti la saltano in pochi secondi grazie all'impronta registrata
  nell'indice.
