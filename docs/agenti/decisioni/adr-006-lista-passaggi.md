---
tags: [adr, decisione, applicazione, interfaccia, streaming]
stato: accettata
aggiornato: 2026-11-24
---

# ADR-006 — Lista dei passaggi: un unico elemento per fasi, ragionamento e strumenti

Scelta dall'utente il 2026-11-24 tra tre bozzetti (riga di stato / **lista di passaggi** / blocchi cronologici), nella versione rifinita "B v2". **Sostituisce** il riquadro separato del thinking descritto in [[adr-004-scelta-modello-dal-client]] e il pannello separato "Strumenti utilizzati" di [[adr-005-funzionalita-interfaccia]] (punto 1): il contenuto richiesto resta identico, cambia solo la presentazione.

## Comportamento

### Durante l'elaborazione
- Dentro il fumetto dell'assistente compare una **lista verticale di passaggi**, che si allunga man mano che arrivano gli eventi `fase`, `thinking_delta`, `tool_start`, `tool_end` di [[contratto-app-agente]].
- Tipi di passaggio e relativa etichetta:
  | Passaggio | Etichetta | Origine |
  |---|---|---|
  | caricamento modello | "Caricamento modello" | evento `fase: caricamento_modello` (solo se il modello non era caricato) |
  | lettura prompt | "Lettura domanda" | evento `fase: lettura_prompt` |
  | ragionamento | "Ragionamento" | evento `fase: ragionamento` + `thinking_delta` (solo se il modello ragiona) |
  | strumento | "`nome_strumento` · argomento principale" (es. `cerca_prodotto · «Oro Saiwa»`) | `tool_start` / `tool_end` |
  | scrittura | "Scrittura risposta" | evento `fase: scrittura` + `text_delta` |
- Ogni passaggio concluso mostra **spunta e durata**; il passaggio in corso ha un indicatore animato e un cronometro; il passaggio "Scrittura risposta" è mostrato come atteso (grigio) finché non inizia.
- Il ciclo dell'agente produce **più passaggi "Ragionamento"** alternati agli strumenti: ogni iterazione è un passaggio distinto, in ordine cronologico.
- **Il passaggio di ragionamento in corso è espanso automaticamente** e mostra il testo del thinking in streaming; quando il passaggio termina si **richiude da solo**. (Soddisfa il requisito dell'utente di vedere il thinking in streaming.)
- Il testo della risposta compare in streaming sotto la lista.

### A risposta terminata
- La lista si comprime in una **riga riassuntiva**: "N passaggi · M strumenti · durata totale". Cliccandola si riapre.
- Ogni riga è a sua volta espandibile:
  - riga di ragionamento → testo del thinking salvato;
  - riga di strumento → argomenti (JSON), esito (successo / errore / vuoto + messaggio o sintesi del risultato), durata in ms (UI-06).
- Riaprendo una conversazione, la lista è **chiusa** per ogni risposta.
- In fondo alla risposta, riga di metriche: modello, livello di ragionamento (se presente), primo token, token/s, durata totale.
- Se la risposta termina con un errore, la lista resta visibile con il passaggio fallito marcato in errore, seguita dal messaggio di errore (UI-P03).

## Conseguenze sul DB conversazioni
- I passaggi DEVONO essere salvati **in ordine**, associati al messaggio dell'assistente, con: tipo, etichetta/nome strumento, inizio e durata, contenuto (testo del thinking oppure argomenti + esito dello strumento), stato (ok / errore).
- Questo sostituisce un campo unico "thinking" sul messaggio: il thinking è distribuito sui passaggi di tipo ragionamento.

## Motivazione
- Mostra le fasi del ciclo dell'agente (COM-02) in modo leggibile.
- Un solo elemento comprimibile invece di tre (thinking, strumenti, stato): interfaccia più semplice e un solo modello dati.

Bozzetto di riferimento: `.superpowers/brainstorm/*/content/fasi-attesa-b-v2.html` (non versionato).
