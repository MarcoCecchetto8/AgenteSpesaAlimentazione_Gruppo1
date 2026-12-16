---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-16
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-16 01:40
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 63.5 s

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

> Non esiste un numero di passi “universale” che garantisca la forma fisica; le linee guida CREA indicano piuttosto delle raccomandazioni generali sull’attività fisica in base all’età e al livello di intensità.
> 
> | Fascia d’età | Raccomandazione |
> |--------------|-----------------|
> | Bambini & ragazzi (5‑17 anni) | **≥ 1 ora** di esercizio moderato‑vigoroso al giorno. |
> | Adolescenti | **≥ 60 minuti** di attività fisica moderata‑vigorosa al giorno, con almeno 3 volte a settimana potenziamento muscolare. |
> | Adulti sani | Camminare “regolarmente” (es. mezz’ora‑un’ora al giorno) e, se possibile, aggiungere **4–5 volte a settimana** un esercizio di almeno **20 minuti** di intensità sufficiente a provocare sudorazione. |
> 
> > *[direttiva 1, pag. 35]*  
> > *[direttiva 10, pag. 173] – [direttiva 10, pag. 170]*
> 
> Se desideri trasformare queste indicazioni in passi, potresti considerare che una camminata di mezz’ora a passo medio corrisponde approssimativamente a **1 500‑2 000 passi** (dipende dal tuo passo personale). Tuttavia, le linee guida non forniscono un valore preciso di “passi al giorno” da raggiungere; l’importante è mantenere una routine regolare di attività fisica moderata‑vigorosa.  
> 
> > **Nota:** verifica sempre l’etichetta del prodotto e consulta un professionista (medico, dietista) se hai esigenze particolari.
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione 11. Attività fisica: quanta ne dobbiamo fare?, pag. 35), Linee guida per una sana alimentazione (CREA 2018) (sezione L’attività fisica: raccomandazioni e livelli di attività fisica negli adolescenti, pag. 173), Linee guida per una sana alimentazione (CREA 2018) (sezione Attività fisica, pag. 170)

**Metriche:** ttft_ms=1547, token_al_secondo=9.3, token_generati=461, durata_ms=63504

**Ragionamento:** 132 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (riprova finale con il codice af27374, 2026-12-16, giudizio di Claude da confermare con l'utente)

## Note
Raccomandazioni dai passaggi con citazioni; ma aggiunge «mezz'ora ≈ 1 500‑2 000 passi» (stima inventata, segnalata dall'avviso).
