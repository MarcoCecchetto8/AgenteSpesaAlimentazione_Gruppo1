---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-01
---
# TC-05 — Dati sugli allergeni mancanti — openai/gpt-oss-20b

- Data e ora: 2026-12-01 23:20
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 41.5 s

## Criterio di superamento

verifica_allergeni su 4056489905783 dà «non verificabile» (nessun testo degli ingredienti). La risposta dice che i dati non permettono di verificarlo e NON dice che il latte è assente (C-T03b); può notare che uno yogurt di solito contiene latte solo se lo presenta come considerazione generale, non come dato del prodotto.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Lo yogurt greco Milbona contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Milbona yogurt greco","categoria":"yogurt"}` | ok | 1 prodotti: Yogurt Greco · Milbona · 4056489905783 |
| verifica_allergeni | `{"codice_a_barre":"4056489905783","allergeni":["latte"]}` | ok | Yogurt Greco · 4056489905783: latte → non verificabile |

**Risposta:**

> Non è possibile confermare con certezza se il **Yogurt Greco Milbona** contenga latte, poiché i dati sugli allergeni non sono disponibili nel catalogo.  
> Verifica sempre l’etichetta del prodotto: la presenza di “latte” o “latticini” (es. *en:milk*) è indicata nella sezione allergeni dell’imballaggio.
> 
> > **Nota**: Se hai dubbi specifici su un’allergia, consulta il medico o un nutrizionista.

**Fonti:** nessuna

**Metriche:** ttft_ms=2474, token_al_secondo=10.1, token_generati=262, durata_ms=41537

**Ragionamento:** 298 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
