---
tags: [indice, umani]
stato: accettata
aggiornato: 2026-11-24
---

# Documentazione per noi umani

Qui si studia. Ogni pagina spiega **cosa** fa un pezzo del sistema, **perché** è fatto così e **come** si collega agli altri, con esempi. Le regole precise (requisiti, contratti, decisioni) stanno nella cartella degli agenti: qui le colleghiamo, non le ricopiamo.

> Suggerimento Obsidian: apri la **Vista grafo** (Ctrl+G) per vedere come le pagine sono collegate tra loro.

## Da leggere per primo
0. [[guida-squadra]] — se sei appena arrivato nel repository: chi fa cosa, come lavoriamo, cosa serve da te.
1. [[panoramica-progetto]] — cosa stiamo costruendo e come scorre una domanda dall'utente alla risposta.
2. [[decisioni-spiegate]] — perché React + Rust + SQLite, perché l'agente non ha memoria, perché il catalogo è salvato nel repository.
3. [[glossario]] — tutti i termini tecnici, spiegati semplici.

## Il nostro piano di lavoro, spiegato
Il codice della parte Applicazione viene costruito in 12 tappe ([[2026-11-24-applicazione-piano]]). Ogni tappa parte dai test, viene rivista da un revisore e aggiunge una sezione ai file di studio qui sotto. Primo traguardo: tappa 3 entro il 3 dicembre (checkpoint). Stato aggiornato: [[stato-avanzamento]].

## In arrivo (scritti durante il codice)
- [[studio-rust-backend]] (tappe 1 e 3; tappa 1 già scritta, con la nota sul perché `cargo` gira in WSL su Windows), [[studio-database]] (tappa 2, già scritta), [[studio-streaming]] (tappe 4–7; tappa 4 già scritta), [[studio-frontend]] (tappe 8–10; tappa 8 già scritta), [[studio-docker]] (tappa 11, già scritta).
- Preparazione alla presentazione: domande probabili e risposte.
