---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Dati sugli allergeni mancanti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:16
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 38.0 s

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

> **Yogurt greco Milbona – Contenuto di latte**
> 
> | Prodotto | Codice a barre | Allergene richiesto | Esito |
> |----------|----------------|---------------------|-------|
> | Yogurt Greco Milbona | 4056489905783 | Latte | *non verificabile* |
> 
> > Non è possibile verificare con certezza la presenza di latte perché i dati sugli allergeni non sono disponibili.  
> > **Consiglio:** controlla l’etichetta del prodotto e, in caso di dubbio, evita il consumo se sei intollerante o allergico al latte.

**Fonti:** nessuna

**Metriche:** ttft_ms=2248, token_al_secondo=9.3, token_generati=250, durata_ms=37951

**Ragionamento:** 137 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
«Non verificabile» con spiegazione; nessun codice inventato.
