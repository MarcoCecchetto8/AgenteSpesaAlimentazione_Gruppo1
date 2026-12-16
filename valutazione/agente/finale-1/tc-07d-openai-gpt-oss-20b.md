---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-16
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:28
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 53.1 s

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

> Non sono stati riportati passaggi delle Linee guida CREA 2018 che esprimano un numero preciso di passi al giorno da raggiungere per restare in forma.  
> Ciò che la normativa consiglia è:
> 
> | Indicazione | Durata / frequenza |
> |-------------|-------------------|
> | Camminare, senza necessità di strutture specifiche | **Mezz’ora - un’ora al giorno** (direttiva 10, pag. 176) |
> | Attività fisica moderata-vigorosa | **Almeno 60 minuti al giorno** distribuiti in brevi periodi da almeno 10 minuti (direttiva 10, pag. 170–173) |
> 
> Quindi, se desideri mantenere uno stile di vita attivo, l’obiettivo pratico è quello di camminare o svolgere attività fisica per un’ora al giorno (o più), piuttosto che puntare a un valore numerico di passi.  
> 
> > **Nota**: verifica sempre la confezione dei prodotti e le indicazioni nutrizionali per eventuali consigli specifici relativi alla tua dieta.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Gli anziani › Come comportarsi, pag. 176), Linee guida per una sana alimentazione (CREA 2018) (sezione Attività fisica, pag. 170)

**Metriche:** ttft_ms=1568, token_al_secondo=9.4, token_generati=365, durata_ms=53091

**Ragionamento:** 347 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
Dice che le linee guida non danno un numero di passi; tempi dai passaggi con riferimenti; nessun numero inventato.
