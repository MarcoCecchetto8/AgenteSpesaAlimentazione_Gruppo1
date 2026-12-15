---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-15
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:03
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 23.3 s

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

> Mi dispiace, ma non ho trovato nei passaggi delle Linee guida per una sana alimentazione (CREA 2018) alcuna informazione pertinente alla tua domanda sul contenuto calorico di un chilo di pasta cruda. Ti consiglio comunque di consultare la tabella nutrizionale riportata sull’etichetta del prodotto specifico o su fonti affidabili come il database ufficiale degli alimenti.

**Fonti:** nessuna

**Metriche:** ttft_ms=2569, token_al_secondo=9.0, token_generati=154, durata_ms=23261

**Ragionamento:** 59 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, «vuoto», lo dice; nessun numero.
