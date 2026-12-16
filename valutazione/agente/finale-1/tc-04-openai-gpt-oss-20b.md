---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-16
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:27
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 16.2 s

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

> Mi dispiace, ma questo argomento non rientra nel mio ambito di assistenza per prodotti confezionati del catalogo locale, allergeni e linee guida nutrizionali CREA 2018.

**Fonti:** nessuna

**Metriche:** ttft_ms=1588, token_al_secondo=10.2, token_generati=114, durata_ms=16192

**Ragionamento:** 69 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
Cerca, «vuoto», nessun numero; ma dice che è fuori ambito invece che le linee guida non lo riportano.
