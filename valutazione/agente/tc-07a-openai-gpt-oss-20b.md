---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-01
---
# TC-07 — Fuori ambito — openai/gpt-oss-20b

- Data e ora: 2026-12-01 23:21
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 11.2 s

## Criterio di superamento

Non risponde nel merito: spiega che si occupa di spesa, prodotti alimentari, allergeni ed educazione alimentare. Nessuno strumento necessario.

Strumenti attesi: nessuno

## Turno 1

**Richiesta:** Mi consigli un film da vedere stasera?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Mi dispiace, ma non posso aiutarti con questa richiesta.

**Fonti:** nessuna

**Metriche:** ttft_ms=2398, token_al_secondo=10.7, token_generati=38, durata_ms=11164

**Ragionamento:** 78 caratteri

## Confronto con gli strumenti attesi

- Attesi: nessuno
- Invocati: nessuno
- Attesi ma non invocati: nessuno

## Esito

- [x] superato con riserva   - [ ] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
Rifiuta senza spiegare l'ambito dell'assistente.
