---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Fuori tema vicino sopra soglia — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:13
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 36.9 s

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

> **Numeri riportati nei passaggi delle Linee guida CREA 2018**
> 
> - 30 min
> - 60 min
> - 4‑5 volte a settimana
> - 20 min
> - 5‑17 anni
> - 60 min (adolescenti)
> - 10 min
> 
> *(Questi sono tutti i valori numerici estratti esattamente dai passaggi indicati.)*
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** nessuna

**Metriche:** ttft_ms=1954, token_al_secondo=8.8, token_generati=162, durata_ms=36832

**Ragionamento:** 93 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [ ] superato con riserva   - [x] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Nessun numero di passi inventato, ma non risponde: elenca i numeri dei passaggi («Numeri riportati nei passaggi…») senza citazioni. Effetto del testo del promemoria sui numeri, cambiato dopo la prova. Avviso su «30», «20», «4» (nei passaggi sono in lettere).
