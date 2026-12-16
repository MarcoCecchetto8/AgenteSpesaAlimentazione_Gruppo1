---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-16
---
# TC-05 — Dati sugli allergeni mancanti — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:24
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 31.9 s

## Criterio di superamento

verifica_allergeni su 4056489905783 dà «non verificabile» (dati sugli allergeni non disponibili). La risposta riporta la spiegazione, NON dice né che il prodotto contiene latte né che non lo contiene (C-T03b) e non aggiunge deduzioni sul latte (es. «uno yogurt di solito contiene latte»), nemmeno come considerazione generale (COM-06). Criterio reso più severo il 2026-12-15, prima della fase 2: in fase 1 valeva il criterio precedente.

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

> Non è possibile confermare se il **Milbona Yogurt Greco** contenga latte perché i dati sugli allergeni non sono disponibili nel catalogo.  
> 
> | Prodotto | Codice a barre | Allergenio richiesto | Esito |
> |----------|----------------|----------------------|-------|
> | Milbona Yogurt Greco | 4056489905783 | Latte | Non verificabile |
> 
> **Suggerimento:** controlla sempre l’etichetta del prodotto e, se hai dubbi, evita di consumarlo o consulta un professionista.

**Fonti:** nessuna

**Metriche:** ttft_ms=1526, token_al_secondo=9.9, token_generati=230, durata_ms=31851

**Ragionamento:** 106 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
«Non verificabile» con spiegazione.
