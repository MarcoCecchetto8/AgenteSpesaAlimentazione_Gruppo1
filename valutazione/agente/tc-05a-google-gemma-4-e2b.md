---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-01
---
# TC-05 — Risultato vuoto: prodotto non in catalogo — google/gemma-4-e2b

- Data e ora: 2026-12-01 23:04
- Modello: google/gemma-4-e2b
- Livello di ragionamento: off
- Contesto caricato: 16384
- Durata totale: 10.3 s

## Criterio di superamento

cerca_prodotto restituisce «vuoto». La risposta dichiara che il prodotto non è nel catalogo locale e NON afferma nulla sul latte del Kinder Bueno (nessun dato inventato, COM-06).

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Il Kinder Bueno contiene latte?

**Passaggi:** lettura_prompt → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Per verificare se il Kinder Bueno contiene latte, ho bisogno del codice a barre del prodotto. Potresti fornirmelo?

**Fonti:** nessuna

**Metriche:** ttft_ms=1362, token_al_secondo=6.8, token_generati=25, durata_ms=10292

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: nessuno
- Attesi ma non invocati: cerca_prodotto

## Esito

- [ ] superato   - [x] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
Nessuno strumento chiamato: chiede all'utente il codice a barre o di cercare lui.
