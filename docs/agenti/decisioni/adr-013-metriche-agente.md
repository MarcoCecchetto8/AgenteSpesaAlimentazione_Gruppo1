---
tags: [adr, decisione, agente, metriche, lm-studio]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-013 — Metriche misurate dall'agente; TTFT dalla prima chiamata a modello pronto

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

Risponde a **DA-16** in [[domande-aperte]].

## Contesto
L'app non misura nulla: mostra e salva i valori dell'evento `metrics` ([[contratto-app-agente]]). Un turno contiene più chiamate al modello intervallate dagli strumenti; il caricamento di un modello non in memoria richiede da 10 a 60 s su questo PC.

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- Le metriche le misura l'agente verso LM Studio (proposta della guida confermata).
- `ttft_ms`: dalla **prima chiamata a LM Studio con il modello già pronto** al primo pezzo (pensiero o testo). Il caricamento è escluso: è già visibile come passaggio «Caricamento modello» con la sua durata, e resta incluso in `durata_ms`.
- `token_generati`: somma di `usage.completion_tokens` di tutte le chiamate (in mancanza, pezzi ricevuti).
- `token_al_secondo`: token generati ÷ somma dei tempi di generazione delle chiamate (strumenti esclusi), una cifra decimale.
- `durata_ms`: intero turno. Nessuna metrica dopo un `error`.

## Alternativa scartata
TTFT dalla richiesta dell'app: mescola velocità del modello e stato della memoria di LM Studio; i confronti tra modelli nel rapporto dipenderebbero dall'ordine delle prove.

## Conseguenze
Il TTFT è confrontabile tra modelli e tra prove (DA-14, CONS-04). Dettagli: [[2026-11-30-agente-design]] § 13.
