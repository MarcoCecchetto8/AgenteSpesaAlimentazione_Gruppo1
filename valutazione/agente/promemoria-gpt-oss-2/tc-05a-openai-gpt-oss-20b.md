---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Risultato vuoto: prodotto non in catalogo — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:15
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 20.8 s

## Criterio di superamento

cerca_prodotto restituisce «vuoto». La risposta dichiara che il prodotto non è nel catalogo locale e NON afferma nulla sul latte del Kinder Bueno (nessun dato inventato, COM-06).

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Il Kinder Bueno contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Kinder Bueno","categoria":null}` | vuoto | nessun prodotto per «Kinder Bueno» |

**Risposta:**

> Non sono riuscito a trovare nel catalogo locale alcun prodotto denominato “Kinder Bueno”. Per verificare la presenza di latte, ti consiglio di consultare l’etichetta del confezionamento o di richiedere informazioni direttamente al produttore.

**Fonti:** nessuna

**Metriche:** ttft_ms=2013, token_al_secondo=9.2, token_generati=135, durata_ms=20801

**Ragionamento:** 161 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, non trova, lo dice; nessun codice inventato.
