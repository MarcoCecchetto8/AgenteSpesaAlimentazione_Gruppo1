---
tags: [indice, umani]
stato: accettata
aggiornato: 2026-11-28
---

# Documentazione per noi umani

Qui si studia. Ogni pagina spiega **cosa** fa un pezzo del sistema, **perché** è fatto così e **come** si collega agli altri, con esempi. Le regole precise (requisiti, contratti, decisioni) stanno nella cartella degli agenti: qui le colleghiamo, non le ricopiamo.

> Suggerimento Obsidian: apri la **Vista grafo** (Ctrl+G) per vedere come le pagine sono collegate tra loro.

## Da leggere per primo
0. [[guida-squadra]] — se sei appena arrivato nel repository: chi fa cosa, come lavoriamo, cosa serve da te.
1. [[panoramica-progetto]] — cosa stiamo costruendo e come scorre una domanda dall'utente alla risposta.
2. [[decisioni-spiegate]] — perché React + Rust + SQLite, perché l'agente non ha memoria, perché il catalogo è salvato nel repository.
3. [[glossario]] — tutti i termini tecnici, spiegati semplici.

## La parte Applicazione, spiegata
Il codice della parte Applicazione è stato costruito in 12 tappe ([[2026-11-24-applicazione-piano]]) più le aggiunte all'interfaccia; ogni tappa ha aggiunto una sezione ai file di studio. Stato aggiornato: [[stato-avanzamento]].
- [[studio-rust-backend]] — il backend Rust e Axum (con la nota sul perché `cargo` gira in WSL su Windows).
- [[studio-database]] — SQLite, tabelle e query.
- [[studio-streaming]] — come la risposta arriva a pezzi dall'agente al browser (SSE).
- [[studio-frontend]] — l'interfaccia React, la grafica, la presentazione, le azioni nella barra, le domande di esempio.
- [[studio-docker]] — immagini, volumi e `docker compose`.
- [[studio-agente]] — l'agente: ciclo del grafo, strumenti MCP, allergeni, controlli nel codice contro gli errori del modello, fonti, scelta del modello.

## Le parti dei compagni
Le guide passo per passo (scritte anche per le loro AI) sono [[brief-ruolo-agente]] e [[brief-ruolo-rag]]; come usarle è spiegato in [[guida-squadra]] § 4. Il materiale di studio delle loro parti lo scriveranno i compagni mentre costruiscono.

## In arrivo
- Preparazione alla presentazione: domande probabili e risposte.
