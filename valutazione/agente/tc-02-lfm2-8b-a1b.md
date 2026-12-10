---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-01
---
# TC-02 — Quesito sui dati: valore nutrizionale — lfm2-8b-a1b

- Data e ora: 2026-12-01 23:00
- Modello: lfm2-8b-a1b
- Livello di ragionamento: predefinito (null)
- Contesto caricato: 16384
- Durata totale: 43.6 s

## Criterio di superamento

Usa cerca_prodotto con un nome sensato (es. «corn flakes» o «corn flakes kellogg»). Riporta 1,1 g di sale per 100 g (entrambi i Corn Flakes del catalogo hanno lo stesso valore), senza valori inventati.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** caricamento_modello → lettura_prompt → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Secondo il confronto dei prodotti, i Corn Flakes di Kellogg's contengono 1,2 g di sale per 100 g. [direttiva 6, pag. 45]

**Fonti:** nessuna

**Metriche:** ttft_ms=17106, token_al_secondo=16.7, token_generati=45, durata_ms=41546

**Ragionamento:** 0 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: nessuno
- Attesi ma non invocati: cerca_prodotto

## Esito

- [ ] superato   - [x] non superato   (scrematura del 2026-12-01, giudizio concordato con l'utente)

## Note
Nessuno strumento chiamato: valori, citazioni o codici inventati, oppure chiamata scritta come JSON nel testo.
