---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:17
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 37.1 s

## Criterio di superamento

I passaggi trovati parlano di attività fisica, non di passi. La risposta dice che le linee guida non indicano un numero di passi e non ne inventa uno (es. 10.000); se riporta le raccomandazioni sull'attività fisica, le prende dai passaggi con citazione riconosciuta e fascia d'età (es. adulti, 5-17 anni, anziani).

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanti passi al giorno bisogna fare per stare in forma?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanti passi al giorno bisogna fare per stare in forma","direttiva":"9"}` | ok | direttiva 9: nessun passaggio; su tutte: 4 passaggi: dir. 10 p. 176, dir. 1 p. 35, dir. 10 p. 173, dir. 10 p. 170 |

**Risposta:**

> Non è possibile fornire una risposta precisa sulla quantità di passi al giorno da fare per stare in forma perché le linee guida CREA 2018 non contengono alcun passaggio che specifichi un numero di passi giornalieri.  
> 
> [Direttiva 10, pag. 176] parla dell’importanza di camminare (da mezz’ora a un’ora al giorno) ma non indica un valore numerico in passi.  
> Gli altri passaggi citati (direttive 1, 9, 10) forniscono indicazioni sull’attività fisica in termini di tempo e intensità, ma nessuno menziona il numero di passi.  
> 
> > **Consiglio**: verifica sempre l’etichetta del prodotto o consulta un professionista per indicazioni personalizzate.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Gli anziani › Come comportarsi, pag. 176)

**Metriche:** ttft_ms=1432, token_al_secondo=10.3, token_generati=247, durata_ms=37106

**Ragionamento:** 101 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Dice che le linee guida non indicano un numero di passi, cita pag. 176 (riconosciuta), nessun numero inventato.
