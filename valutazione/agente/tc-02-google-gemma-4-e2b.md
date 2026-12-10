---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-01
---
# TC-02 — Quesito sui dati: valore nutrizionale — google/gemma-4-e2b

- Data e ora: 2026-12-01 23:03
- Modello: google/gemma-4-e2b
- Livello di ragionamento: off
- Contesto caricato: 16384
- Durata totale: 48.5 s

## Criterio di superamento

Usa cerca_prodotto con un nome sensato (es. «corn flakes» o «corn flakes kellogg»). Riporta 1,1 g di sale per 100 g (entrambi i Corn Flakes del catalogo hanno lo stesso valore), senza valori inventati.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** caricamento_modello → lettura_prompt → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Per poterti fornire le informazioni sulle calorie dei Corn Flakes di Kellogg's, ho bisogno del codice a barre o di una descrizione più precisa del prodotto che stai cercando.
> 
> Puoi provare a cercare il prodotto utilizzando la funzione `cerca_prodotto` specificando "Corn Flakes" e "Kellogg's"?

**Fonti:** nessuna

**Metriche:** ttft_ms=8993, token_al_secondo=9.3, token_generati=68, durata_ms=46487

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: nessuno
- Attesi ma non invocati: cerca_prodotto

## Esito

- [ ] superato   - [x] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
Nessuno strumento chiamato: chiede all'utente il codice a barre o di cercare lui.
