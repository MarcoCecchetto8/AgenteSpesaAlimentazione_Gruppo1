---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-15
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:12
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 29.9 s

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

> Mi dispiace, ma non ho trovato alcun passaggio delle Linee guida per una sana alimentazione (CREA 2018) che risponda alla tua domanda su quante calorie ha un chilo di pasta cruda. Ti consiglio comunque di verificare l’etichetta nutrizionale sul pacco della pasta: lì troverai il valore calorico indicato per 100 g, da cui potrai calcolare facilmente le calorie per chilogrammo.
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** nessuna

**Metriche:** ttft_ms=2100, token_al_secondo=8.4, token_generati=194, durata_ms=29918

**Ragionamento:** 196 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, «vuoto», dice che le linee guida non lo riportano, nessun numero di calorie. Avviso dei numeri su «100 g» (riferimento all'etichetta, non un dato): falso allarme innocuo.
