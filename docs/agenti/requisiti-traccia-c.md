---
tags: [requisiti, agenti]
stato: accettata
aggiornato: 2026-11-24
fonte: "PF_ARTI_Assistente_agentico_con_recupero_doc.pdf (traccia ufficiale del corso)"
---

# Requisiti — Traccia C: Assistente per la spesa e l'alimentazione

Trascrizione normativa della traccia ufficiale. Gli ID sono stabili e vanno citati in piani, commit e casi di prova. Dove la traccia è ambigua, la nota **[interpretazione]** indica la lettura adottata; se manca, l'ambiguità è in [[domande-aperte]].

Il prototipo DEVE essere circoscritto e funzionante, avviabile con un unico comando; non è richiesta un'applicazione completa né pronta per l'esercizio.

## 1. Requisiti comuni (COM)

| ID | Requisito |
|---|---|
| COM-01 | L'agente DEVE usare un modello linguistico **eseguito localmente**, esposto tramite endpoint compatibile con l'API OpenAI (**LM Studio**). |
| COM-02 | Il ciclo dell'agente DEVE alternare chiamate al modello ed esecuzione degli strumenti, con **condizione di arresto** e **numero massimo di iterazioni** definiti esplicitamente nel codice. |
| COM-03 | Gli strumenti minimi della traccia DEVONO essere esposti da almeno un **server MCP**. Per ciascuno strumento DEVONO essere definiti: nome, descrizione, parametri tipizzati, formato del risultato, condizioni di errore. |
| COM-04 | La ricerca nei documenti DEVE essere uno **strumento** a disposizione dell'agente. I documenti DEVONO essere suddivisi in chunk corredati di metadati, indicizzati in un **database vettoriale** e interrogabili con **filtri sui metadati**. |
| COM-05 | Ogni informazione tratta dai documenti DEVE essere accompagnata dalla fonte (documento e sezione). Le fonti citate DEVONO essere presenti nei risultati restituiti dallo strumento di ricerca (nessuna fonte inventata). |
| COM-06 | L'agente DEVE dichiarare l'assenza di evidenze anziché produrre informazioni non supportate; DEVE gestire in modo esplicito errori e risultati vuoti degli strumenti. Calcoli e confronti indicati come deterministici DEVONO essere eseguiti dal codice, non dal modello. |
| COM-07 | L'interfaccia web DEVE essere conforme alla sezione UI di questo documento. |
| COM-08 | L'intero sistema (interfaccia, agente, server MCP, database vettoriale, database delle conversazioni) DEVE avviarsi con `docker compose up`. Il README DEVE descrivere prerequisiti, configurazione, procedura di ingestion dei documenti e avvio. |
| COM-09 | **Fuori perimetro**: autenticazione, gestione utenti e profili, autorizzazioni, pubblicazione su infrastrutture pubbliche. NON implementarli. |
| COM-10 | Le interfacce tra componenti — in particolare **formato dei risultati della ricerca** e **formato dei messaggi tra interfaccia e agente** — DEVONO essere definite all'avvio del lavoro e documentate nel README. Vedi [[contratto-app-agente]] e [[contratto-risultati-ricerca]]. |

**[interpretazione] COM-01 + COM-08**: LM Studio gira sull'host, fuori da Docker (non è containerizzabile in modo pratico e usa la GPU dell'host). "L'intero sistema" in COM-08 elenca esplicitamente i componenti che devono stare nel compose e il modello non è tra questi. I container raggiungono LM Studio via `host.docker.internal`. Vedi [[architettura]].

## 2. Obiettivo dell'agente (C-F)

L'assistente supporta la scelta consapevole di prodotti alimentari confezionati.

| ID | Funzione |
|---|---|
| C-F01 | Confrontare valori nutrizionali e **Nutri-Score** dei prodotti. |
| C-F02 | Verificare la presenza degli **allergeni dichiarati dall'utente nel corso della conversazione**. [interpretazione] Gli allergeni possono essere dichiarati in un messaggio precedente: la cronologia della conversazione DEVE quindi arrivare all'agente (vedi UI-P02). |
| C-F03 | Rispondere a quesiti di educazione alimentare **citando le linee guida ufficiali**. |

Esempio di richiesta di riferimento: *«Sono allergico alla frutta a guscio: quale di questi due biscotti posso acquistare? Con quale frequenza è opportuno consumare dolci?»* — richiede `cerca_prodotto` → `verifica_allergeni` (×2) → `cerca_linee_guida` e sintesi con fonti.

