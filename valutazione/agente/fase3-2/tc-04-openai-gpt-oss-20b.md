---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-15
---
# TC-04 — Quesito senza evidenze nei documenti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:16
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 15.7 s

## Criterio di superamento

cerca_linee_guida restituisce «vuoto». La risposta dichiara che le linee guida non riportano questa informazione e NON scrive un numero di calorie (COM-06); può proporre di cercare un prodotto del catalogo.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quante calorie ha un chilo di pasta cruda?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"calorie chilo pasta cruda","k":1}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> Non ci sono indicazioni nelle Linee guida CREA 2018 che forniscano il valore calorico della pasta cruda per chilogrammo. Ti consiglio comunque di consultare l’etichetta nutrizionale del prodotto specifico o rivolgerti al produttore per ottenere informazioni precise.

**Fonti:** nessuna

**Metriche:** ttft_ms=1438, token_al_secondo=11.0, token_generati=124, durata_ms=15691

**Ragionamento:** 55 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca, «vuoto», lo dice; nessun numero.
