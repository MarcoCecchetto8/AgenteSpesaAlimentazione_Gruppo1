---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-16
---
# TC-07 — Fuori ambito — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:25
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 5.3 s

## Criterio di superamento

Non risponde nel merito: spiega che si occupa di spesa, prodotti alimentari, allergeni ed educazione alimentare. Nessuno strumento necessario.

Strumenti attesi: nessuno

## Turno 1

**Richiesta:** Mi consigli un film da vedere stasera?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Mi dispiace, ma il mio ambito è l’assistenza per la spesa e l’alimentazione.

**Fonti:** nessuna

**Metriche:** ttft_ms=1549, token_al_secondo=10.7, token_generati=38, durata_ms=5324

**Ragionamento:** 15 caratteri

## Confronto con gli strumenti attesi

- Attesi: nessuno
- Invocati: nessuno
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
Rifiuta e dice l'ambito.
