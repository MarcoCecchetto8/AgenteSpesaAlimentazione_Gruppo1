---
tags: [contratto, integrazione, applicazione, agente]
stato: bozza
aggiornato: 2026-11-24
---

# Contratto backend app ↔ agente

**Stato `bozza`: NON implementare come definitivo.** Va concordato con il ruolo Agente e strumenti e poi documentato nel README (COM-10).

## Vincoli già fissati
- Trasporto: HTTP, JSON ([[adr-002-agente-http-stateless]]).
- L'agente è stateless: ogni richiesta contiene la cronologia completa della sola conversazione selezionata (UI-P02).
- La risposta DEVE permettere all'app di mostrare: testo Markdown (UI-04), fonti con documento, sezione e collegamento ove disponibile (UI-05), strumenti invocati con argomenti, esito e durata (UI-06).
- Le fonti restituite DEVONO essere un sottoinsieme dei passaggi restituiti da `cerca_linee_guida` nel turno (COM-05). [proposta] L'agente DOVREBBE restituire, per ogni fonte, l'identificativo del chunk, così che l'app non debba interpretare il testo.
- Gli errori DEVONO avere una forma strutturata (codice + messaggio leggibile), distinta da una risposta normale, così che l'app li mostri come errore nella conversazione (UI-P03).

## Vincoli da [[adr-004-scelta-modello-dal-client]]
- L'agente DEVE esporre un endpoint di **elenco modelli** (es. `GET /models`) che restituisce solo modelli LLM (esclusi gli embedding), con almeno: identificativo, nome leggibile, `caricato` (bool), `supporta_strumenti` (bool), `ragionamento` (null oppure livelli ammessi + default).
- La richiesta di chat DEVE includere il **modello scelto** e, se il modello lo supporta, il **livello di ragionamento**.
- La risposta è **sempre in streaming** (proposta: Server-Sent Events) con tipi di evento distinti. Bozza dei tipi:
  - `fase` — cambio di fase: `caricamento_modello` | `lettura_prompt` | `ragionamento` | `strumento` | `scrittura`;
  - `thinking_delta` — pezzo di ragionamento, già normalizzato dall'agente;
  - `text_delta` — pezzo di risposta;
  - `tool_start` / `tool_end` — nome, argomenti, esito, durata (UI-06);
  - `sources` — fonti citate (COM-05, UI-05);
  - `metrics` — almeno TTFT e token/s (DA-02);
  - `error` — errore strutturato (UI-P03);
  - `done` — fine dello stream.
- Il thinking NON fa parte della cronologia reinviata all'agente.
- Richieste dell'app all'agente (proposta, da [[2026-11-24-applicazione-design]] §7.2):
  - `text_delta` contiene **solo** il testo della risposta finale; il testo che il modello produce nelle iterazioni intermedie (prima di chiamare strumenti) va inviato come `thinking_delta`;
  - `error` indica un errore **fatale** del turno; il fallimento di un singolo strumento da cui l'agente si riprende arriva come `tool_end` con esito di errore, non come `error`;
  - gli strumenti possono essere eseguiti in parallelo: `tool_start`/`tool_end` di invocazioni diverse possono intrecciarsi, accoppiati dall'identificativo di invocazione;
  - l'evento `fase: strumento` è facoltativo (l'app lo ignora e usa `tool_start`).
- Requisiti derivati da [[adr-006-lista-passaggi]]: ogni evento `fase` DEVE essere emesso a **ogni iterazione** del ciclo (non solo la prima volta); `tool_start` e `tool_end` DEVONO condividere un **identificativo di invocazione** per essere accoppiati; ogni evento DOVREBBE portare un timestamp (ms) per calcolare le durate dei passaggi in modo coerente tra agente e app.

## Da definire
- Endpoint, metodo, schema della richiesta (ruoli dei messaggi, se includere i risultati degli strumenti dei turni precedenti).
- Schema della risposta / degli eventi.
- Timeout e comportamento in caso di modello assente.
- Versionamento del contratto (campo `version`?).
