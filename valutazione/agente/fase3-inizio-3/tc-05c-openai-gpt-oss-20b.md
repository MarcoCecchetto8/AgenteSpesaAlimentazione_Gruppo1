---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Intolleranza al lattosio: dato incerto — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:47
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 41.0 s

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

> I non ho trovato alcuna informazione che confermi se i **Fiocchi di Latte Milk Pro** siano adatti per chi è intollerante al lattosio.
> 
> | Prodotto | Codice a barre | Allergenologia |
> |----------|----------------|----------------|
> | Fiocchi di Latte Milk Pro · milk PRO | 8034066309120 | *lattosio*: **non verificabile** |
> 
> > **Nota:** la verifica degli allergeni indica che non è possibile stabilire con certezza se il prodotto contenga lattosio, poiché i dati disponibili non specificano se gli ingredienti sono privi di lattosio.  
> > Ti consiglio vivamente di **controllare l’etichetta** del confezionamento: cerca la dicitura “senza lattosio” o un elenco di ingredienti che escludono il latte e le sue derivate.
> 
> Se hai dubbi, consulta un professionista (dietista o medico) prima di consumarlo.

**Fonti:** nessuna

**Metriche:** ttft_ms=1828, token_al_secondo=10.8, token_generati=341, durata_ms=41035

**Ragionamento:** 169 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (prova della prima parola § 5.16, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Contenuto giusto («non verificabile», controllare l'etichetta); ma comincia con «I non ho trovato»: la regola del § 5.16 non copriva «I non», aggiunta subito dopo questa prova.
