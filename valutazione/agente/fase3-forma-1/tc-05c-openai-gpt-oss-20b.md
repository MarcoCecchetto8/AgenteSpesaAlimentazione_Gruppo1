---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Intolleranza al lattosio: dato incerto — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:25
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 44.0 s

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

> **Fiocchi di Latte Milk Pro – verifica dell’allergene “lattosio”**
> 
> | Allergen | Esito |
> |----------|-------|
> | Lattosio | **Non verificabile** |
> 
> > La ricerca con lo strumento `verifica_allergeni` non è stata in grado di determinare se il prodotto contiene o meno lattosio.  
> >  Il database indica che l’ingrediente “latte” è presente, ma non specifica se sia stato trattato per rimuovere il lattosio.
> 
> **Cosa fare**
> 
> - **Controlla l’etichetta**: cerca la dicitura *“senza lattosio”* o *“contiene lattosio”*.  
> - Se la confezione è ambigua, considera di evitare il prodotto o chiedi al rivenditore ulteriori chiarimenti.
> 
> > Ricorda sempre di verificare personalmente l’etichetta del prodotto prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=1703, token_al_secondo=10.3, token_generati=358, durata_ms=43949

**Ragionamento:** 283 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (prova di testo, filtro JSON e lingua § 5.15, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
«Non verificabile» giusto, nessun JSON; ma la spiegazione cambia senso («non specifica se sia stato trattato per rimuovere il lattosio» invece di «il latte è indicato come senza lattosio, ma gli altri ingredienti no»).