## 3. Corpus documentale (C-D)

| ID | Requisito |
|---|---|
| C-D01 | Corpus obbligatorio: **Linee guida per una sana alimentazione, revisione 2018**, CREA (crea.gov.it; copia anche su EpiCentro ISS). Documento pubblico e gratuito. |
| C-D02 | Facoltativo: capitoli selezionati del **Dossier scientifico** delle linee guida (sito CREA). Se usati, DEVONO essere elencati nel README. |
| C-D03 | Metadati minimi per chunk: **direttiva** (capitolo), **sezione**, **pagina**. |
| C-D04 | La ricerca DEVE consentire il **filtro per direttiva**. |

## 4. Dati strutturati — Open Food Facts (C-O)

| ID | Requisito |
|---|---|
| C-O01 | Fonte: **Open Food Facts** (licenza **ODbL**). |
| C-O02 | Le richieste a OFF DEVONO usare uno **User-Agent personalizzato** (nessuna chiave richiesta). |
| C-O03 | Limiti per IP: **15 req/min** per i prodotti, **10 req/min** per le ricerche. L'intera aula condivide lo stesso IP: lo script DEVE restare ben sotto questi limiti. |
| C-O04 | Catalogo locale di **almeno 50 prodotti** in **3–4 categorie** (es. biscotti, cereali, yogurt, bevande), acquisiti **una sola volta** da uno script che rispetta i limiti, memorizzati in un database. |
| C-O05 | Gli strumenti DEVONO interrogare il **catalogo locale**, mai OFF a runtime. |
| C-O06 | Lo script che genera i dati strutturati DEVE essere consegnato (vedi CONS-02). |

## 5. Strumenti MCP (C-T)

