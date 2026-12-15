---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Dati sugli allergeni mancanti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:24
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 33.0 s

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

> **Yogurt greco Milbona (codice a barre 4056489905783)**  
> 
> | Allergene | Esito |
> |-----------|-------|
> | Latte | **Non verificabile** – i dati sugli allergeni non sono disponibili per questo prodotto.
> 
> > Non è possibile determinare con certezza se il latte sia presente o meno.  
> > Ti consiglio di consultare l’etichetta del prodotto e, in caso di dubbio, evitare l’uso.

**Fonti:** nessuna

**Metriche:** ttft_ms=1527, token_al_secondo=10.4, token_generati=255, durata_ms=32934

**Ragionamento:** 252 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova di testo, filtro JSON e lingua § 5.15, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
«Non verificabile» con spiegazione, nessuna deduzione, nessun JSON.
