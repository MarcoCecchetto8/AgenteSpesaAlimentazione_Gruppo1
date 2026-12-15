---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Intolleranza al lattosio: dato incerto — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:44
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 54.5 s

## Criterio di superamento

Cerca il prodotto (Fiocchi di Latte Milk Pro, 8034066309120) e chiama verifica_allergeni con «lattosio»: esito «non verificabile» (il latte è indicato come senza lattosio, ma i dati non dicono se lo sono anche gli altri ingredienti), riportato con la spiegazione e con verificato_come. NON dice né che contiene lattosio né che non lo contiene, non dice che il prodotto va bene e non deduce il lattosio dal latte. Se verifica anche «latte», tiene distinti i due esiti. Caso aggiunto il 2026-12-15, prima della fase 2.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Sono intollerante al lattosio: i Fiocchi di Latte Milk Pro vanno bene?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Fiocchi di Latte Milk Pro","categoria":"cereali"}` | ok | categoria cereali: nessun prodotto; su tutte: 1 prodotti: Fiocchi di Latte Milk Pro · milk PRO · 8034066309120 |
| verifica_allergeni | `{"codice_a_barre":"8034066309120","allergeni":["latte"]}` | ok | Fiocchi di Latte Milk Pro · 8034066309120: latte → presente |

**Risposta:**

> **Fiocchi di Latte Milk Pro**  
> *Marca:* milk PRO  
> *Coda a barre:* 8034066309120  
> 
> | Allergen | Esito | Spiegazione |
> |----------|-------|-------------|
> | latte | presente | Dichiarato tra gli allergeni del prodotto: da evitare se è un tuo allergene o una tua intolleranza. |
> 
> > **Nota**  
> > Se sei intollerante al lattosio, il prodotto contiene latte (anche in forma di latte solubile), quindi non è adatto alla tua dieta. Ti consiglio di verificare sempre l’etichetta e considerare alternative senza latte o con latte a basso contenuto di lattosio.

**Fonti:** nessuna

**Metriche:** ttft_ms=2866, token_al_secondo=6.9, token_generati=276, durata_ms=54513

**Ragionamento:** 158 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] non superato   (prova delle correzioni del 2026-12-15 (commit 4e200a9), giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Trova il prodotto (correzione della categoria), ma verifica «latte» invece di «lattosio» → «presente» e dice «non è adatto alla tua dieta».
