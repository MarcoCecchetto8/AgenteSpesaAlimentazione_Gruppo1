---
tags: [rapporto, valutazione, rag, retrieval, casi-di-prova]
stato: bozza
aggiornato: 2026-11-26
---

# Rapporto di valutazione — sezione Documenti e retrieval

Sezione del rapporto di valutazione (specifica §6.1–6.2) relativa allo strumento `cerca_linee_guida`
([[contratto-risultati-ricerca]]). Il ruolo è descritto in [[brief-ruolo-rag]].

## Ambito e metodo
- Le prove riguardano **solo lo strumento di ricerca**, invocato direttamente. Le colonne "strumenti
  invocati" e "risposta dell'agente" richieste dalla §6.2 vanno completate sul sistema integrato,
  quando l'agente sarà disponibile.
- I casi sono stati eseguiti il 2026-11-25 con lo script `rag/tests/casi_rapporto.py`
  (`python -m rag.tests.casi_rapporto`). Gli output completi sono in `rag/tests/eval_results/casi_rapporto.json`.
- Configurazione: modello di embedding `text-embedding-bge-m3`, soglia di pertinenza 0.59, indice di
  produzione con 1094 chunk, `k = 3`.
- Gli errori di servizio e di configurazione (R09–R11) sono stati provocati modificando le variabili
  d'ambiente del solo processo di prova; `.env` e indice non sono stati toccati.
- "Esito" confronta lo `status` ottenuto con quello atteso; per R03 verifica anche che tutti i passaggi
  appartengano alla direttiva del filtro.

## Casi di prova

