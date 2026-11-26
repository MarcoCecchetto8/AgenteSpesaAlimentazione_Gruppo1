---
tags: [contratto, rag, retrieval, ricerca]
stato: proposta
aggiornato: 2026-11-26
---

# Contratto: risultati di `cerca_linee_guida`

Interfaccia tra il ruolo Documenti e retrieval (fornitore) e il ruolo Agente e strumenti
(consumatore) per la ricerca nelle *Linee guida per una sana alimentazione – CREA, revisione 2018*.
Riferimenti: requisiti comuni 4–6 e Traccia C §4.4 della specifica; ruolo descritto in [[brief-ruolo-rag]].

## Firma

```python
cerca_linee_guida(query: str, direttiva: int | None = None, k: int = 5) -> dict
```

| Parametro | Tipo | Obbligatorio | Regole |
|---|---|---|---|
| `query` | stringa | sì | DEVE contenere almeno un carattere diverso da spazio. |
| `direttiva` | intero | no | Se presente DEVE essere compreso tra 0 e 13. I valori 1–13 sono le direttive CREA. Il valore **0 = Introduzione** NON è una direttiva CREA: è il capitolo introduttivo del documento, indicizzato e filtrabile come le direttive. Una stringa numerica è accettata e convertita in intero. |
| `k` | intero | no, predefinito 5 | Valori fuori da 1–10 vengono ricondotti all'intervallo; un valore non numerico vale 5. Non è un errore. |

## Risposta

```json
{ "status": "ok | nessun_risultato | errore", "messaggio": "…", "risultati": [ … ] }
```

- `status` DEVE assumere uno dei tre valori indicati.
- `messaggio` DEVE essere sempre presente: testo in italiano leggibile da una persona.
- `risultati` DEVE essere una lista: vuota se `status` è diverso da `ok`, altrimenti con 1–`k`
  passaggi in ordine di `punteggio` decrescente.

## Passaggio

| Campo | Tipo | Garanzia |
|---|---|---|
| `testo` | stringa | testo del frammento così come indicizzato; il fornitore NON DEVE generarlo né riassumerlo |
| `direttiva` | intero 0–13 | direttiva (capitolo) del frammento; 0 = Introduzione |
| `sezione` | stringa | titolo della sezione; se assente, titolo della direttiva |
| `pagina` | intero | numero di pagina **stampato** sul documento, da usare nelle citazioni |
| `punteggio` | numero (2 decimali) | similarità coseno tra domanda e frammento; più alto = più pertinente |

Campi aggiuntivi, sempre presenti: `id` (stabile tra ingestion dello stesso PDF, es. `d06_p092_c00`),
`titolo_direttiva`, `fonte` (titolo del documento), `url` (PDF aperto alla pagina del passaggio).
Il consumatore PUÒ ignorarli.

## Stati e condizioni di errore

| `status` | Condizione |
|---|---|
| `ok` | almeno un passaggio con punteggio ≥ soglia |
| `nessun_risultato` | nessun passaggio sopra la soglia, anche per effetto del filtro `direttiva` |
| `errore` | query vuota |
| `errore` | direttiva inesistente; il `messaggio` DEVE elencare le direttive valide |
| `errore` | servizio di embedding (LM Studio) non raggiungibile o modello non caricato |
| `errore` | database vettoriale non raggiungibile o indice non creato (ingestion non eseguita) |
| `errore` | indice creato con un modello di embedding diverso da quello configurato: rifare l'ingestion |

Il fornitore NON DEVE sollevare eccezioni: ogni problema DEVE essere restituito come `errore`.

## Soglia di pertinenza

- I passaggi con `punteggio` inferiore a `SOGLIA_PERTINENZA` DEVONO essere scartati.
- La soglia è configurabile da `.env` e dipende dal modello di embedding: vedi [[adr-NNN-modello-embedding]].
- Il consumatore NON DEVE presumere un valore fisso della soglia né confrontare punteggi ottenuti con modelli diversi.

## Obblighi del consumatore

- DEVE citare documento, sezione e pagina solo se presenti nei `risultati` ricevuti (requisito comune 5).
- Con `nessun_risultato` DEVE dichiarare che le Linee guida non contengono evidenze sull'argomento.
- Con `errore` DEVE segnalare il problema all'utente senza inventare contenuti dei documenti.
- DOVREBBE rifiutare le domande estranee alla traccia anche quando la ricerca restituisce `ok`:
  la soglia da sola non basta a escluderle (vedi [[adr-NNN-modello-embedding]]).
- I passaggi con `punteggio` poco sopra la soglia sono **incerti**: la valutazione mostra domande fuori tema
  "vicine" con punteggi fino a 0.66, cioè sopra la soglia e sopra molti passaggi pertinenti. Prima di usare e
  citare un passaggio, il consumatore DEVE verificare che il suo testo risponda effettivamente alla domanda;
  se nessun passaggio risponde, DEVE comportarsi come per `nessun_risultato`.

## Modalità di invocazione

Ancora da decidere: import Python, server MCP dedicato o servizio HTTP. Vedi [[domande-aperte]].

## Esempio

```json
{
  "status": "ok",
  "messaggio": "1 passaggio trovato.",
  "risultati": [{
    "id": "d06_p092_c00",
    "testo": "• Modera il consumo di alimenti e bevande dolci nella giornata, …",
    "direttiva": 6,
    "titolo_direttiva": "Zuccheri, dolci e bevande zuccherate: meno è meglio",
    "sezione": "Come comportarsi",
    "pagina": 91,
    "punteggio": 0.74,
    "fonte": "Linee guida per una sana alimentazione - CREA, revisione 2018",
    "url": "https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf#page=92"
  }]
}
```
