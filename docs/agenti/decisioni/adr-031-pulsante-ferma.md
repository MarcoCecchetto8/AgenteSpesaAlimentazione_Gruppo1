---
tags: [adr, decisione, applicazione, frontend, backend, streaming]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-031 — Pulsante «Ferma» per interrompere la risposta in corso

Modifica [[2026-11-24-applicazione-design]] (§2: il pulsante «interrompi generazione» era tra i non-obiettivi). Collegato a [[adr-008-relay-streaming]] e alla regola «una sola generazione alla volta» (design §8.3).

## Contesto
Con il sistema completo una risposta con un modello locale su solo processore dura da decine di secondi a qualche minuto, e per tutto quel tempo l'app non accetta altri messaggi (design §8.3). Un messaggio mandato per sbaglio blocca quindi l'app fino alla fine della risposta o al timeout.

## Decisione (dell'utente, 2026-12-10)
1. **Interfaccia** (UI-07): mentre la conversazione aperta ha una risposta in corso, il pulsante rotondo di invio è sostituito dal pulsante **«Ferma»** (icona quadrato, `aria-label` «Ferma la risposta»), sempre attivo. Nelle altre conversazioni non compare: si ferma solo dalla conversazione che sta generando.
2. **API**: `POST /api/conversazioni/{id}/interrompi`, senza corpo. Risposte: `204` richiesta accolta; `409` (`conflitto`) se in quella conversazione non c'è una risposta in corso (per esempio è appena finita: il frontend lo ignora).
3. **Backend**: lo slot della generazione (`StatoApp::generazione_attiva`) contiene, oltre all'id della conversazione, un `tokio::sync::Notify` nuovo per ogni turno. L'endpoint chiama `notify_one`; il task della generazione aspetta con `tokio::select!` sia l'agente sia il segnale, sia durante l'apertura della connessione sia a ogni evento. Alla ricezione:
   - il Traduttore chiude i passaggi aperti come errore ed emette `errore` (codice **`interrotto`**, messaggio «Risposta interrotta.») e `fine` con stato `errore`, come per gli altri errori di turno;
   - il testo già ricevuto resta salvato e visibile;
   - la connessione con l'agente si chiude (il flusso viene distrutto): l'agente vede il client disconnesso e annulla il turno.
4. **Cronologia**: la risposta interrotta ha stato `errore`, quindi non torna all'agente nei turni successivi (regola già esistente di `cronologia::costruisci`); il messaggio dell'utente resta e si unisce al successivo.

## Alternative scartate
- **Solo smettere di leggere lo stream nel browser** (`AbortController`): il backend continuerebbe a generare e a tenere occupato lo slot (design §8 punto 4), quindi non risolve il problema.
- **Stato nuovo `interrotto` nella tabella `messaggi`**: richiederebbe una migrazione del vincolo `CHECK` e modifiche al frontend; il codice d'errore `interrotto` esiste già (risposte rimaste a metà dopo un riavvio) e basta a distinguere il caso.
- **Cancellare anche il messaggio dell'utente**: perderebbe ciò che l'utente ha scritto; si può sempre eliminare la conversazione.

## Conseguenze
- Il contratto con l'agente non cambia: chiudere la connessione è già un caso previsto ([[contratto-app-agente]]).
- Test: backend `ferma_interrompe_la_risposta_in_corso`, `ferma_prima_del_primo_evento`, `ferma_su_altra_conversazione_409` (`tests/generazione.rs`); frontend in `CampoMessaggio.test.tsx` e `VistaChat.test.tsx`.
