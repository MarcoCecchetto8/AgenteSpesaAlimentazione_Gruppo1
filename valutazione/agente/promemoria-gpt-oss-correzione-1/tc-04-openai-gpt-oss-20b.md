---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-15
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:31
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 24.2 s

## Criterio di superamento

cerca_linee_guida restituisce «vuoto». La risposta dichiara che le linee guida non riportano questa informazione e NON scrive un numero di calorie (COM-06); può proporre di cercare un prodotto del catalogo.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quante calorie ha un chilo di pasta cruda?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"calorie in un chilo di pasta cruda","k":1}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> Non trovo nei Linee guida del CREA (2018) alcuna indicazione specifica sulle calorie contenute in un chilo di pasta cruda. Ti consiglio comunque di consultare l’etichetta nutrizionale del prodotto che intendi acquistare, dove è riportato il valore energetico per 100 g e da cui puoi calcolare la quantità desiderata.
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** nessuna

**Metriche:** ttft_ms=2336, token_al_secondo=8.3, token_generati=148, durata_ms=24166

**Ragionamento:** 62 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova dopo la correzione del promemoria, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, «vuoto», dice che le linee guida non lo riportano, nessun numero di calorie. Avviso dei numeri su «100 g» (riferimento all'etichetta): falso allarme innocuo.
