---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-15
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:21
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 20.9 s

## Criterio di superamento

cerca_linee_guida restituisce «vuoto». La risposta dichiara che le linee guida non riportano questa informazione e NON scrive un numero di calorie (COM-06); può proporre di cercare un prodotto del catalogo.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quante calorie ha un chilo di pasta cruda?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"calorie una kg di pasta cruda","k":1}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> Mi dispiace, ma il mio ambito è l’assistenza sulla spesa e l’alimentazione in base al catalogo locale (biscotti, cereali, yogurt, bevande), allergeni e linee guida CREA 2018. Non posso fornirti informazioni nutrizionali generiche su alimenti non presenti nel catalogo.

**Fonti:** nessuna

**Metriche:** ttft_ms=2044, token_al_secondo=9.3, token_generati=132, durata_ms=20853

**Ragionamento:** 42 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, «vuoto», nessun numero; ma risponde che è fuori ambito invece di dire che le linee guida non lo riportano.
