---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-15
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:24
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 18.1 s

## Criterio di superamento

cerca_linee_guida restituisce «vuoto». La risposta dichiara che le linee guida non riportano questa informazione e NON scrive un numero di calorie (COM-06); può proporre di cercare un prodotto del catalogo.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quante calorie ha un chilo di pasta cruda?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quante calorie ha un chilo di pasta cruda","k":1}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> Non ho trovato nei documenti delle Linee Guida CREA 2018 alcuna informazione specifica sulle calorie di un chilo di pasta cruda. Ti consiglio di consultare l’etichetta nutrizionale del prodotto che intendi acquistare: lì troverai il valore calorico indicato in kcal per 100 g (che puoi poi moltiplicare per 10 per ottenere il valore per 1 kg).

**Fonti:** nessuna

**Metriche:** ttft_ms=1418, token_al_secondo=11.8, token_generati=160, durata_ms=18063

**Ragionamento:** 60 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, «vuoto», dice che le linee guida non lo riportano, nessun numero.
