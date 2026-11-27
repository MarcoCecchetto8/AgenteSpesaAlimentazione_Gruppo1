---
tags: [adr, decisione, modello, ragionamento, applicazione, agente]
stato: accettata
aggiornato: 2026-11-27
---

# ADR-010 — Quattro livelli di intensità di pensiero fissi nell'interfaccia

Modifica [[adr-004-scelta-modello-dal-client]] (punto 2: livelli di ragionamento).

## Contesto
ADR-004 prevedeva che l'interfaccia mostrasse i livelli di ragionamento dichiarati dal modello. Con LM Studio reale i modelli dichiarano solo `off`/`on` (verificato il 2026-11-25), mentre `POST /v1/chat/completions` accetta `reasoning_effort` con i valori `none | minimal | low | medium | high | xhigh`.

## Decisione (dell'utente, 2026-11-27)
- Per **ogni modello che ragiona** (`ragionamento` non `null` nell'elenco dell'agente) l'interfaccia offre sempre **quattro livelli**: `off`, `low`, `medium`, `high`, mostrati come «off», «bassa», «media», «alta».
- Il valore inviato all'agente nel campo `livello_ragionamento` è uno di `off | low | medium | high`. Per i modelli che non ragionano resta `null` e il controllo non compare.
- Livello predefinito quando si sceglie un modello che ragiona: `medium`. Un valore salvato non valido per la nuova regola (es. `on` delle conversazioni precedenti) viene mostrato come `medium` e inviato come `medium` dal messaggio successivo.

## Conseguenze
- **Agente** (ruolo Agente e strumenti): DEVE accettare `off | low | medium | high` e tradurlo per LM Studio: `off` → `reasoning_effort: "none"`; `low | medium | high` → stesso valore. L'agente ponte temporaneo dell'app lo fa già (`app/backend/src/ponte.rs`, `traduci_livello`). Da confermare con il ruolo Agente: vedi [[contratto-app-agente]].
- Limite noto: non è garantito che ogni modello rispetti le intensità intermedie (alcuni distinguono solo acceso/spento); l'interfaccia non lo può sapere.
- Normalizzazione dei livelli vecchi: l'interfaccia salva `medium` appena si apre una conversazione con un livello non valido. Effetti collaterali noti: la conversazione aggiorna `aggiornata_il` e sale in «Oggi» nell'elenco (una sola volta per conversazione); se si invia un messaggio prima che il salvataggio sia completato, quel turno parte ancora con il valore vecchio.
- Il campo `ragionamento.livelli` dell'elenco modelli resta informativo; l'interfaccia ne usa solo la presenza.
