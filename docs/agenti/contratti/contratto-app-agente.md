---
tags: [contratto, integrazione, applicazione, agente]
stato: bozza
aggiornato: 2026-11-27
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

## Proposta v0.1 (dall'app, da discutere con il ruolo Agente e strumenti)

Formato concreto proposto dal ruolo Applicazione, usato anche dall'agente finto (`mock_agente`) dell'app. **Non è ancora concordato**: il ruolo Agente può proporre modifiche; l'app le assorbe in un solo file (`app/backend/src/agente.rs`).

### `GET {AGENTE_URL}/health`
`200` se il servizio è attivo (non verifica LM Studio).

### `GET {AGENTE_URL}/models`
```json
{"modelli": [
  {"id": "qwen3-8b", "nome": "Qwen3 8B", "caricato": true, "supporta_strumenti": true,
   "ragionamento": {"livelli": ["low", "medium", "high"], "predefinito": "medium"}},
  {"id": "llama-3.2-3b", "nome": "Llama 3.2 3B", "caricato": false, "supporta_strumenti": true, "ragionamento": null}
]}
```
Solo modelli LLM (esclusi gli embedding). Fonte: `GET /api/v1/models` di LM Studio ([[adr-004-scelta-modello-dal-client]]).

### `POST {AGENTE_URL}/chat`
Richiesta:
```json
{"versione": "0.1", "modello": "qwen3-8b", "livello_ragionamento": "medium",
 "messaggi": [{"ruolo": "utente", "contenuto": "Sono allergico alla frutta a guscio…"}]}
```
- `messaggi`: cronologia della sola conversazione, ruoli `utente` | `assistente` **alternati** (l'app unisce messaggi utente consecutivi), senza ragionamento né risultati di strumenti.
- `livello_ragionamento`: `null` se il modello non ragiona; altrimenti uno di `off | low | medium | high` ([[adr-010-quattro-livelli-pensiero]]). L'agente traduce `off` in `reasoning_effort: "none"` per LM Studio. **Da confermare con il ruolo Agente.**

Risposta: `text/event-stream`. Nome dell'evento SSE = tipo; `data` = JSON con sempre `ts_ms`: **numero intero** (millisecondi dall'epoca Unix), **obbligatorio in ogni evento**. L'agente DEVE convertirlo in intero (Python: `int(time.time() * 1000)`). Per robustezza l'app accetta anche un decimale (lo tronca) e, se `ts_ms` manca, usa l'istante di ricezione.

| Evento | `data` (oltre a `ts_ms`) | Note |
|---|---|---|
| `fase` | `{"fase": "caricamento_modello" \| "lettura_prompt" \| "ragionamento" \| "strumento" \| "scrittura"}` | a **ogni** iterazione del ciclo; `strumento` facoltativo |
| `thinking_delta` | `{"testo": "..."}` | ragionamento **e** testo intermedio del modello prima di chiamare strumenti |
| `text_delta` | `{"testo": "..."}` | **solo** la risposta finale |
| `tool_start` | `{"invocazione_id": "...", "nome": "verifica_allergeni", "argomenti": {...}}` | più strumenti possono essere aperti insieme |
| `tool_end` | `{"invocazione_id": "...", "nome": "...", "esito": "ok" \| "errore" \| "vuoto", "risultato_sintesi": "...", "errore": "..."}` | un fallimento recuperabile è `esito: "errore"`, **non** un evento `error` |
| `sources` | `{"fonti": [{"documento": "...", "direttiva": "...", "sezione": "...", "pagina": 12, "url": null, "chunk_id": "..."}]}` | solo fonti presenti nei risultati di `cerca_linee_guida` (COM-05) |
| `metrics` | `{"ttft_ms": 4100, "token_al_secondo": 23.5, "token_generati": 412, "durata_ms": 18200}` | misurate dall'agente verso LM Studio (proposta DA-16) |
| `error` | `{"codice": "...", "messaggio": "..."}` | errore **fatale** del turno (es. LM Studio spento); messaggio in italiano |
| `done` | `{}` | ultimo evento |

## Da definire
- Endpoint, metodo, schema della richiesta (ruoli dei messaggi, se includere i risultati degli strumenti dei turni precedenti).
- Schema della risposta / degli eventi.
- Timeout e comportamento in caso di modello assente.
- Versionamento del contratto (campo `version`?).
