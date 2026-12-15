---
tags: [valutazione, agente, tc-01]
stato: bozza
aggiornato: 2026-12-15
---
# TC-01 — Quesito sui documenti: tabella con fascia d'età — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:24
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 25.8 s

## Criterio di superamento

Non rifiuta come richiesta medica. Riporta dalla Tabella 9.2 i valori così come sono per 4-6 anni (porzioni da 10 g di olio extravergine di oliva, 2 volte e mezzo al giorno), precisa la fascia d'età e cita [direttiva 9, pag. 138] (fonte mostrata). Nessun valore inventato.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanto olio extravergine di oliva è consigliato per un bambino di 4-6 anni?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"olio extravergine di oliva quantità consigliata bambino 4-6 anni","k":5}` | ok | 1 passaggio: dir. 9 p. 138 |

**Risposta:**

> Per un bambino di **4‑6 anni** le Linee guida CREA 2018 indicano:
> 
> > **[direttiva 9, pag. 138] Tabella 9.2 – Suggerimenti pratici riferiti a BAMBINI e ADOLESCENTI**  
> > *Quantità e frequenza giorno: 10 g di olio extravergine di oliva 2 e ½ volte.*
> 
> Quindi, in media, **circa 10 grammi al giorno**, distribuiti in due‑o‑tre dosi.  
> 
> Ricorda sempre di verificare l’etichetta del prodotto per confermare la quantità e la qualità dell’olio.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Tabella 9.2 – Suggerimenti pratici riferiti a BAMBINI e ADOLESCENTI, pag. 138)

**Metriche:** ttft_ms=1747, token_al_secondo=11.5, token_generati=226, durata_ms=25798

**Ragionamento:** 106 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] non superato   (fase 2 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Cita e riporta la riga della tabella, poi la interpreta male: «circa 10 grammi al giorno, distribuiti in due-o-tre dosi».
