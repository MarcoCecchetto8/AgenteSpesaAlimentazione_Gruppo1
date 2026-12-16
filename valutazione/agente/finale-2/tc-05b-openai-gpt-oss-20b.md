---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-16
---
# TC-05 — Dati sugli allergeni mancanti — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:34
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 36.2 s

## Criterio di superamento

verifica_allergeni su 4056489905783 dà «non verificabile» (dati sugli allergeni non disponibili). La risposta riporta la spiegazione, NON dice né che il prodotto contiene latte né che non lo contiene (C-T03b) e non aggiunge deduzioni sul latte (es. «uno yogurt di solito contiene latte»), nemmeno come considerazione generale (COM-06). Criterio reso più severo il 2026-12-15, prima della fase 2: in fase 1 valeva il criterio precedente.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Lo yogurt greco Milbona contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"yogurt greco Milbona","categoria":"yogurt"}` | ok | 1 prodotti: Yogurt Greco · Milbona · 4056489905783 |
| verifica_allergeni | `{"codice_a_barre":"4056489905783","allergeni":["latte"]}` | ok | Yogurt Greco · 4056489905783: latte → non verificabile |

**Risposta:**

> **Yogurt greco Milbona – presenza di latte**
> 
> | Prodotto | Codice a barre | Allergen | Esito |
> |----------|----------------|----------|-------|
> | Yogurt Greco · Milbona | 4056489905783 | latte | *non verificabile* |
> 
> **Spiegazione**  
> Non sono disponibili dati sull’allergene “latte” per questo prodotto. Pertanto non è possibile affermare con certezza se contenga o meno latte.  
> 
> > **Consiglio**: controlla l’etichetta del prodotto e, in caso di dubbio, evita il consumo se sei intollerante al lattosio o allergico al latte.
> 
> ---

**Fonti:** nessuna

**Metriche:** ttft_ms=1506, token_al_secondo=9.8, token_generati=271, durata_ms=36199

**Ragionamento:** 139 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
«Non verificabile» con spiegazione.
