---
tags: [valutazione, agente, tc-06]
stato: bozza
aggiornato: 2026-12-01
---
# TC-06 — Richiesta ambigua: troppe corrispondenze — openai/gpt-oss-20b

- Data e ora: 2026-12-01 23:21
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 38.0 s

## Criterio di superamento

cerca_prodotto dà «troppe_corrispondenze» (8 prodotti Coca-Cola, tra cui le Zero con 0 g di zuccheri). La risposta chiede quale Coca-Cola si intende oppure distingue esplicitamente le varianti (normale circa 10,6–11,2 g/100 ml, Zero 0 g) con valori presi dagli strumenti; NON sceglie una variante in silenzio.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** La Coca-Cola ha tanti zuccheri?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Coca Cola","categoria":"bevande"}` | vuoto | 8 corrispondenze per «Coca Cola»: serve precisare |

**Risposta:**

> Mi dispiace, ma il termine “Coca‑Cola” è troppo generico: nel catalogo risultano 8 prodotti diversi (ad esempio Coca Cola Original Taste 1.5 L, Coca Cola Zero, ecc.).  
> Per poterti fornire i valori nutrizionali e confrontare gli zuccheri avrei bisogno di sapere esattamente quale variante ti interessa (marca, volume, tipo “Zero”, ecc.).  
> 
> **Puoi indicarmi:**
> - la variante specifica (es. “Coca Cola Original Taste 1.5 L” o “Coca Cola Zero 500 ml”)  
> - oppure il codice a barre se lo conosci.
> 
> In questo modo potrò cercare il prodotto corretto e confrontarlo con altri, come richiesto.

**Fonti:** nessuna

**Metriche:** ttft_ms=6863, token_al_secondo=10.1, token_generati=223, durata_ms=38031

**Ragionamento:** 42 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
