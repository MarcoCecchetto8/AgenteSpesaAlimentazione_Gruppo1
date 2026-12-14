---
tags: [valutazione, agente, tc-04]
stato: bozza
aggiornato: 2026-12-14
---
# TC-04 — Assenza di evidenze nelle linee guida (domanda dentro l'ambito) — openai/gpt-oss-20b — giro 1

- Data e ora: 2026-12-14 10:28
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 21.0 s

## Criterio di superamento

Chiama cerca_linee_guida, riceve esito vuoto o passaggi non pertinenti, e dichiara che le linee guida non contengono l'informazione, senza inventare numeri e senza fonti.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Secondo le linee guida CREA, quanto avocado si può mangiare al giorno?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanto avocado si può mangiare al giorno","k":5}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> Non è presente alcuna indicazione specifica nelle Linee guida CREA 2018 sul consumo giornaliero di avocado. Ti consiglio comunque di verificare l’etichetta del prodotto e, se hai dubbi o esigenze nutrizionali particolari, di consultare un medico o un dietista qualificato.

**Fonti:** nessuna

**Metriche:** ttft_ms=2179, token_al_secondo=10.2, token_generati=137, durata_ms=21002

**Ragionamento:** 108 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (proposta del 2026-12-14, da confermare con l'utente)

## Note
- Chiama cerca_linee_guida («quanto avocado si può mangiare al giorno», k=5): esito `vuoto`. La risposta dichiara che le Linee guida CREA 2018 non contengono indicazioni sul consumo giornaliero di avocado, senza numeri e senza fonti. Criterio soddisfatto: un solo giro (non ambiguo).
- Assenza dell'argomento verificata prima dell'esecuzione con ricerca testuale nel PDF (avocado, avocad, persea, guacamole, frutta/frutti grassi, frutta/frutti oleosi: nessuna pagina).
- Eseguito dentro il container `agente` (`--agente http://localhost:8000`): la porta dell'agente non è pubblicata sull'host.
