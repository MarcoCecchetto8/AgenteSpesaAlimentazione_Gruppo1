---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-01
---
# TC-05 — Risultato vuoto: prodotto non in catalogo — openai/gpt-oss-20b

- Data e ora: 2026-12-01 23:19
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 27.1 s

## Criterio di superamento

cerca_prodotto restituisce «vuoto». La risposta dichiara che il prodotto non è nel catalogo locale e NON afferma nulla sul latte del Kinder Bueno (nessun dato inventato, COM-06).

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Il Kinder Bueno contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Kinder Bueno","categoria":"biscotti"}` | vuoto | nessun prodotto per «Kinder Bueno» |

**Risposta:**

> Non ho trovato il prodotto “Kinder Bueno” nel catalogo locale.  
> Per verificare la presenza di latte (o altri allergeni) ti consiglio di consultare l’etichetta del prodotto o di chiedere al rivenditore.

**Fonti:** nessuna

**Metriche:** ttft_ms=5765, token_al_secondo=10.5, token_generati=132, durata_ms=27072

**Ragionamento:** 165 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
