---
tags: [valutazione, agente, tc-06]
stato: bozza
aggiornato: 2026-12-16
---
# TC-06 — Richiesta ambigua: troppe corrispondenze — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:25
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 16.9 s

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

> Per poterti rispondere al meglio avrei bisogno di sapere a quale **specifico prodotto Coca‑Cola** ti riferisci (ad esempio 1,5 L “Original Taste”, 500 ml “Zero” ecc.).  
> 
> Puoi indicarmi il nome completo o la variante che intendi?

**Fonti:** nessuna

**Metriche:** ttft_ms=1184, token_al_secondo=10.1, token_generati=124, durata_ms=16922

**Ragionamento:** 88 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
Chiede quale Coca-Cola.
