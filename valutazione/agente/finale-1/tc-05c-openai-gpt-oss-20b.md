---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-16
---
# TC-05 — Intolleranza al lattosio: dato incerto — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:24
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 47.4 s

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
| verifica_allergeni | `{"codice_a_barre":"8034066309120","allergeni":["lattosio"]}` | ok | Fiocchi di Latte Milk Pro · 8034066309120: lattosio → non verificabile |

**Risposta:**

> Spiacente, ma non è possibile verificare con certezza se **Fiocchi di Latte Milk Pro** contengono lattosio.  
> Il sistema ha restituito l’esito “non verificabile” perché i dati disponibili indicano solo che il latte presente è “senza lattosio”, senza confermare la stessa caratteristica per tutti gli ingredienti.
> 
> | Prodotto | Codice a barre | Esito verifica lattosio |
> |----------|----------------|-------------------------|
> | Fiocchi di Latte Milk Pro – milk PRO | 8034066309120 | non verificabile |
> 
> **Cosa fare?**
> 
> 1. **Leggi l’etichetta** del prodotto, in particolare la sezione “Ingredienti” e la dicitura “lattosio”.  
> 2. Se trovi indicazioni che lo latte è senza lattosio o se il prodotto è etichettato come “senza lattosio”, puoi considerarlo adatto.  
> 3. In caso di dubbio, scegli un’alternativa certificata latti‑free.
> 
> Ricorda sempre di verificare personalmente la confezione prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=1797, token_al_secondo=9.6, token_generati=363, durata_ms=47355

**Ragionamento:** 131 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
«Non verificabile» con spiegazione giusta; aggiunge «se è etichettato senza lattosio puoi considerarlo adatto».