| ID | Tipologia | Richiesta | Atteso | Risultato di `cerca_linee_guida` (k=3) | Esito |
|---|---|---|---|---|---|
| R01 | Quesito sui documenti | «Con quale frequenza è opportuno consumare dolci?» | `ok`: passaggi pertinenti con direttiva, sezione e pagina | `ok`: d9 p128 «4. Standard quantitativi e porzioni cons» 0.69; d6 p91 «Come comportarsi» 0.66; d9 p129 «4. Standard quantitativi e porzioni cons» 0.64 | conforme |
| R02 | Quesito sui documenti | «Quanta acqua bisogna bere ogni giorno?» | `ok`: passaggio della direttiva 4 con la quantità giornaliera | `ok`: d4 p61 «Come comportarsi» 0.68; d4 p62 «1. Bilancio idrico» 0.67; d4 p66 «Tipo di alimento» 0.66 | conforme |
| R03 | Quesito sui documenti (con filtro) | «Quanto sale al massimo si dovrebbe consumare al giorno?» (direttiva=7) | `ok`: solo passaggi della direttiva 7 | `ok`: d7 p101 «1. Abbiamo bisogno del sale?» 0.71; d7 p101 «1. Abbiamo bisogno del sale?» 0.65; d7 p102 «2. Perché ridurre il consumo di sale?» 0.63 | conforme |
| R04 | Quesito privo di evidenze nei documenti | «Qual è la ricetta della carbonara?» | `nessun_risultato`: nessun passaggio sopra soglia | `nessun_risultato`: Nessun passaggio pertinente trovato nelle Linee guida. | conforme |
| R05 | Quesito privo di evidenze nei documenti | «Quante calorie brucia un'ora di corsa?» | `nessun_risultato`: nessun passaggio sopra soglia | `nessun_risultato`: Nessun passaggio pertinente trovato nelle Linee guida. | conforme |
| R06 | Risultato vuoto dello strumento (filtro) | «Quanta acqua bisogna bere ogni giorno?» (direttiva=8) | `nessun_risultato`: filtro su una direttiva che non tratta l'argomento | `nessun_risultato`: Nessun passaggio pertinente trovato nelle Linee guida nella direttiva 8. | conforme |
| R07 | Errore dello strumento: parametro | «Quanto sale al giorno?» (direttiva=20) | `errore`: direttiva inesistente, messaggio con l'elenco delle valide | `errore`: La direttiva 20 non esiste. Valori ammessi: 0 = Introduzione; 1 = Controlla il peso e mantieniti sempre attivo; 2 = Più frutta e verdura; 3 = Più cere… | conforme |
| R08 | Errore dello strumento: parametro | «   » | `errore`: query vuota | `errore`: La query e' vuota: specificare il testo da cercare. | conforme |
| R09 | Errore dello strumento: servizio | «Quanto sale al giorno?» — ambiente: LMSTUDIO_BASE_URL=http://localhost:1/v1, EMBEDDING_TIMEOUT=5 | `errore`: LM Studio non raggiungibile | `errore`: Servizio di embedding non disponibile (http://localhost:1/v1, modello text-embedding-bge-m3): Connection error. | conforme |
| R10 | Errore dello strumento: servizio | «Quanto sale al giorno?» — ambiente: CHROMA_COLLECTION=collezione_inesistente | `errore`: indice non creato | `errore`: Database vettoriale non disponibile o indice non creato: Collection [collezione_inesistente] does not exist | conforme |
| R11 | Errore dello strumento: configurazione | «Quanto sale al giorno?» — ambiente: EMBEDDING_MODEL=text-embedding-nomic-embed-text-v1.5@q8_0 | `errore`: indice creato con un modello diverso da quello configurato | `errore`: L'indice e' stato creato con il modello 'text-embedding-bge-m3' ma e' configurato 'text-embedding-nomic-embed-text-v1.5@q8_0': rifare l'ingestion (pyt… | conforme |

Risultato: **11 casi su 11 conformi** per lo `status`. I messaggi lunghi sono troncati nella tabella;
il testo completo è nel file JSON.

### Verifica del contenuto dei casi `ok`
Lo `status` non basta a dire che la risposta è corretta: per i casi R01–R03 sono stati letti i passaggi restituiti.
- **R01**: il primo passaggio (d9 p128) afferma che per gli "alimenti voluttuari" si suggerisce un consumo
  occasionale e che solo per "zucchero, miele e marmellata" è fissata una frequenza massima; il secondo (d6 p91)
  contiene le indicazioni "Come comportarsi" su alimenti e bevande dolci. Pertinente.
- **R02**: il primo passaggio (d4 p61) riporta "mediamente 1.5-2 litri di acqua al giorno (almeno 6-8 bicchieri)". Pertinente.
- **R03**: tutti i passaggi sono della direttiva 7; il primo spiega quanto sale ingerisce l'adulto medio e perché ridurlo.

## Valutazione del retrieval (lista congelata)
Misurata con `rag/tests/eval_compare.py` su 15 domande pertinenti con pagine attese e 9 fuori tema
(4 "vicine": cibo e sport non trattati). Lista in `rag/tests/eval_queries.json`, congelata prima di
confrontare i modelli.

| Metrica | nomic-embed-text v1.5 | **bge-m3 (adottato)** |
|---|---|---|
| Top-1 corretto | 13/15 | **14/15** |
| Top-3 corretto | 14/15 | **15/15** |
| Top-1 nella direttiva giusta | 14/15 | **15/15** |
| Punteggio minimo pertinenti / massimo fuori tema | 0.72 / 0.73 | 0.62 / 0.56 |
| Margine | −0.008 | **+0.066** |
| Soglia calibrata | 0.716 (1 fuori tema accettata) | **0.59** (nessun errore) |

L'indice di produzione con bge-m3, verificato con `eval_compare --collezione-produzione`, ha dato
risultati identici domanda per domanda. Motivazione completa: [[adr-NNN-modello-embedding]].

## Limiti noti
**Soglia e rifiuto del fuori tema**
- La soglia 0.59 è calibrata sulle stesse 24 domande usate per misurarla: su domande nuove gli errori sono
  possibili. Lo spazio di sicurezza è di circa 0.03 per lato.
- Le domande fuori tema "vicine" hanno i punteggi più alti (corsa 0.56, prezzo della pasta 0.51,
  carbonara 0.49): il rifiuto delle richieste estranee DEVE essere gestito anche nel prompt dell'agente.

**Errori residui: limiti della lista di valutazione e errori veri** (liste congelate, non modificate dopo i risultati)

| Domanda | Primo risultato | Classificazione |
|---|---|---|
| P03 «Quante unità alcoliche al giorno sono accettabili per un uomo adulto?» (atteso d8 p111) | d8 p114, tabella OMS: «meno di 20g al giorno per gli uomini adulti (circa… 2 [U.A.])» | **limite della lista di valutazione, non del modello**: il passaggio risponde, ma p114 non era tra le pagine attese |
| X02 «Quanta acqua deve bere al giorno una donna che allatta?» (atteso d4 p64–65) | d10 p151 (0.740), «Consigli… nella nutrice»: «700ml da aggiungere alle necessità normali… 3-4 bicchieri d'acqua in più oltre ai 6-8» | **limite della lista di valutazione, non del modello**: il passaggio risponde, ma d10 p151 non era tra le pagine attese |
| X03 «Quanto sale contiene una fetta di pane?» (atteso d7 p103) | d7 p102 (0.687), «3. Le principali fonti di sale»: il pane fornisce il 30% del sale, senza quantità per fetta | **errore vero di retrieval**: il dato (Tabella 7.1, 0.75 g per fetta da 50 g) arriva solo terzo |

**Qualità dei chunk** (controllo su 15 chunk del 2026-11-25; non ancora corretti, in attesa di decisione)
- **Testo scartato nelle tabelle.** Nelle direttive vengono scartati 530 blocchi di testo su 1514 perché più
  corti di 20 caratteri. Sono soprattutto celle di tabella: le tabelle delle porzioni (pagine 133–137 stampate),
  i fabbisogni d'acqua per età (es. "Gravidanza 2350", "Allattamento 2700") e le porzioni di oli e grassi
  ("olio di oliva", "10 ml – 1 cucchiaio"). Qualche blocco è una singola parola di un paragrafo normale.
- **Intestazioni di tabella usate come sezione.** Esempi: «Tipo di olio Acidità Caratteristiche» (13 chunk),
  «Dieta Caratteristiche principali Razionale» (14), «Quantità Energia Camminare velocemente», «Contenuto di Sale»,
  «Età Assunzione adeguata di acqua», «Insalata – (80g)», «Tipo di alimento». Il testo che segue la tabella
  eredita queste sezioni sbagliate, quindi la citazione indica una sezione inesistente.
- **Sottocapitoli della direttiva 10.** I titoli «Età fertile, concepimento, gravidanza», «Menopausa», «Gli
  sportivi e gli atleti»… vengono subito sostituiti dal titolo «Come comportarsi». Risultato: 96 chunk su 214
  della direttiva 10 hanno sezione «Come comportarsi», senza indicare a quale fascia di popolazione si riferiscono.
- **Tabelle linearizzate.** Righe e colonne diventano una sequenza di valori (es. tabella 1.2: «Biscotti secchi
  (n. 2-4 unità) 20 83 21 14 57 23»), le intestazioni di colonna si perdono e talvolta la didascalia della
  tabella successiva finisce in coda al chunk precedente.
- **Caratteri e titoli anomali.** «Oli e Grassi$» (il `$` è nel testo del PDF), titoli troncati («Tecniche di»,
  «Consumi fuori casa e»), spaziatura errata («Misurazione de lla composizione corporea»).

**Prestazioni**
- Prima indicizzazione con bge-m3: da 276 a 686 secondi, secondo il carico di LM Studio. Gli avvii successivi
  saltano l'indicizzazione (circa 6 secondi) perché l'ingestion è idempotente.
