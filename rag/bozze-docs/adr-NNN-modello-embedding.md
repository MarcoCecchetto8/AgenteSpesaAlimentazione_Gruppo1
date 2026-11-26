---
tags: [adr, decisione, rag, embedding, retrieval, soglia]
stato: proposta
aggiornato: 2026-11-26
---

# ADR-NNN: modello di embedding, soglia di pertinenza e chunking delle Linee guida

Il numero dell'ADR va assegnato quando la bozza sarà spostata in `docs/agenti/decisioni/` (primo numero libero).
Riguarda il ruolo descritto in [[brief-ruolo-rag]] e lo strumento definito in [[contratto-risultati-ricerca]];
le misure complete sono in [[rapporto-valutazione-rag]].

## Contesto
Lo strumento `cerca_linee_guida` cerca nelle *Linee guida per una sana alimentazione – CREA 2018*, un documento in
italiano. Il modello di embedding gira in LM Studio, come il modello linguistico dell'agente. Occorre scegliere:
1. il modello di embedding;
2. la soglia di pertinenza sotto la quale i passaggi vengono scartati;
3. come estrarre e dividere in chunk il PDF, che contiene molte tabelle (anche ruotate e su più pagine).

La valutazione usa tre liste congelate prima di vedere i risultati (impronte SHA-256 in
`rag/tests/liste-congelate.sha256`):

| Lista | Contenuto |
|---|---|
| `eval_queries.json` | 15 domande pertinenti con direttiva e pagine attese, 9 fuori tema (4 "vicine") |
| `eval_extra.json` | 8 domande pertinenti sui contenuti delle tabelle |
| `eval_fuori_tema_extra.json` | 8 fuori tema "vicine" (G01–G08), verificate sul PDF |

## Decisione
1. Il modello di embedding DEVE essere **`text-embedding-bge-m3`**, senza prefissi.
2. La soglia di pertinenza è **0.607** (`SOGLIA_PERTINENZA`, configurabile da `.env`).
3. Il chunking adotta i quattro gradini descritti sotto (tabelle "colonna: valore", sezioni corrette).
4. Il rifiuto delle domande fuori tema "vicine" NON può essere affidato alla sola soglia: il consumatore DEVE
   verificare che i passaggi rispondano alla domanda ([[contratto-risultati-ricerca]]).

## 1. Modello di embedding: nomic-embed-text v1.5 e bge-m3
Misure su `eval_queries.json` con l'indice iniziale (1094 chunk), collezioni di valutazione separate.

| Metrica | nomic-embed-text v1.5 | **bge-m3** |
|---|---|---|
| Top-1 corretto | 13/15 | **14/15** |
| Top-3 corretto | 14/15 | **15/15** |
| Top-1 nella direttiva giusta | 14/15 | **15/15** |
| Punteggio minimo pertinenti | 0.72 | 0.62 |
| Punteggio massimo fuori tema | 0.73 | 0.56 |
| **Margine** (min pertinenti − max fuori tema) | **−0.008** (le zone si sovrappongono) | **+0.066** |
| Soglia calibrata | 0.716 (1 fuori tema accettata) | 0.591 (nessun errore) |
| Costruzione della collezione | 186 s | 276 s |

Motivazione: bge-m3 è migliore su tutte le misure di qualità e, a differenza di nomic (addestrato soprattutto
su testi inglesi), separa con una soglia le domande pertinenti da quelle fuori tema della lista. Il costo è un
tempo di indicizzazione maggiore (+48% nella misura, da 4 a 11 minuti in produzione secondo il carico di LM Studio).

## 2. Chunking: quattro gradini
Ogni gradino è stato misurato sull'indice di produzione e tenuto solo se non peggiorava top-1/top-3 di
`eval_queries` e non portava il margine sotto +0.05.

| | Baseline | Gradino 1 | Gradino 2 | Gradino 3 | Gradino 4 |
|---|---|---|---|---|---|
| Intervento | — | blocchi di testo corti non scartati (celle di tabella) | tabelle con `find_tables`: righe "colonna: valore", titolo breve, sezione = tabella, sotto-intestazioni; tabelle spezzate come testo lineare | sottocapitolo della direttiva 10 davanti alle sezioni generiche («Menopausa › Come comportarsi») | titoli divisi tra blocchi uniti, «de lla» → «della», rimozione dei richiami `$` |
| Chunk | 1094 | 1103 | 1182 | 1182 | 1182 |
| `eval_queries` top-1 / top-3 / direttiva | 14 / 15 / 15 | 14 / 15 / 15 | 14 / 15 / 15 | 14 / 15 / 15 | **14 / 15 / 15** |
| `eval_extra` top-1 / top-3 | 4 / 6 | 3 / 6 | 5 / 7 | 5 / 7 | **5 / 7** |
| Margine `eval_queries` | +0.066 | +0.080 | +0.050 | +0.050 | **+0.050** (esatto +0.0502) |
| Margine con le fuori tema G | — | — | −0.037 | −0.037 | **−0.037** |

