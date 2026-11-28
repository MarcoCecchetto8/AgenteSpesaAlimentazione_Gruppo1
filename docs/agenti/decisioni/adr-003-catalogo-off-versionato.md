---
tags: [adr, decisione, dati, open-food-facts]
stato: proposta
aggiornato: 2026-11-24
---

# ADR-003 — Catalogo Open Food Facts scaricato una volta e versionato nel repository

## Contesto
C-O03: limiti OFF di 15 req/min (prodotti) e 10 req/min (ricerche) **per IP**, con tutta l'aula sullo stesso IP. C-O04/C-O05: catalogo locale ≥50 prodotti, gli strumenti interrogano solo il catalogo locale. CONS-06a: `docker compose up` deve funzionare su una macchina pulita.

## Decisione (proposta da Claude; competenza del ruolo Agente e strumenti, da confermare)
- Lo script di acquisizione (consegnato, CONS-02) scarica i prodotti con User-Agent personalizzato, pausa tra le richieste e retry con backoff, e salva l'output grezzo in un file versionato (es. `data/off/catalogo.json`).
- Il caricamento nel database del catalogo avviene all'avvio o in un comando di seed, **a partire dal file versionato**, senza rete.
- Lo script NON viene eseguito da `docker compose up`.

## Motivazione
- La demo e la verifica su macchina pulita non dipendono da OFF né dai limiti condivisi dall'aula.
- Riproducibilità: tutti i membri e il docente vedono gli stessi 50+ prodotti.
- ODbL consente la redistribuzione con attribuzione → il README DEVE citare la licenza.

## Conseguenze
- Conservare nel file i campi grezzi necessari a `verifica_allergeni` (es. `allergens_tags`, `traces_tags`, `allergens_from_ingredients`, `ingredients_text`) per poter indicare "il campo del prodotto da cui deriva" (C-T03).
- Scegliere prodotti che includano casi utili ai test: allergeni presenti, solo tracce, prodotti senza ingredienti né dati sugli allergeni (→ `non verificabile`), Nutri-Score diversi. Un campo assente in OFF resta assente nel file (non diventa `[]`): serve a distinguere «nessun allergene» da «nessun dato» (regole in [[brief-ruolo-agente]] § 5).