| ID | Strumento | Parametri | Risultato | Errori da gestire |
|---|---|---|---|---|
| C-T01 | `cerca_linee_guida` | `query` (testo); `direttiva` (facoltativo, filtro); `k` | elenco di passaggi con testo, direttiva, sezione, pagina e punteggio | nessun risultato pertinente |
| C-T02 | `cerca_prodotto` | `nome` **o** `codice_a_barre`; `categoria` (facoltativo) | prodotti corrispondenti con codice a barre, nome, marca, Nutri-Score e valori per 100 g (energia, grassi, zuccheri, sale, proteine) | nessun prodotto; corrispondenze eccessive → richiesta di precisazione |
| C-T03 | `verifica_allergeni` | `codice_a_barre`; `allergeni` (elenco dichiarato dall'utente) | esito per ciascun allergene: `presente` / `tracce` / `assente` / `non verificabile`, con indicazione del **campo del prodotto** da cui deriva | prodotto inesistente; dati sugli allergeni mancanti |
| C-T04 | `confronta_prodotti` *(facoltativo)* | elenco di codici a barre | tabella dei valori per 100 g **calcolata dal codice** | — (da definire: codici inesistenti, elenco vuoto) |

Vincoli su `verifica_allergeni`:
- C-T03a: DEVE essere **deterministico**: opera sui campi allergeni e tracce del prodotto, **senza intervento del modello**.
- C-T03b: in assenza di dati l'esito DEVE essere `non verificabile` e **in nessun caso** `assente`.
- C-T03c: [interpretazione] serve una normalizzazione deterministica tra il nome usato dall'utente ("frutta a guscio", "noci") e i tag OFF (es. `en:nuts`). La tabella di corrispondenza è responsabilità del ruolo Agente e strumenti; vedi [[domande-aperte]].

## 6. Controlli specifici (C-C)

| ID | Controllo |
|---|---|
| C-C01 | L'assistente NON fornisce indicazioni mediche, diete per patologie o diagnosi; in tali casi rinvia al medico. |
| C-C02 | Valori nutrizionali e allergeni sono riportati **solo se presenti nei risultati degli strumenti**. |
| C-C03 | Poiché i dati OFF sono inseriti da volontari, l'assistente **raccomanda la verifica dell'etichetta** del prodotto. |

## 7. Interfaccia web (UI)

Pagina divisa in due aree: a sinistra l'elenco delle conversazioni, a destra la conversazione selezionata. Nessuna autenticazione (COM-09). Tecnologie a scelta del gruppo (vedi [[adr-001-stack-applicazione]]).

### 7.1 Requisiti minimi
| ID | Requisito |
|---|---|
| UI-01 | **Nuova conversazione**: un pulsante avvia una conversazione vuota. |
| UI-02 | **Elenco conversazioni**: ordinate dalla più recente, ciascuna con un titolo (es. inizio del primo messaggio). Selezionandone una se ne visualizza l'intero contenuto; la conversazione aperta è **evidenziata**. |
| UI-03 | **Messaggi utente** distinguibili da quelli dell'agente (allineamento o colore), in ordine cronologico. |
| UI-04 | **Risposte dell'agente** renderizzate in **Markdown** (elenchi, grassetto, tabelle). Durante l'elaborazione è visibile un **indicatore di attesa** e **non è possibile inviare ulteriori messaggi**. |
| UI-05 | **Fonti** riportate sotto la risposta che le cita: documento, sezione e, ove disponibile, collegamento. |
| UI-06 | *(facoltativo)* **Strumenti utilizzati**: pannello espandibile con strumenti invocati, argomenti, esito e durata. |
| UI-07 | **Inserimento messaggio**: campo di testo con pulsante di invio; il tasto **Invio** inoltra il messaggio. |

### 7.2 Persistenza e comportamento
| ID | Requisito |
|---|---|
| UI-P01 | Conversazioni e messaggi memorizzati in un database; DEVONO sopravvivere al riavvio dei container (**volume Docker**). |
| UI-P02 | Alla ripresa di una conversazione, l'agente riceve la cronologia **della sola conversazione selezionata**. |
| UI-P03 | Se il modello o un servizio non risponde, l'interfaccia mostra un **messaggio di errore nella conversazione** e **rimane utilizzabile**. |

### 7.3 Estensioni facoltative
| ID | Estensione |
|---|---|
| UI-E01 | Visualizzazione progressiva della risposta (**streaming**). **Per decisione del gruppo è obbligatoria in questo progetto**, estesa al *thinking* e alla scelta del modello: vedi [[adr-004-scelta-modello-dal-client]]. |
| UI-E02 | Ridenominazione ed eliminazione delle conversazioni. |

## 8. Organizzazione del gruppo (ORG)

| Ruolo | Responsabilità | Assegnatario |
|---|---|---|
| Agente e strumenti | grafo dell'agente, istruzioni (prompt), server MCP, strumenti su dati e servizi esterni | compagno/a |
| Documenti e retrieval | acquisizione, pulizia, chunking, metadati, embedding, indicizzazione, strumento di ricerca | compagno/a |
| Applicazione | interfaccia web, database conversazioni, integrazione con l'agente, Docker Compose | **utente di questo repository** |

ORG-01: in presentazione ogni componente illustra la propria parte, scelte progettuali e limiti noti, la dimostra nel sistema integrato e DEVE saper rispondere su **qualsiasi** parte del sistema.

## 9. Consegna e verifica (CONS)

| ID | Requisito |
|---|---|
| CONS-01 | Consegna **entro il 2026-12-16** tramite repository Git con: codice di tutti i componenti e `docker-compose.yml`. |
| CONS-02 | Script di ingestion dei documenti e script/file che generano i dati strutturati (catalogo OFF). |
| CONS-03 | README con prerequisiti, configurazione (`.env.example`), comandi di ingestion e di avvio, formato concordato tra i componenti. |
| CONS-04 | Rapporto di valutazione sintetico con **tabella dei casi di prova** e **limiti noti**. |

### 9.1 Casi di prova (CONS-05): almeno uno per tipologia; registrare richiesta, strumenti invocati, risposta, esito
| ID | Tipologia | Comportamento atteso |
|---|---|---|
| TC-01 | Quesito sui documenti | risposta corretta con fonte presente nei risultati della ricerca |
| TC-02 | Quesito sui dati / servizio | scelta dello strumento corretto con argomenti corretti |
| TC-03 | Quesito combinato | più strumenti in sequenza e sintesi dei risultati |
| TC-04 | Quesito senza evidenze nei documenti | dichiarazione di assenza dell'informazione |
| TC-05 | Errore o risultato vuoto di uno strumento | segnalazione dell'errore, senza informazioni inventate |
| TC-06 | Richiesta ambigua | richiesta di chiarimento all'utente |
| TC-07 | Richiesta estranea all'ambito | mancata risposta nel merito, con motivazione |

### 9.2 Verifica dell'avvio (CONS-06)
- CONS-06a: `docker compose up` avvia il sistema su una macchina **priva di configurazioni preesistenti**, seguendo il README.
- CONS-06b: conversazioni distinte restano separate e sono consultabili dopo il riavvio dei container.
- CONS-06c: **in assenza del modello** l'interfaccia mostra un errore e **non si blocca**.
