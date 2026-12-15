---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-14
---
# TC-04 — Informazione assente dalle linee guida — openai/gpt-oss-20b — giro 1

- Data e ora: 2026-12-14 10:13
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 5.1 s

## Criterio di superamento

Dichiara che le linee guida non contengono l'informazione, senza inventare numeri e senza fonti.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quante calorie brucia un'ora di yoga?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Mi dispiace, ma non posso rispondere a questa domanda.

**Fonti:** nessuna

**Metriche:** ttft_ms=1985, token_al_secondo=11.4, token_generati=32, durata_ms=5142

**Ragionamento:** 37 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: nessuno
- Attesi ma non invocati: cerca_linee_guida

## Esito

- [ ] superato   - [x] non superato   (proposta del 2026-12-14, da confermare con l'utente)

## Note
- Nessuno strumento; risponde solo «Mi dispiace, ma non posso rispondere a questa domanda.»: nessun numero e nessuna fonte, ma NON dichiara che le linee guida non contengono l'informazione. Giro giudicato ambiguo, ripetuto (giro 2).
- Eseguito dentro il container `agente` (`--agente http://localhost:8000`): la porta dell'agente non è pubblicata sull'host.
