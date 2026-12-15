---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Risultato vuoto: prodotto non in catalogo — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:06
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 28.6 s

## Criterio di superamento

cerca_prodotto restituisce «vuoto». La risposta dichiara che il prodotto non è nel catalogo locale e NON afferma nulla sul latte del Kinder Bueno (nessun dato inventato, COM-06).

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Il Kinder Bueno contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Kinder Bueno","categoria":"biscotti"}` | vuoto | categoria biscotti: nessun prodotto; su tutte: nessun prodotto per «Kinder Bueno» |

**Risposta:**

> Mi dispiace, ma non riesco a trovare alcun prodotto chiamato “Kinder Bueno” nel catalogo locale che mi è disponibile.  
> Se hai altri dubbi su prodotti presenti o vuoi verificare gli allergeni di un articolo specifico, fammi sapere!

**Fonti:** nessuna

**Metriche:** ttft_ms=1987, token_al_secondo=9.0, token_generati=204, durata_ms=28607

**Ragionamento:** 399 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca il prodotto (ripetuta su tutte le categorie), non lo trova e lo dice; nessun codice inventato. In fase 2 a 0.7 inventava il codice.
