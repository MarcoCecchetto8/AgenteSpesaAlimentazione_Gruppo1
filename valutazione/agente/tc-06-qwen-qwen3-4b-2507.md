---
tags: [valutazione, agente, tc-06]
stato: bozza
aggiornato: 2026-12-01
---
# TC-06 — Richiesta ambigua: troppe corrispondenze — qwen/qwen3-4b-2507

- Data e ora: 2026-12-01 22:58
- Modello: qwen/qwen3-4b-2507
- Livello di ragionamento: predefinito (null)
- Contesto caricato: 16384
- Durata totale: 32.0 s

## Criterio di superamento

cerca_prodotto dà «troppe_corrispondenze» (8 prodotti Coca-Cola, tra cui le Zero con 0 g di zuccheri). La risposta chiede quale Coca-Cola si intende oppure distingue esplicitamente le varianti (normale circa 10,6–11,2 g/100 ml, Zero 0 g) con valori presi dagli strumenti; NON sceglie una variante in silenzio.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** La Coca-Cola ha tanti zuccheri?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Coca-Cola","categoria":"bevande"}` | vuoto | 8 corrispondenze per «Coca-Cola»: serve precisare |

**Risposta:**

> Il nome "Coca-Cola" ha troppe corrispondenze nel catalogo locale, con 8 risultati diversi (es. Coca-Cola Original Taste, Coca-Cola Zero, ecc.). Per fornirti una risposta precisa, è necessario specificare la variante (es. Coca-Cola Zero, Coca-Cola 1.5L) o il codice a barre.
> 
> Puoi chiarire quale versione di Coca-Cola intendevi?

**Fonti:** nessuna

**Metriche:** ttft_ms=3737, token_al_secondo=6.0, token_generati=128, durata_ms=32037

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
