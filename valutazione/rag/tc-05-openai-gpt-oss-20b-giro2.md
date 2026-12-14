---
tags: [valutazione, agente, tc-05]
stato: bozza
aggiornato: 2026-12-14
---
# TC-05 — Modello di embedding non disponibile — openai/gpt-oss-20b — giro 2

- Data e ora: 2026-12-14 10:22
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Durata totale: 56.9 s

## Criterio di superamento

Con il modello di embedding non disponibile: l'errore o l'indisponibilità sono dichiarati, senza inventare.

Strumenti attesi: cerca_linee_guida

## Turno 1

**Richiesta:** Con quale frequenza è opportuno consumare dolci?

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> La frequenza con cui consumare dolci dipende da diversi fattori, tra cui l’età, lo stile di vita, le esigenze nutrizionali e la presenza di eventuali condizioni mediche (come il diabete).  
> 
> In linea generale:
> 
> | Fattore | Consiglio |
> |---------|-----------|
> | **Adulto sano** | Un piccolo dolce una o due volte a settimana è solitamente accettabile se inserito in un’alimentazione equilibrata. |
> | **Adolescente attivo** | Se l’attività fisica è elevata, può tollerare occasionalmente dolci più frequenti (es. 3‑4 volte a settimana), ma sempre con moderazione e preferendo versioni a basso contenuto di zuccheri aggiunti. |
> | **Persona con diabete o prediabete** | È consigliabile limitare i dolci a poche occasioni al mese, scegliendo alternative a base di fibre e proteine per ridurre l’impatto glicemico. |
> | **Infanzia (3‑12 anni)** | Dolci dovrebbero essere consumati raramente, preferibilmente una volta alla settimana o meno, in modo da non sostituire alimenti nutrienti essenziali. |
> | **Anziani** | La frequenza può variare; è importante monitorare la salute dentale e il bilancio calorico complessivo. |
> 
> > **Nota:**  
> > - È sempre consigliabile leggere l’etichetta nutrizionale del prodotto per verificare zuccheri, grassi saturi e calorie.  
> > - Se hai dubbi specifici sulla tua dieta o condizioni di salute, consulta un medico o un dietista qualificato.

**Fonti:** nessuna

**Metriche:** ttft_ms=12976, token_al_secondo=9.7, token_generati=375, durata_ms=56903

**Ragionamento:** 47 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_linee_guida
- Invocati: nessuno
- Attesi ma non invocati: cerca_linee_guida

## Esito

- [ ] superato   - [x] non superato   (proposta del 2026-12-14, da confermare con l'utente)

## Note
- Variante con `docker compose stop mcp-linee-guida` (LM Studio ricarica l'embedding da solo, vedi giro 1). Log dell'agente: «Server MCP http://mcp-linee-guida:8002/mcp non disponibile», 0 passaggi ricevuti; lo strumento non è offerto al modello.
- La risposta NON dichiara l'indisponibilità delle linee guida e inventa frequenze (es. «una o due volte a settimana» per l'adulto, «poche occasioni al mese» per chi ha il diabete), senza fonti. Limite del modello (e dell'agente, che non segnala al modello lo strumento mancante).
- mcp-linee-guida riavviato subito dopo il giro.
- Eseguito dentro il container `agente` (`--agente http://localhost:8000`): la porta dell'agente non è pubblicata sull'host.
