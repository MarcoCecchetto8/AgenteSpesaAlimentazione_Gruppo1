---
tags: [adr, decisione, rag, chunking, valutazione, tabelle]
stato: accettata
aggiornato: 2026-12-01
---

# ADR-023 — Chunking delle linee guida in quattro gradini e valutazione con tre liste congelate
**Accettata il 2026-12-01**: approvata dal ruolo Applicazione (Mattia).

Descrive come il PDF delle linee guida diventa chunk (C-D03) e come è stata misurata la qualità del retrieval (C-T01, COM-04, CONS-04). Il modello e la soglia sono in [[adr-021-embedding-lm-studio-bge-m3]], il database in [[adr-020-database-vettoriale-chroma]]. I file citati con percorso sono nel branch `feat/rag` (componente `rag/`).

## Contesto
- Il PDF (231 pagine, nessun segnalibro) contiene molte **tabelle**, anche ruotate e su più pagine, e titoli in grassetto non sempre affidabili (intestazioni di tabella in grassetto come i titoli veri).
- C-D03: ogni chunk DEVE avere direttiva, sezione e pagina; le citazioni (COM-05, UI-05) mostrano la sezione all'utente, quindi una sezione sbagliata è una citazione sbagliata.

## Decisione (proposta dal ruolo Documenti e retrieval)
### Pipeline di base
- Estrazione riga per riga con PyMuPDF; pulizia di numeri di pagina, caratteri errati del PDF, punti elenco, parole spezzate.
- Direttiva ricavata dalla pagina (intervalli di pagine per direttiva; 0 = introduzione e premesse); sezione = ultimo titolo in grassetto riconosciuto.
- Chunk di circa 900 caratteri con 150 di sovrapposizione, tagliati su fine frase; un chunk non attraversa mai due sezioni (quindi nemmeno due direttive).

### Quattro gradini di miglioramento
Ogni gradino è stato misurato sull'indice e tenuto **solo** se non peggiorava top-1 e top-3 di `eval_queries` e non portava il margine sotto +0.05.

| | Baseline | Gradino 1 | Gradino 2 | Gradino 3 | Gradino 4 |
|---|---|---|---|---|---|
| Intervento | — | i blocchi di testo corti (celle di tabella) non vengono più scartati | tabelle riconosciute con `find_tables`: righe «colonna: valore» con titolo breve, sezione = tabella, sotto-intestazioni (es. maschi/femmine), tabelle con celle spezzate come testo lineare | nella direttiva 10 il sottocapitolo precede le sezioni generiche («Menopausa › Come comportarsi») | titoli divisi tra blocchi uniti, «de lla» → «della», lettera finale maiuscola, numerazione «2.le» → «2. Le», rimozione dei richiami `$` |
| Chunk | 1094 | 1103 | 1182 | 1182 | 1182 |
| `eval_queries` top-1 / top-3 / direttiva | 14 / 15 / 15 | 14 / 15 / 15 | 14 / 15 / 15 | 14 / 15 / 15 | **14 / 15 / 15** |
| `eval_extra` top-1 / top-3 | 4 / 6 | 3 / 6 | 5 / 7 | 5 / 7 | **5 / 7** |
| Margine `eval_queries` | +0.066 | +0.080 | +0.050 | +0.050 | **+0.050** |
| Margine con le fuori tema G | — | — | −0.037 | −0.037 | **−0.037** |

- Un primo tentativo del gradino 2 (didascalia lunga ripetuta su ogni riga, sezione ereditata, tabelle spezzate strutturate comunque) portava il margine a **+0.009** ed è stato scartato.
- Criterio per le tabelle spezzate: una tabella con almeno il **30% di righe frammento** (prima colonna vuota e nessun valore numerico) resta testo lineare: una riga strutturata sbagliata è peggio di un testo lineare.
- I gradini 3 e 4 non cambiano le misure (cambiano sezioni e titoli, non il testo su cui si calcolano gli embedding) ma correggono le citazioni.

### Valutazione con tre liste congelate
Le liste DEVONO essere congelate **prima** di vedere i risultati e non modificate dopo; le impronte SHA-256 sono in `rag/tests/liste-congelate.sha256`.

| Lista | Contenuto |
|---|---|
| `eval_queries.json` | 15 domande pertinenti con direttiva e pagine attese, 9 fuori tema (4 "vicine") |
| `eval_extra.json` | 8 domande pertinenti sui contenuti delle tabelle |
| `eval_fuori_tema_extra.json` | 8 fuori tema "vicine" (G01–G08), verificate sul PDF |

- Metriche: top-1 e top-3 corretti (direttiva e pagina attese), top-1 nella direttiva giusta, punteggio minimo delle pertinenti, massimo delle fuori tema, margine.
- Le pagine attese delle liste sono **numeri stampati**. Con il passaggio di `pagina` alla pagina del file PDF ([[contratto-risultati-ricerca]]) il codice di valutazione DEVE confrontare con il numero stampato (`pagina - 1`); le liste NON vanno modificate.
- Casi di prova dello strumento (`rag/tests/casi_rapporto.py`, 2026-11-26, soglia 0.607): **11 su 11 conformi**, tra cui quesiti sui documenti, quesiti senza evidenze (TC-04), filtro senza risultati, errori di parametri, di servizio e di configurazione (TC-05).

### Bug trovati durante la valutazione
1. **Ingestion idempotente che saltava le modifiche ai metadati**: con gli stessi id dei chunk ma sorgenti cambiate, l'indice risultava "già aggiornato". Corretto: un'impronta delle sorgenti diversa provoca sempre la ricostruzione; test di regressione.
2. **Normalizzazione dei titoli in parte mai eseguita** (un'istruzione finita dentro un commento): corretto nel gradino 4, con test.

## Limiti noti
- **Nessuna soglia separa pertinenti e fuori tema "vicine"**: con 0.607 passano G05 e G06 ([[adr-021-embedding-lm-studio-bge-m3]]). Il rifiuto delle domande fuori tema spetta anche al prompt dell'agente ([[contratto-risultati-ricerca]] § Obblighi del consumatore).
- Errori residui: **X03** (sale in una fetta di pane) e **X06** (porzione di burro) sono errori veri di retrieval; **P03** e **X02** sono limiti della lista di valutazione (il passaggio restituito risponde, ma non era tra le pagine attese).
- **Sei tabelle restano testo lineare**: 1.3, 2.3, 5.1, 5.2, prima pagina della 9.1, 11.2.
- Nella Tabella 9.2 ruotata alcune parole restano spezzate nelle celle («ciambell one»); nella 9.1 alcune intestazioni di colonna si ripetono.
- «Consumi fuori casa e prodotti trasformati» è un'etichetta del grafico della Figura 7.1 usata come sezione.
- Tutte le soglie e i margini sono misurati sulle stesse domande usate per sceglierli: su domande nuove gli errori sono possibili.
- Prima indicizzazione da 4 a 11 minuti (estrazione delle tabelle circa 3 minuti, poi embedding); gli avvii successivi con le stesse sorgenti la saltano in pochi secondi.

## Conseguenze
- Il rapporto di valutazione (CONS-04) riporta queste misure e questi limiti; i casi TC-01 e TC-04 vanno registrati anche nel sistema integrato, con l'agente.
- Cambiando chunking, modello o PDF, le misure DEVONO essere ripetute sulle stesse liste congelate.
