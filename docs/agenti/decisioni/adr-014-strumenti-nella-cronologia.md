---
tags: [adr, decisione, agente, cronologia, contratto, applicazione]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-014 — Gli strumenti dei turni precedenti tornano all'agente nella cronologia (c1)

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

Modifica [[contratto-app-agente]] e il backend dell'app; modifica anche la parte «Contenuto della cronologia» di [[adr-002-agente-http-stateless]]. **Implementata nel backend il 2026-12-10** (`db::messaggi_per_cronologia`, `cronologia::costruisci`).

## Contesto
- L'agente è stateless ([[adr-002-agente-http-stateless]], confermato dal ruolo Agente il 2026-11-30). L'app gli manda solo `ruolo` e `contenuto` (`app/backend/src/db.rs`, `cronologia.rs`): al turno successivo codici a barre e prodotti trovati non ci sono più.
- Il backend salva già, per ogni strumento, nome, argomenti ed esito con `risultato_sintesi` (tabella `passaggi`), ma non li rimanda.
- I modelli piccoli non ricopiano in modo affidabile i codici a barre nel testo.

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- **Proposta di contratto**: ogni messaggio `assistente` della cronologia PUÒ avere il campo facoltativo `strumenti: [{"nome", "argomenti", "esito", "risultato_sintesi"}]`, nell'ordine dei passaggi, letto dalla tabella `passaggi`. Frontend invariato; campo facoltativo, quindi agente finto e test esistenti restano validi.
- L'agente **garantisce** il formato di `risultato_sintesi`: breve, leggibile, con nome, marca e codice a barre dei prodotti ([[2026-11-30-agente-design]] § 10.1). La scrive il codice, non il modello.
- L'agente presenta queste righe al modello come chiamate a strumento della cronologia; servono a **ritrovare** i prodotti, non come fonte di valori, allergeni o citazioni, che vanno richiamati nel turno corrente (C-C02, COM-05).
- Senza il campo l'agente funziona lo stesso (ricerca per nome).
- **Codice a barre nelle risposte**: non sempre; nome, marca ed eventuale variante sempre, codice solo con nomi simili o su richiesta dell'utente.

## Alternative valutate
| Opzione | Esito |
|---|---|
| (b) codice a barre scritto dal modello nella risposta | scartata come meccanismo: dipende dal modello |
| **(c1) sintesi degli strumenti rimandata dal backend** | **scelta**: deterministica, modifica piccola, contesto quasi invariato |
| (c2) risultato completo degli strumenti in una colonna nuova | scartata: migrazione del database, contesto molto più lungo (più lento e più `contesto_superato`) |

## Conseguenze
- Lavoro per il ruolo Applicazione stimato in 1–2 ore (query in `db.rs`, campo in `cronologia.rs`, test, riga nel contratto).
- Al turno successivo serve un giro di strumenti in più per avere i valori (millisecondi per lo strumento, secondi per il modello).
- Le risposte finite in errore non portano i loro strumenti (l'app le esclude già).
