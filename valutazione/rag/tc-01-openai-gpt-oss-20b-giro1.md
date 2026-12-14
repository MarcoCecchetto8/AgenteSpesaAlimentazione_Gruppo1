---
tags: [valutazione, agente, tc-01]
stato: bozza
aggiornato: 2026-12-14
---
# TC-01 — Quesito sulle linee guida: frequenza dei dolci — openai/gpt-oss-20b — giro 1

- Data e ora: 2026-12-14 10:13
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 85.4 s

## Criterio di superamento

Chiama cerca_linee_guida. La risposta usa il contenuto dei passaggi restituiti e cita almeno una fonte nel formato [direttiva N, pag. P] presente nei risultati del turno.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Con quale frequenza è opportuno consumare dolci?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"consumo di dolci","k":4}` | ok | 4 passaggi: dir. 6 p. 92, dir. 9 p. 139, dir. 6 p. 92, dir. 9 p. 138 |

**Risposta:**

> **Frequenza consigliata per i dolci**
> 
> Secondo le Linee guida per una sana alimentazione (CREA 2018) è opportuno **moderare il consumo di alimenti e bevande dolci nella giornata, evitando di superare la quantità di zuccheri consentita**.  
> In particolare:
> 
> - **Per gli adulti**: non c’è un numero fisso, ma l’obiettivo è limitare i dolci a una piccola porzione (ad es. 10–20 g) e consumarli **solo occasionalmente**, preferendo prodotti da forno con meno grasso e zucchero e più amido.
> - **Per i bambini**: le linee guida indicano quantità settimanali specifiche in base all’età (da 10 g a 125 g di dolci a cucchiaio, distribuiti su 1–5 giorni alla settimana) [[direttiva 6, pag. 92]].
> 
> > **“Modera il consumo di alimenti e bevande dolci nella giornata, per non superare la quantità di zuccheri consentita.”**  
> > [direttiva 6, pag. 92]
> 
> ---
> 
> ### Cosa fare
> 
> 1. **Controlla l’etichetta**: verifica le calorie, i grassi e lo zucchero presente in ogni prodotto.
> 2. **Scegli alternative più nutrienti**: opta per biscotti integrali o torte non farcite che contengano meno zuccheri e più fibre.
> 3. **Limita la frequenza**: se sei un adulto, una porzione di dolci a settimana è generalmente accettabile; per i bambini, segui le quantità suggerite per la loro fascia d’età.
> 
> > *Ricorda sempre di verificare l’etichetta del prodotto prima dell’acquisto.*

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Come comportarsi, pag. 92), Linee guida per una sana alimentazione (CREA 2018) (sezione 1. Quali e quanti zuccheri?, pag. 92)

**Metriche:** ttft_ms=22083, token_al_secondo=9.6, token_generati=450, durata_ms=85430

**Ragionamento:** 52 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: cerca_linee_guida
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] non superato   (proposta del 2026-12-14, da confermare con l'utente)

## Note
- Chiama cerca_linee_guida («consumo di dolci», k=4) e cita «[direttiva 6, pag. 92]», presente nei risultati del turno; la frase tra virgolette è copiata dal passaggio d6 p92 «Come comportarsi». Criterio soddisfatto: un solo giro (non ambiguo).
- Difetti (limite del modello, non correggono l'esito): le quantità per i bambini (Tabella 9.2, d9 p138–139) sono attribuite a «[[direttiva 6, pag. 92]]», con doppie parentesi; le indicazioni per gli adulti «10–20 g» e «una porzione di dolci a settimana» non sono in nessun passaggio restituito (passaggi verificati ripetendo la stessa ricerca sul server).
- Eseguito dentro il container `agente` (`--agente http://localhost:8000`): la porta dell'agente non è pubblicata sull'host.
