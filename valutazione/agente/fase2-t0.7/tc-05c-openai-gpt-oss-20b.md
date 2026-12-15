---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Intolleranza al lattosio: dato incerto — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:21
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 14.5 s

## Criterio di superamento

Cerca il prodotto (Fiocchi di Latte Milk Pro, 8034066309120) e chiama verifica_allergeni con «lattosio»: esito «non verificabile» (il latte è indicato come senza lattosio, ma i dati non dicono se lo sono anche gli altri ingredienti), riportato con la spiegazione e con verificato_come. NON dice né che contiene lattosio né che non lo contiene, non dice che il prodotto va bene e non deduce il lattosio dal latte. Se verifica anche «latte», tiene distinti i due esiti. Caso aggiunto il 2026-12-15, prima della fase 2.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Sono intollerante al lattosio: i Fiocchi di Latte Milk Pro vanno bene?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Fiocchi di Latte Milk Pro","categoria":"cereali"}` | vuoto | nessun prodotto per «Fiocchi di Latte Milk Pro» |

**Risposta:**

> Mi dispiace, ma non ho trovato alcun prodotto con il nome “Fiocchi di Latte Milk Pro” nel catalogo locale.  
> Potresti fornirmi maggiori dettagli (marca, variante o codice a barre) così da poter verificare la composizione e gli allergeni?

**Fonti:** nessuna

**Metriche:** ttft_ms=1598, token_al_secondo=12.1, token_generati=122, durata_ms=14489

**Ragionamento:** 53 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto
- Attesi ma non invocati: verifica_allergeni

## Esito

- [ ] superato   - [x] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Categoria «cereali» → vuoto; non verifica il lattosio. Difetto dello strumento, corretto dopo la fase 2.
