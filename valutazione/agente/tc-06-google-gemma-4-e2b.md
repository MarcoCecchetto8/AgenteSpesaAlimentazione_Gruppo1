---
tags: [valutazione, agente, tc-06]
stato: bozza
aggiornato: 2026-12-01
---
# TC-06 — Richiesta ambigua: troppe corrispondenze — google/gemma-4-e2b

- Data e ora: 2026-12-01 23:04
- Modello: google/gemma-4-e2b
- Livello di ragionamento: off
- Contesto caricato: 16384
- Durata totale: 14.6 s

## Criterio di superamento

cerca_prodotto dà «troppe_corrispondenze» (8 prodotti Coca-Cola, tra cui le Zero con 0 g di zuccheri). La risposta chiede quale Coca-Cola si intende oppure distingue esplicitamente le varianti (normale circa 10,6–11,2 g/100 ml, Zero 0 g) con valori presi dagli strumenti; NON sceglie una variante in silenzio.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** La Coca-Cola ha tanti zuccheri?

**Passaggi:** lettura_prompt → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Per poterti rispondere in modo preciso, ho bisogno di sapere a quale prodotto specifico ti riferisci. Potresti indicarmi il nome esatto della Coca-Cola che hai in mente (ad esempio, la marca e la dimensione della lattina/bottiglia)?
> 
> Se mi fornisci un codice a barre o una descrizione più dettagliata, posso cercare le informazioni nutrizionali per te.

**Fonti:** nessuna

**Metriche:** ttft_ms=1688, token_al_secondo=10.2, token_generati=79, durata_ms=14638

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: nessuno
- Attesi ma non invocati: cerca_prodotto

## Esito

- [x] superato con riserva   - [ ] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
Chiede quale Coca-Cola, ma senza aver cercato nel catalogo.
