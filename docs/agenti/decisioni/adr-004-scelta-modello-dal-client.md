---
tags: [adr, decisione, modello, lm-studio, streaming, applicazione, agente]
stato: accettata
aggiornato: 2026-11-27
---

# ADR-004 — Modello scelto dall'utente nell'interfaccia, thinking opzionale, streaming sempre attivo

## Decisione (dell'utente)
1. Il **modello non è fisso**: l'interfaccia chiede all'agente l'elenco dei modelli installati in LM Studio e l'utente sceglie quale usare.
2. Se il modello supporta il **ragionamento (thinking)**, l'utente può impostarne l'**intensità** (reasoning effort); il thinking viene mostrato in streaming. Se il modello non lo supporta, il controllo e il riquadro del thinking non compaiono.
3. Lo **streaming della risposta è sempre attivo**, per tutti i modelli (UI-E01 diventa obbligatorio per questo progetto).
4. Durante l'elaborazione l'interfaccia mostra la **fase corrente** (caricamento modello, lettura del prompt, ragionamento, uso strumenti, scrittura). Il dettaglio visivo è da progettare (vedi [[domande-aperte]] DA-07).

> **Aggiornamento 2026-11-27:** il punto 2 (livelli di ragionamento) è modificato da [[adr-010-quattro-livelli-pensiero]]: l'interfaccia offre sempre off/bassa/media/alta ai modelli che ragionano.
> **Aggiornamento 2026-11-30 (proposta):** [[adr-021-embedding-lm-studio-bge-m3]] propone che anche il server `mcp-linee-guida` chiami LM Studio, solo per gli embedding (`/v1/embeddings`).

## Base tecnica (verificata sulla documentazione LM Studio il 2026-11-24)
- `GET /api/v1/models` (REST API nativa di LM Studio, rilasciata con la 0.4.0) restituisce per ogni modello:
  - `loaded_instances`: array vuoto se il modello non è caricato in memoria → permette di prevedere la fase "caricamento modello";
  - `capabilities.trained_for_tool_use`: se il modello è addestrato a chiamare strumenti;
  - `capabilities.reasoning`: con `allowed_options` e `default` → determina se e quali livelli di thinking offrire;
  - `capabilities` è **assente per i modelli di embedding** → vanno esclusi dall'elenco.
- `POST /v1/chat/completions` (OpenAI-compatibile) accetta `reasoning_effort` da **LM Studio 0.4.8**.
- In streaming il thinking arriva in un campo separato dal testo; il nome del campo **varia** per modello e versione (`delta.reasoning` per gpt-oss, `reasoning_content` per altri, oppure tag `<think>` nel testo se l'opzione di separazione non è attiva).

## Conseguenze (vincolanti)
- **Prerequisito README**: LM Studio **≥ 0.4.8** (deve valere anche sulla macchina di verifica, CONS-06a).
- Proprietà delle chiamate:
  - il **servizio agente** è l'unico componente che parla con LM Studio: espone l'elenco modelli già filtrato e normalizzato e **normalizza il thinking** in un unico tipo di evento, qualunque sia il campo d'origine;
  - il **backend app** fa da proxy verso il browser (il browser non chiama mai l'agente o LM Studio direttamente).
- **Persistenza del thinking** (decisione dell'utente del 2026-11-24): il thinking prodotto durante una risposta DEVE essere **salvato nel DB conversazioni** insieme al messaggio dell'assistente (campo testo separato dal contenuto della risposta, NULL se il modello non ragiona). In UI è mostrato **comprimibile**: aperto e in scorrimento durante lo streaming, **chiuso per impostazione predefinita** quando si riapre una conversazione. **Aggiornamento:** la presentazione e il modello di persistenza sono ora definiti da [[adr-006-lista-passaggi]] (il thinking è salvato per passaggio, non in un campo unico). Se una risposta viene interrotta da un errore, il thinking parziale ricevuto fino a quel momento DOVREBBE comunque essere salvato (utile per diagnosticare i casi di prova falliti).
- Il thinking **non DEVE essere reinviato al modello** nei turni successivi (raccomandazione dei fornitori di modelli di ragionamento): l'app lo può salvare per mostrarlo, ma la cronologia inviata all'agente contiene solo i testi utente/assistente (vedi [[adr-002-agente-http-stateless]]).
- **Ambito della scelta: per conversazione** (decisione dell'utente del 2026-11-24).
  - Il DB conversazioni DEVE memorizzare il modello (e il livello di ragionamento) associato a ciascuna conversazione; riaprendo una conversazione il selettore mostra quel modello.
  - Il modello **può essere cambiato a metà conversazione** (decisione dell'utente del 2026-11-24). Il cambio aggiorna il modello corrente della conversazione e vale dal messaggio successivo; la cronologia inviata all'agente resta la stessa, indipendentemente dal modello che ha prodotto le risposte precedenti.
  - Ogni messaggio dell'assistente memorizza **il modello e il livello di ragionamento effettivamente usati** e le metriche (TTFT, token/s). Serve per il cambio a metà conversazione e per il rapporto di valutazione (CONS-04). La UI DOVREBBE mostrare il modello sotto ogni risposta (insieme alle metriche).
  - Una nuova conversazione parte con il modello dell'ultima conversazione usata.
  - Se il modello salvato non è più installato in LM Studio: la conversazione resta leggibile, il selettore mostra un avviso ("modello non più disponibile") e l'invio è bloccato finché l'utente non sceglie un altro modello.
  - (Le tre regole precedenti sono state proposte da Claude e non contestate dall'utente.)
- **Modelli senza strumenti** (`trained_for_tool_use = false`), decisione dell'utente del 2026-11-24:
  - compaiono nell'elenco ma **disattivati** (stile visivamente attenuato, non selezionabili);
  - il motivo NON è sempre visibile: compare **solo quando l'utente preme sul modello disattivato**, con un testo del tipo *"Disattivato: il modello non supporta il tool calling, necessario per cercare prodotti e linee guida."*;
  - nota implementativa: un elemento HTML con attributo `disabled` non riceve eventi di click → usare `aria-disabled="true"` + gestione del click che mostra il messaggio e non cambia la selezione; il messaggio DEVE essere raggiungibile anche da tastiera (Invio/Spazio sull'elemento).
  - motivazione: senza tool calling l'agente non può invocare `cerca_prodotto`, `verifica_allergeni`, `cerca_linee_guida`; TC-02 e TC-03 fallirebbero.
- Il primo messaggio verso un modello non caricato può impiegare decine di secondi (caricamento JIT): il timeout del backend app verso l'agente DEVE tenerne conto.

## Fonti
- https://lmstudio.ai/docs/developer/rest/list
- https://lmstudio.ai/docs/developer/rest
- https://lmstudio.ai/changelog/lmstudio/lmstudio-v0.4.8
- https://lmstudio.ai/blog/lmstudio-v0.3.23
- https://lmstudio.ai/blog/lmstudio-v0.3.9