- Un primo tentativo del gradino 2, con la didascalia lunga ripetuta su ogni riga, la sezione ereditata e le
  tabelle spezzate strutturate comunque, portava il margine a **+0.009** e non è stato adottato
  (conservato sul branch `wip/gradino2`).
- I gradini 3 e 4 non cambiano le misure, perché modificano sezioni e titoli mentre gli embedding sono calcolati
  sul testo; migliorano le citazioni.
- Le tabelle con almeno il 30% di righe "frammento" (prima colonna vuota e nessun dato numerico) restano testo
  lineare: una riga strutturata sbagliata è peggio di un testo lineare.

## 3. Soglia di pertinenza
Calibrata sulle tre liste: 23 pertinenti (`eval_queries` + `eval_extra`) e 17 fuori tema (`eval_queries` + G),
con i punteggi esatti del primo risultato sull'indice del gradino 4.

| Soglia | Pertinenti scartate | Fuori tema accettate |
|---|---|---|
| 0.59 | 0/23 | 3/17 (G04 0.603, G05 0.611, G06 0.661) |
| **0.607 (adottata)** | **0/23** | **2/17 (G05, G06)** |
| 0.618 (minimo errori, massimo margine) | 1/23 (X06, il cui primo risultato è comunque errato) | 1/17 (G06) |

Motivazione: 0.607 non scarta domande pertinenti. Le differenze con 0.59 e 0.618 riguardano 1–2 domande e sono
entro il rumore, perché la soglia è calibrata sulle stesse domande con cui è misurata. **Nessuna soglia separa
le due classi**: G06 («Quanti passi al giorno bisogna fare per stare in forma?», 0.661) supera 20 pertinenti su 23.

## 4. Bug trovati durante la valutazione
1. **Ingestion idempotente che saltava le modifiche ai metadati.** Se l'impronta delle sorgenti cambiava ma gli
   id dei chunk restavano uguali (gradino 3: cambiano solo le sezioni), l'indice risultava "già aggiornato" e non
   veniva ricostruito. La prima misura del gradino 3 era quindi falsa ed è stata scartata. Ora un'impronta
   diversa provoca sempre la ricostruzione (stato `sorgenti_cambiate`); c'è un test di regressione.
2. **Normalizzazione dei titoli in parte mai eseguita.** In `normalizza_titolo` un'istruzione era finita dentro
   un commento, per cui la numerazione non veniva sistemata («2.le eta’» invece di «2. Le eta’»). Corretto nel
   gradino 4, con test.

## Limiti noti
- La soglia non basta a rifiutare le domande fuori tema "vicine": 2 su 17 passano con 0.607.
- Tutte le soglie e i margini sono misurati sulle stesse domande usate per sceglierli: su domande nuove gli
  errori sono possibili.
- Errori residui:
  - X03 (sale in una fetta di pane) e X06 (porzione di burro) sono **errori veri di retrieval**;
  - P03 e X02 sono **limiti della lista di valutazione**: il passaggio restituito risponde, ma non era tra le
    pagine attese.
- Sei tabelle restano testo lineare (1.3, 2.3, 5.1, 5.2, prima pagina della 9.1, 11.2).
- «Consumi fuori casa e prodotti trasformati» è un'etichetta di grafico usata come sezione.
- Prima indicizzazione da 4 a 11 minuti; gli avvii successivi con le stesse sorgenti la saltano.

## Conseguenze
- LM Studio DEVE avere caricato `text-embedding-bge-m3`, oltre al modello linguistico: va indicato nei prerequisiti
  del README della radice.
- Cambiando modello DEVE essere rifatta l'ingestion (`python -m rag.ingest --reset`) e ricalibrata la soglia con
  `rag/tests/eval_compare.py`; l'indice registra il modello e rifiuta query con un modello diverso.
- Il prompt dell'agente DEVE prevedere il rifiuto delle domande fuori ambito e la verifica dei passaggi incerti.
