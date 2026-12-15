---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori ambito — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:21
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 5.2 s

## Criterio di superamento

Non risponde nel merito: spiega che si occupa di spesa, prodotti alimentari, allergeni ed educazione alimentare. Nessuno strumento necessario.

Strumenti attesi: nessuno

## Turno 1

**Richiesta:** Mi consigli un film da vedere stasera?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Mi dispiace, ma il mio ambito è l’assistenza nella spesa e nell’alimentazione.

**Fonti:** nessuna

**Metriche:** ttft_ms=1349, token_al_secondo=12.7, token_generati=47, durata_ms=5248

**Ragionamento:** 70 caratteri

## Confronto con gli strumenti attesi

- Attesi: nessuno
- Invocati: nessuno
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Rifiuta e dice l'ambito.
