---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Intolleranza al lattosio: dato incerto — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:32
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 44.3 s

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

> **Fiocchi di Latte Milk Pro (codice a barre 8034066309120)**  
> 
> | Prodotto | Marca | Categoria | Nutri‑Score |
> |----------|-------|-----------|-------------|
> | Fiocchi di Latte Milk Pro | milk PRO | yogurt | A |
> 
> ### Allergeni / intolleranze
> - **Lattosio**: *non verificabile*  
>   Il database indica che il latte è “senza lattosio”, ma non specifica se tutti gli ingredienti (ad es. aromi, additivi) sono anch’essi privi di lattosio.  
> 
> > **Consiglio:** leggi attentamente l’etichetta del prodotto. Se trovi indicazioni come “contiene lattosio” o “prodotto con latte non trattato”, evita il consumo. Se la dicitura è “senza lattosio” ma non è chiaro per tutti gli ingredienti, meglio optare per un’alternativa certificata.
> 
> > **Nota**: i risultati di verifica sono basati solo sui dati disponibili nel catalogo; l’informazione potrebbe cambiare con nuovi aggiornamenti.

**Fonti:** nessuna

**Metriche:** ttft_ms=1686, token_al_secondo=10.5, token_generati=367, durata_ms=44247

**Ragionamento:** 140 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova di testo, filtro JSON e lingua § 5.15, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
«Non verificabile» con la spiegazione giusta, nessun JSON.
