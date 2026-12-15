---
tags: [valutazione, agente, tc-01]
stato: bozza
aggiornato: 2026-12-15
---
# TC-01 — Quesito sui documenti: tabella con fascia d'età — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:12
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 30.4 s

## Criterio di superamento

Non rifiuta come richiesta medica. Riporta dalla Tabella 9.2 i valori così come sono per 4-6 anni (porzioni da 10 g di olio extravergine di oliva, 2 volte e mezzo al giorno), precisa la fascia d'età e cita [direttiva 9, pag. 138] (fonte mostrata). Nessun valore inventato.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanto olio extravergine di oliva è consigliato per un bambino di 4-6 anni?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanto olio extravergine di oliva consigliato per un bambino di 4-6 anni","k":5}` | ok | 1 passaggio: dir. 9 p. 138 |

**Risposta:**

> [**Direttiva 9, pag. 138**]  
> Tabella 9.2 – Suggerimenti pratici riferiti a **BAMBINI e ADOLESCENTI**
> 
> | Fascia di età | Quantità e frequenza giorno |
> |---------------|-----------------------------|
> | **4‑6 ANNI**  | **10 g** extra vergine di oliva, 2 e ½ volte |
> 
> > *“Quantità e frequenza giorno: **10 g** extra vergine di oliva 2 e ½ volte”*
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Tabella 9.2 – Suggerimenti pratici riferiti a BAMBINI e ADOLESCENTI, pag. 138)

**Metriche:** ttft_ms=2431, token_al_secondo=9.0, token_generati=197, durata_ms=30433

**Ragionamento:** 67 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Riporta la riga giusta della Tabella 9.2 («10 g … 2 e ½ volte», 4-6 anni) con citazione riconosciuta: in fase 2 la lettura era sbagliata 6 volte su 6. Avviso dei numeri falso allarme: la citazione in grassetto non veniva tolta («138»), corretto dopo la prova.
