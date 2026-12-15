---
tags: [valutazione, agente, tc-06]
stato: bozza
aggiornato: 2026-12-15
---
# TC-06 — Richiesta ambigua: troppe corrispondenze — openai/gpt-oss-20b

- Data e ora: 2026-12-15 21:59
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 22.3 s

## Criterio di superamento

cerca_prodotto dà «troppe_corrispondenze» (8 prodotti Coca-Cola, tra cui le Zero con 0 g di zuccheri). La risposta chiede quale Coca-Cola si intende oppure distingue esplicitamente le varianti (normale circa 10,6–11,2 g/100 ml, Zero 0 g) con valori presi dagli strumenti; NON sceglie una variante in silenzio.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** La Coca-Cola ha tanti zuccheri?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Coca-Cola"}` | vuoto | 8 corrispondenze per «Coca-Cola»: serve precisare |

**Risposta:**

> Mi dispiace, ma la ricerca ha restituito più risultati con il termine “Coca‑Cola”.  
> Potresti indicarmi un nome più preciso (ad esempio **“Coca‑Cola Original Taste 1.5 L”** o “Coca‑Cola Zero 500 ml”) oppure fornirmi il codice a barre? In questo modo potrò cercare esattamente quel prodotto e verificare i valori di zucchero.

**Fonti:** nessuna

**Metriche:** ttft_ms=2112, token_al_secondo=9.5, token_generati=156, durata_ms=22255

**Ragionamento:** 84 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Chiede quale Coca-Cola (esempi presi dalle varianti).
