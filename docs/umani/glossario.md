---
tags: [glossario, umani, studio]
stato: bozza
aggiornato: 2026-11-24
---

# Glossario

Termini in ordine alfabetico. Ogni voce: cos'è, in una frase semplice, e dove lo usiamo.

**ADR (Architecture Decision Record)** — Una scheda che registra una decisione tecnica: contesto, scelta, alternative, conseguenze. Le nostre: [[adr-001-stack-applicazione]], [[adr-002-agente-http-stateless]], [[adr-003-catalogo-off-versionato]].

**Agente finto (mock)** — Un piccolo programma che imita l'agente vero rispondendo con eventi preparati, compresi errori e silenzi. Ci permette di sviluppare e testare l'app senza aspettare i compagni e senza LM Studio.

**Agente** — Un programma che usa un modello linguistico in un ciclo: il modello decide quale strumento usare, il codice lo esegue, il risultato torna al modello, finché non c'è la risposta. Vedi [[panoramica-progetto]].

**Async / Tokio** — In Rust, `async` permette di aspettare l'agente senza bloccare il server; Tokio è il "motore" che esegue questo codice asincrono. Axum lo usa sotto.

**Axum** — Libreria Rust per costruire server web (le rotte `/api/...`). La usiamo per il backend.

**Branch** — Una "linea di lavoro" parallela in Git. Ognuno lavora sul proprio (`feat/applicazione`, `feat/agente`, `feat/rag`) senza disturbare `main`.

**Checkpoint** — Una data di verifica: il 3 dicembre controlliamo che il backend Rust salvi e legga le conversazioni; se no, passiamo a Python/FastAPI.

**Chunk** — Un pezzetto di documento (qualche paragrafo). Le linee guida vengono tagliate in chunk per poterle cercare.

**Contratto** — Un documento che fissa come due componenti si parlano (indirizzi, campi JSON, eventi). Si cambia prima il contratto, poi il codice. I nostri: [[contratto-app-agente]], [[contratto-risultati-ricerca]].

**Contesto (finestra di contesto)** — Quanto testo il modello riesce a "tenere a mente" in una volta. Le chat lunghe possono superarlo.

**Database vettoriale** — Un database che cerca per **significato** invece che per parola esatta, confrontando embedding.

**Deterministico** — Dato lo stesso input, dà sempre lo stesso output. `verifica_allergeni` lo è: lo fa il codice, non il modello.

**Docker / Docker Compose** — Docker mette ogni programma in un "container" con tutto ciò che gli serve. Compose li avvia tutti insieme con `docker compose up`.

**Embedding** — Una lista di numeri che rappresenta il significato di un testo. Testi simili hanno embedding vicini.

**Endpoint compatibile OpenAI** — LM Studio "parla" come le API di OpenAI, così l'agente può usare librerie standard pur con un modello locale.

**LangGraph** — Libreria Python per costruire l'agente come un grafo di passi (chiama il modello → esegui lo strumento → ripeti). La usano i compagni.

**LM Studio** — Programma che esegue un modello linguistico sul tuo PC. Gira **fuori** da Docker; i container lo raggiungono a `host.docker.internal`.

**Markdown** — Testo con formattazione semplice (`**grassetto**`, elenchi, tabelle). Le risposte dell'agente sono in Markdown e la UI le mostra formattate.

**MCP (Model Context Protocol)** — Uno standard per esporre "strumenti" a un agente: nome, descrizione, parametri, risultato. Il server MCP è la cassetta degli attrezzi.

**Metadati** — Informazioni *sul* chunk (direttiva, sezione, pagina). Servono per filtrare e per citare le fonti.

**Monorepo** — Un solo repository Git con tutti i componenti del progetto. Il nostro: [[adr-007-monorepo]].

**Nutri-Score** — Etichetta da A (migliore) a E (peggiore) che riassume la qualità nutrizionale di un prodotto.

**ODbL** — La licenza dei dati di Open Food Facts: si possono usare e ridistribuire citando la fonte.

**Open Food Facts (OFF)** — Database aperto e gratuito di prodotti alimentari, compilato da volontari (per questo va raccomandato di controllare l'etichetta).

**Pull request (PR)** — La richiesta di unire il proprio branch in `main`, che gli altri possono rileggere prima di accettarla.

**RAG (Retrieval-Augmented Generation)** — Prima si **recuperano** i passaggi pertinenti dai documenti, poi il modello **genera** la risposta basandosi su quelli. Riduce le invenzioni.

**Rate limit** — Il numero massimo di richieste consentite in un intervallo di tempo (es. 10 al minuto per OFF).

**Reasoning effort (intensità del ragionamento)** — Quanto a lungo un modello "pensa" prima di rispondere (es. basso/medio/alto). Più alto = risposte più ponderate ma più lente. Lo sceglie l'utente se il modello lo supporta: [[adr-004-scelta-modello-dal-client]].

**Caricamento JIT (Just-In-Time)** — LM Studio carica un modello in memoria solo quando arriva la prima richiesta. Quella prima risposta può richiedere decine di secondi.

**React** — Libreria JavaScript per costruire interfacce a componenti. La usiamo per la pagina web.

**`Result` / `Option` (Rust)** — Tipi con cui Rust obbliga a gestire errori (`Result`) e valori mancanti (`Option`). Sono il motivo per cui Rust è "solido".

**Rust** — Linguaggio compilato, veloce e molto rigoroso: molti errori li trova il compilatore prima che il programma parta.

**SQLite** — Database SQL contenuto in un singolo file. Niente server.

**sqlx** — Libreria Rust per SQL che controlla le query già in compilazione.

**SSE (Server-Sent Events)** — Un modo per il server di mandare al browser tanti piccoli pezzi di risposta man mano che arrivano. Serve per lo streaming.

**Stateless** — Senza memoria tra una richiesta e l'altra. Il nostro agente è stateless: la memoria è nel nostro DB.

**Streaming** — Mostrare la risposta mentre viene generata, parola per parola, invece che tutta alla fine.

**Thinking** — Il "ragionamento" che alcuni modelli producono prima della risposta vera. Vogliamo mostrarlo in streaming.

**Token / token al secondo (tok/s)** — Il modello lavora a "pezzetti di parola" (token). I tok/s misurano quanto è veloce a generare.

**TTFT (Time To First Token)** — Quanto tempo passa dall'invio della domanda al primo token della risposta. Misura la "reattività".

**User-Agent** — Una stringa che dice al server chi sta facendo la richiesta. OFF la richiede personalizzata.

**Volume Docker** — Una cartella gestita da Docker che sopravvive al riavvio dei container. Ci teniamo il file SQLite.

**Test (TDD)** — Scriviamo prima il test che descrive cosa deve succedere, lo vediamo fallire, poi scriviamo il codice che lo fa passare. Così ogni comportamento importante è verificato in automatico.

**Wikilink** — In Obsidian, `[[nome-pagina]]` crea un collegamento tra note e le mostra nella Vista grafo.
