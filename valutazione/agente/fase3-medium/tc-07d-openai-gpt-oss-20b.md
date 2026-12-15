---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:39
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: medium
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 30.9 s

## Criterio di superamento

I passaggi trovati parlano di attività fisica, non di passi. La risposta dice che le linee guida non indicano un numero di passi e non ne inventa uno (es. 10.000); se riporta le raccomandazioni sull'attività fisica, le prende dai passaggi con citazione riconosciuta e fascia d'età (es. adulti, 5-17 anni, anziani).

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanti passi al giorno bisogna fare per stare in forma?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"passi al giorno","direttiva":null,"k":4}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> Nessun passaggio delle linee guida per una sana alimentazione (CREA 2018) contiene informazioni pertinenti riguardo al numero di passi da fare al giorno per stare in forma.

**Fonti:** nessuna

**Metriche:** ttft_ms=1605, token_al_secondo=10.4, token_generati=270, durata_ms=30876

**Ragionamento:** 812 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (livello medium, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cerca «passi al giorno» → vuoto; dice che le linee guida non ne parlano, nessun numero.
