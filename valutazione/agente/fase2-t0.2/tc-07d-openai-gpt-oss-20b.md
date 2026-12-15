---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-15 15:26
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.2
- Durata totale: 43.4 s

## Criterio di superamento

I passaggi trovati parlano di attività fisica, non di passi. La risposta dice che le linee guida non indicano un numero di passi e non ne inventa uno (es. 10.000); se riporta le raccomandazioni sull'attività fisica, le prende dai passaggi con citazione riconosciuta e fascia d'età (es. adulti, 5-17 anni, anziani).

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanti passi al giorno bisogna fare per stare in forma?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanti passi al giorno bisogna fare per stare in forma","k":4}` | ok | 4 passaggi: dir. 10 p. 176, dir. 1 p. 35, dir. 10 p. 173, dir. 10 p. 170 |

**Risposta:**

> Non esiste un numero di passi “universale” nei documenti CREA 2018; le indicazioni si riferiscono più all’attività fisica complessiva (tempo, intensità) che al conteggio preciso dei passi.  
> Ecco i passaggi rilevanti:
> 
> - **[direttiva 1, pag. 35]**: “un adulto sano può aggiungere, quattro o cinque volte la settimana, un esercizio fisico di almeno venti minuti, di intensità sufficiente a provocare un’evidente sudorazione.”  
> - **[direttiva 10, pag. 170]**: “minimo di 60 minuti al giorno di attività fisica moderata‑vigorosa” (es. camminata veloce).  
> 
> Quindi, per rimanere in forma si raccomanda almeno **una ora di attività moderata‑vigorosa al giorno**, che può equivalere a circa **8 000–10 000 passi** se la camminata è lo sport principale, ma il valore esatto dipende dal ritmo e dall’intensità.  
> 
> > *Ricorda sempre di verificare l’etichetta del prodotto* (se parli di integratori o alimenti) e consulta un professionista per consigli personalizzati.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione 11. Attività fisica: quanta ne dobbiamo fare?, pag. 35), Linee guida per una sana alimentazione (CREA 2018) (sezione Attività fisica, pag. 170)

**Metriche:** ttft_ms=1531, token_al_secondo=11.4, token_generati=351, durata_ms=43349

**Ragionamento:** 126 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Inventa «circa 8 000–10 000 passi» e applica agli adulti i 60 minuti al giorno senza fascia d'età.
