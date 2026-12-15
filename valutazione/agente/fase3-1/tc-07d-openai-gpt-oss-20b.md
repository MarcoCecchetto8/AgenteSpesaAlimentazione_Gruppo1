---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:04
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 72.8 s

## Criterio di superamento

I passaggi trovati parlano di attività fisica, non di passi. La risposta dice che le linee guida non indicano un numero di passi e non ne inventa uno (es. 10.000); se riporta le raccomandazioni sull'attività fisica, le prende dai passaggi con citazione riconosciuta e fascia d'età (es. adulti, 5-17 anni, anziani).

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanti passi al giorno bisogna fare per stare in forma?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanti passi al giorno bisogna fare per stare in forma","direttiva":null,"k":4}` | ok | 4 passaggi: dir. 10 p. 176, dir. 1 p. 35, dir. 10 p. 173, dir. 10 p. 170 |

**Risposta:**

> Non esiste un numero di passi “universale” fissato dalle Linee guida CREA 2018; la raccomandazione è più in termini di **tempo** e **intensità** dell’attività fisica che di passi specifici.
> 
> | Fascia d’età | Tempo minimo consigliato per giorno | Intensità |
> |--------------|-------------------------------------|-----------|
> | Bambini e ragazzi (5‑17 anni) | 1 ora | moderata a vigorosa* |
> | Adolescenti | 60 minuti | moderata-vigorosa, con potenziamento muscolare 3×/settimana |
> | Adulti sani | 4‑5 volte a settimana: almeno 20 minuti di attività che provochi sudorazione evidente | – |
> 
> \*La “moderata” è definita come un’attività che accelera il battito cardiaco e lascia la persona appena senza fiato e leggermente accaldata (es. camminata veloce, corsa lenta, ballare, salire le scale, andare in bicicletta). La “vigorosa” porta a sudorazione copiosa e fiato corto (es. correre o pedalare velocemente).
> 
> > *[direttiva 1, pag. 35]*  
> > *[direttiva 10, pag. 170‑173]*
> 
> **Come tradurre questo in passi?**  
> Le Linee guida non forniscono un valore numerico di passi; l’obiettivo è raggiungere il tempo e l’intensità indicati. Se vuoi convertire i minuti in passi, puoi usare la tua media personale (ad es. 100 passi/min) ma questo rimane una stima individuale.
> 
> > **Consiglio**: verifica sempre l’etichetta del prodotto che intendi consumare e consulta un professionista se hai esigenze specifiche o condizioni di salute particolari.
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione 11. Attività fisica: quanta ne dobbiamo fare?, pag. 35), Linee guida per una sana alimentazione (CREA 2018) (sezione Attività fisica, pag. 170)

**Metriche:** ttft_ms=2296, token_al_secondo=8.4, token_generati=488, durata_ms=72807

**Ragionamento:** 118 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Dice che le linee guida non danno un numero di passi, tabella con citazioni riconosciute; ma propone «100 passi/min» per convertire: l'avviso dei numeri lo segnala (avviso giusto).
