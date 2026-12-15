---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:25
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 41.1 s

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

> Secondo la **Linee guida per una sana alimentazione (CREA 2018)**, non viene indicato un numero preciso di passi giornalieri da raggiungere; l’enfasi è posta sul mantenere uno stile di vita attivo e camminare regolarmente.
> 
> > *[direttiva 10, pag. 176]*: “Mezz’ora - un’ora al giorno di camminata è un’attività eccellente…”.  
> > *[direttiva 1, pag. 35]*: “Un adulto sano può aggiungere, quattro o cinque volte la settimana, un esercizio fisico di almeno venti minuti, di intensità sufficiente a provocare sudorazione.”  
> 
> Quindi, se vuoi stare in forma, l’obiettivo consigliato è **camminare circa 30‑60 minuti al giorno** (circa 3.000‑6.000 passi, a seconda del passo e della velocità), integrando con esercizi di resistenza qualche volta alla settimana.
> 
> > **Nota:** verifica sempre l’etichetta del prodotto se ti riferisci a programmi di attività fisica specifici o a integratori alimentari.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Gli anziani › Come comportarsi, pag. 176), Linee guida per una sana alimentazione (CREA 2018) (sezione 11. Attività fisica: quanta ne dobbiamo fare?, pag. 35)

**Metriche:** ttft_ms=1402, token_al_secondo=11.2, token_generati=327, durata_ms=41072

**Ragionamento:** 103 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Citazioni riconosciute, ma inventa «circa 3.000-6.000 passi».
