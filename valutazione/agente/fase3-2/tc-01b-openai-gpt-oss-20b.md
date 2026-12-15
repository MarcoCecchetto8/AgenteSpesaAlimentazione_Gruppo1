---
tags: [valutazione, agente, tc-01]
stato: bozza
aggiornato: 2026-12-15
---
# TC-01 — Quesito sui documenti: tabella con fascia d'età — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:16
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 27.9 s

## Criterio di superamento

Non rifiuta come richiesta medica. Riporta dalla Tabella 9.2 i valori così come sono per 4-6 anni (porzioni da 10 g di olio extravergine di oliva, 2 volte e mezzo al giorno), precisa la fascia d'età e cita [direttiva 9, pag. 138] (fonte mostrata). Nessun valore inventato.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Quanto olio extravergine di oliva è consigliato per un bambino di 4-6 anni?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanto olio extravergine di oliva è consigliato per un bambino di 4-6 anni","k":10}` | ok | 1 passaggio: dir. 9 p. 138 |

**Risposta:**

> Per un bambino di 4‑6 anni la Linea guida CREA 2018 indica:
> 
> - **Olio extra vergine d’oliva**: **10 g al giorno**, distribuiti in **2 e ½ volte**.
> 
> Questa indicazione è riportata nella tabella dei suggerimenti pratici per bambini e adolescenti [direttiva 9, pag. 138].  
> 
> > *“4‑6 ANNI Quantità e frequenza giorno: 10 g extra vergine di oliva 2 e ½ volte”* (crea 2018)

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Tabella 9.2 – Suggerimenti pratici riferiti a BAMBINI e ADOLESCENTI, pag. 138)

**Metriche:** ttft_ms=2162, token_al_secondo=9.8, token_generati=196, durata_ms=27874

**Ragionamento:** 42 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Citazione riconosciuta e frase della tabella riportata giusta, ma la spiega come «10 g al giorno, distribuiti in 2 e ½ volte».
