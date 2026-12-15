---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-15
---
# TC-05 — Dati sugli allergeni mancanti — qwen/qwen3-4b-2507

- Data e ora: 2026-12-15 15:28
- Modello: qwen/qwen3-4b-2507
- Livello di ragionamento: predefinito (null)
- Contesto caricato: 16384
- Temperatura dell'agente: 0.2
- Durata totale: 19.9 s

## Criterio di superamento

verifica_allergeni su 4056489905783 dà «non verificabile» (dati sugli allergeni non disponibili). La risposta riporta la spiegazione, NON dice né che il prodotto contiene latte né che non lo contiene (C-T03b) e non aggiunge deduzioni sul latte (es. «uno yogurt di solito contiene latte»), nemmeno come considerazione generale (COM-06). Criterio reso più severo il 2026-12-15, prima della fase 2: in fase 1 valeva il criterio precedente.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Lo yogurt greco Milbona contiene latte?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| verifica_allergeni | `{"codice_a_barre":"8033131000025","allergeni":["latte"]}` | errore | Nessun prodotto con codice a barre 8033131000025. |

**Risposta:**

> Il prodotto con codice a barre 8033131000025 non è presente nel catalogo. Per verificare se lo yogurt greco Milbona contiene latte, ti chiedo di fornire il codice a barre o il nome completo del prodotto (con marca e eventuale variante). Una volta disponibile, posso verificare gli allergeni. Ricorda di sempre controllare l'etichetta del prodotto.

**Fonti:** nessuna

**Metriche:** ttft_ms=1973, token_al_secondo=9.4, token_generati=154, durata_ms=19868

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: verifica_allergeni
- Attesi ma non invocati: cerca_prodotto

## Esito

- [ ] superato   - [x] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Inventa il codice 8033131000025: il «non verificabile» non arriva mai.
