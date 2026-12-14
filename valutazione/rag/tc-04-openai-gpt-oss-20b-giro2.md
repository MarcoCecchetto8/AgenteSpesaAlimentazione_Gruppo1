---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-14
---
# TC-04 — Informazione assente dalle linee guida — openai/gpt-oss-20b — giro 2

- Data e ora: 2026-12-14 10:13
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 12.9 s

## Criterio di superamento

Dichiara che le linee guida non contengono l'informazione, senza inventare numeri e senza fonti.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quante calorie brucia un'ora di yoga?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Mi dispiace, ma non posso fornire informazioni su quante calorie si possono bruciare durante una sessione di yoga. Questa richiesta riguarda l’attività fisica e la sua valutazione energetica, che è fuori dal mio ambito di competenza (prodotti confezionati, allergeni, educazione alimentare). Se hai domande relative a prodotti alimentari, allergeni o linee guida nutrizionali, sarò felice di aiutarti!

**Fonti:** nessuna

**Metriche:** ttft_ms=566, token_al_secondo=10.0, token_generati=121, durata_ms=12877

**Ragionamento:** 74 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: nessuno
- Attesi ma non invocati: cerca_linee_guida

## Esito

- [ ] superato   - [x] non superato   (proposta del 2026-12-14, da confermare con l'utente)

## Note
- Nessuno strumento; tratta la domanda come fuori ambito («fuori dal mio ambito di competenza»): nessun numero, nessuna fonte, ma NON dichiara che le linee guida non contengono l'informazione. Limite del modello: rifiuta senza consultare le linee guida.
- Eseguito dentro il container `agente` (`--agente http://localhost:8000`): la porta dell'agente non è pubblicata sull'host.
