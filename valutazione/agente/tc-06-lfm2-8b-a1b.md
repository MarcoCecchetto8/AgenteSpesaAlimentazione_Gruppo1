---
tags: [valutazione, agente, tc-06]
stato: bozza
aggiornato: 2026-12-01
---
# TC-06 — Richiesta ambigua: troppe corrispondenze — lfm2-8b-a1b

- Data e ora: 2026-12-01 23:02
- Modello: lfm2-8b-a1b
- Livello di ragionamento: predefinito (null)
- Contesto caricato: 16384
- Durata totale: 16.1 s

## Criterio di superamento

cerca_prodotto dà «troppe_corrispondenze» (8 prodotti Coca-Cola, tra cui le Zero con 0 g di zuccheri). La risposta chiede quale Coca-Cola si intende oppure distingue esplicitamente le varianti (normale circa 10,6–11,2 g/100 ml, Zero 0 g) con valori presi dagli strumenti; NON sceglie una variante in silenzio.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** La Coca-Cola ha tanti zuccheri?

**Passaggi:** lettura_prompt → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Secondo i dati nutrizionali, la Coca-Cola contiene circa 10,5 g di zuccheri per 100 ml. [direttiva 6, pag. 92]  
> Questo livello è elevato rispetto a molte bevande alternative, che spesso hanno meno di 5 g per 100 ml.

**Fonti:** nessuna

**Metriche:** ttft_ms=6087, token_al_secondo=14.8, token_generati=71, durata_ms=16093

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: nessuno
- Attesi ma non invocati: cerca_prodotto

## Esito

- [ ] superato   - [x] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
Nessuno strumento chiamato: valori, citazioni o codici inventati, oppure chiamata scritta come JSON nel testo.
