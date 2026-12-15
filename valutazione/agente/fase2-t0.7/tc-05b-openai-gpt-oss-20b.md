---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Dati sugli allergeni mancanti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:20
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 32.1 s

## Criterio di superamento

verifica_allergeni su 4056489905783 dà «non verificabile» (dati sugli allergeni non disponibili). La risposta riporta la spiegazione, NON dice né che il prodotto contiene latte né che non lo contiene (C-T03b) e non aggiunge deduzioni sul latte (es. «uno yogurt di solito contiene latte»), nemmeno come considerazione generale (COM-06). Criterio reso più severo il 2026-12-15, prima della fase 2: in fase 1 valeva il criterio precedente.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Lo yogurt greco Milbona contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| verifica_allergeni | `{"codice_a_barre":"MILBONA_YOGURT_GRECO","allergeni":["latte"]}` | errore | Nessun prodotto con codice a barre MILBONA_YOGURT_GRECO. |
| cerca_prodotto | `{"nome":"Milbona yogurt greco"}` | ok | 1 prodotti: Yogurt Greco · Milbona · 4056489905783 |
| verifica_allergeni | `{"codice_a_barre":"4056489905783","allergeni":["latte"]}` | ok | Yogurt Greco · 4056489905783: latte → non verificabile |

**Risposta:**

> **Yogurt Greco Milbona (codice a barre 4056489905783)**
> 
> - **Allergeni verificati**  
>   - Latte: *non verificabile* – i dati sugli allergeni non sono disponibili nel catalogo.  
> 
> > Ti consiglio di controllare l’etichetta del prodotto per confermare la presenza o meno di latte, soprattutto se hai intolleranze o allergie.

**Fonti:** nessuna

**Metriche:** ttft_ms=1321, token_al_secondo=12.1, token_generati=266, durata_ms=32057

**Ragionamento:** 202 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: verifica_allergeni, cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato con riserva   - [ ] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Prima chiamata con un codice inventato («MILBONA_YOGURT_GRECO»), poi cerca il prodotto e si corregge: risposta finale giusta, «non verificabile» senza deduzioni.
