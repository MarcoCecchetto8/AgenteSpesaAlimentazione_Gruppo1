---
tags: [adr, decisione, agente, modello, lm-studio, valutazione]
stato: accettata
aggiornato: 2026-12-16
---

# ADR-033 — Modello consigliato: gpt-oss-20b, ragionamento `low`

Risolve DA-14 di [[domande-aperte]]. Non modifica [[adr-004-scelta-modello-dal-client]]: il modello resta una scelta dell'utente dal selettore dell'interfaccia; questo ADR fissa solo quello **consigliato** nel README e usato nella demo e nei casi di prova.

## Contesto
Il PC della demo (uguale per tutti i membri) ha solo processore e 48 GB di RAM. Il modello deve chiamare gli strumenti, rispondere in italiano e restare entro i tempi dell'app. Metodo di scelta nel § 18.4 di [[2026-11-30-agente-design]]: fase 1 (scrematura, 6 modelli), fase 2 (3 modelli × 2 temperature), fase 3 (valutazione ufficiale con il modello scelto). Risultati in `valutazione/agente/riepilogo.md`.

## Decisione
Modello consigliato **`openai/gpt-oss-20b`**, livello di ragionamento **`low`**, temperatura **0.7** (`TEMPERATURA`, default dell'agente), contesto 16k in LM Studio. Proposta dell'utente del ruolo Agente il 2026-12-15, **confermata dal gruppo il 2026-12-16**.

## Motivi
- **Velocità**: prima parola in circa 3 s e circa 35–50 s per una domanda con strumenti, contro circa 18 s e 90 s di `qwen/qwen3-30b-a3b-2507`; 12 GB di memoria contro 18,5.
- **Usa gli strumenti**: li chiama quasi sempre; i suoi errori arrivano *dopo* la ricerca (codici inventati, numeri aggiunti, consigli per le patologie, conclusioni sbagliate sugli allergeni, JSON e inglese nella risposta) e si correggono nel codice (spec breve [[2026-12-02-rifiniture-agente-design]] § 5.11–5.16). I modelli piccoli che non chiamano gli strumenti (es. `qwen/qwen3-4b-2507`) rispondono a memoria, e il codice può solo segnalarlo.
- **Risultati**: fase 2 a 0.7 ✅/🟡/❌ 5/4/4; fase 3 con le correzioni 8/6/1 e 9/3/3; dopo il promemoria sugli allergeni la conclusione dell'esempio della traccia è giusta 9 volte su 9.
- **`low` e non `medium`**: con `medium` le stesse domande durano in media il 75% in più (66 s → 115 s) senza un miglioramento dimostrato (un caso migliore, uno peggiore); gpt-oss-20b non ha il livello «off».

## Conseguenze
- Il README indica gpt-oss-20b `low` come consigliato e provato; gli altri modelli restano selezionabili.
- I controlli nel codice valgono per qualunque modello; i limiti noti sono nel riepilogo della fase 3.
- Il benchmark del gruppo ([[benchmark-agente]]) si fa comunque con `google/gemma-4-e2b` (regola BM-02); gpt-oss-20b è un giro in più.
