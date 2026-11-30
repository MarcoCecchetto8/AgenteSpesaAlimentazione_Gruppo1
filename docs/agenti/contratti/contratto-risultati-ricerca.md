---
tags: [contratto, rag, retrieval, agente, mcp]
stato: proposta
aggiornato: 2026-11-30
---

# Contratto risultati di `cerca_linee_guida`

**Stato `proposta`.** Proprietario: ruolo Documenti e retrieval. Lo usa il ruolo Agente e strumenti, che chiama lo strumento e inoltra le fonti all'app nell'evento `sources` di [[contratto-app-agente]]. Va documentato nel README (COM-10).

Questa versione (2026-11-30) è la proposta del ruolo Documenti e retrieval: conferma le parti che la versione precedente marcava **[proposta]** (scritte dal ruolo Applicazione) e le completa con i valori misurati. Diventa `accettata` quando il gruppo la approva; fino ad allora il ruolo Agente PUÒ già costruire su questa forma, sapendo che può ancora cambiare. Decisioni collegate: [[adr-020-database-vettoriale-chroma]], [[adr-021-embedding-lm-studio-bge-m3]], [[adr-022-trasporto-mcp-linee-guida]], [[adr-023-chunking-e-valutazione-rag]].
**Conferma del ruolo Agente e strumenti (2026-11-30):** URL, nome dello strumento, parametri, forma dei risultati e codici d'errore sono confermati così come sono (richiesta di [[adr-022-trasporto-mcp-linee-guida]] § Conseguenze). L'agente costruisce le etichette delle citazioni `[direttiva N, pag. P]` dai campi `direttiva` e `pagina` ([[adr-018-fonti-dalle-citazioni]]): nessuna modifica richiesta al contratto. Manca l'approvazione del gruppo.

## Strumento MCP
- Nome: `cerca_linee_guida` (esatto, come da traccia, C-T01).
- Esposto dal server MCP `mcp-linee-guida` in `rag/`, trasporto Streamable HTTP, URL interno `http://mcp-linee-guida:8002/mcp` ([[adr-022-trasporto-mcp-linee-guida]], DA-12).
- Parametri (C-T01), in quest'ordine (l'interfaccia mostra nell'etichetta del passaggio il primo valore di testo, quindi la domanda):

  | Parametro | Tipo | Obbligatorio | Regole |
  |---|---|---|---|
  | `query` | string | sì | domanda in linguaggio naturale, in italiano. DEVE contenere almeno un carattere diverso da spazio, altrimenti errore `parametri_non_validi` |
  | `direttiva` | string | no | filtro (C-D04). Se presente DEVE essere uno dei valori della tabella [§ Valori ammessi di `direttiva`](#valori-ammessi-di-direttiva), altrimenti errore `direttiva_inesistente`. Un numero (`6`) inviato dal modello DEVE essere convertito in stringa (`"6"`), non rifiutato: con `FastMCP` la validazione (pydantic v2) avviene prima della funzione e rifiuterebbe un intero per un campo `str`, quindi il parametro è annotato `str \| int` e convertito nel codice |
  | `k` | integer | no | numero massimo di risultati. Default **4**, minimo **1**, massimo **10**. Un valore fuori intervallo o non intero è un errore `parametri_non_validi` (non viene corretto in silenzio) |

## Campi di ogni risultato
Obbligatori (da C-T01 e C-D03):

| Campo | Tipo | Garanzia |
|---|---|---|
| `testo` | string | contenuto del chunk, ripulito (niente intestazioni, piè di pagina o numeri di pagina del PDF). Il fornitore NON DEVE generarlo né riassumerlo. Le righe delle tabelle del PDF sono nella forma «Tabella N.N – titolo — colonna: valore \| colonna: valore.» |
| `documento` | string | titolo del documento, sempre `"Linee guida per una sana alimentazione (CREA 2018)"`. **Obbligatorio per l'app**: nell'evento `sources` è l'unico campo non facoltativo e, se manca, l'app scarta tutte le fonti del turno |
| `direttiva` | string | numero della direttiva come **stringa nuda** (`"6"`), uguale ai valori del filtro; `"0"` = introduzione e premesse |
| `sezione` | string | titolo della sezione dentro la direttiva. Nella direttiva 10 le sezioni generiche sono precedute dal sottocapitolo (es. `"Menopausa › Come comportarsi"`); le righe di tabella hanno come sezione il titolo breve della tabella (es. `"Tabella 7.1 – Le fonti “nascoste” di sale"`) |
| `pagina` | integer | pagina **del file PDF**, a partire da **1** (non il numero stampato). Nel PDF CREA 2018 il numero stampato in testa alla pagina è **`pagina - 1`** (es. `pagina` 92 = pagina stampata 91). Il README DEVE spiegarlo, perché chi consulta la copia cartacea cerca il numero stampato |
| `punteggio` | number | similarità coseno tra domanda e chunk, `1 - distanza` coseno restituita da Chroma, **senza arrotondamento**; intervallo teorico `[-1, 1]`, più alto = più pertinente. La soglia si esprime sulla stessa scala |

Aggiuntivi, sempre presenti (il consumatore PUÒ ignorarli):

| Campo | Tipo | Garanzia |
|---|---|---|
| `chunk_id` | string | identificativo **stabile** tra due ingestion dello stesso PDF con lo stesso codice: `crea2018-dNN-pNNN-NN` (direttiva a due cifre, pagina del file PDF a tre cifre, posizione del chunk nella pagina a due cifre, es. `crea2018-d06-p092-00`). Permette all'agente di verificare che ogni fonte citata sia nei risultati (COM-05) |
| `direttiva_titolo` | string | titolo leggibile della direttiva, dalla tabella sotto |
| `url` | string \| null | collegamento **assoluto** al PDF alla pagina del passaggio: `https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf#page={pagina}`. Mai un percorso del container, mai `""` |

## Forma della risposta
Risultato pertinente (`esito: "ok"`): almeno un passaggio supera la soglia.
```json
{"esito": "ok", "query": "Con quale frequenza è opportuno consumare dolci?", "direttiva": null,
 "risultati": [{"chunk_id": "crea2018-d06-p092-00", "documento": "Linee guida per una sana alimentazione (CREA 2018)",
                "direttiva": "6", "direttiva_titolo": "Zuccheri, dolci e bevande zuccherate: meno è meglio",
                "sezione": "Come comportarsi", "pagina": 92, "punteggio": 0.6612,
                "url": "https://www.crea.gov.it/documents/59764/0/LINEE-GUIDA+DEFINITIVO.pdf#page=92",
                "testo": "• Modera il consumo di alimenti e bevande dolci nella giornata, …"}]}
```
(valori di esempio: forma e tipi sono vincolanti, i numeri reali dipendono dall'indice)
Nessun risultato pertinente (`esito: "vuoto"`, C-T01) — **non** è un errore tecnico:
```json
{"esito": "vuoto", "query": "Qual è la ricetta della carbonara?", "direttiva": null, "risultati": [],
 "motivo": "Nessun passaggio delle linee guida supera la soglia di pertinenza."}
```
- `query` e `direttiva` ripetono i parametri ricevuti (`direttiva` già convertita in stringa, `null` se assente).
- I risultati DEVONO essere ordinati per `punteggio` decrescente, al massimo `k`.
- Un filtro valido che non trova passaggi pertinenti dà `esito: "vuoto"` (non un errore).

## Soglia di pertinenza
- I passaggi con `punteggio` inferiore a `SOGLIA_PERTINENZA` NON DEVONO essere restituiti; il confronto avviene sul valore esatto.
- `SOGLIA_PERTINENZA` è una variabile d'ambiente del servizio `mcp-linee-guida`; valore proposto **0.607**, sulla scala del `punteggio`, con il modello `text-embedding-bge-m3` ([[adr-021-embedding-lm-studio-bge-m3]]).
- È calibrata sulle tre liste di valutazione congelate ([[adr-023-chunking-e-valutazione-rag]]): 23 domande pertinenti e 17 fuori tema. Con 0.607 nessuna domanda pertinente viene scartata e 2 fuori tema "vicine" su 17 vengono accettate.
- **Limite**: nessuna soglia separa del tutto pertinenti e fuori tema. La domanda fuori tema più alta (G06, «Quanti passi al giorno bisogna fare per stare in forma?», punteggio 0.661) supera 20 domande pertinenti su 23. La soglia da sola NON basta a rifiutare le domande fuori tema "vicine".
- Cambiando modello di embedding la soglia DEVE essere ricalibrata.

## Errori
Gli errori tecnici sono risultati MCP con **`isError: true`** e un testo JSON `{"codice": "...", "messaggio": "..."}` in italiano. Con `FastMCP` il server DEVE restituire esplicitamente un `CallToolResult(isError=True, ...)`: un'eccezione sollevata verrebbe avvolta in un testo non JSON. Gli errori di validazione dei parametri prodotti dall'SDK prima della funzione arrivano come testo libero: l'agente DEVE gestire anche quelli come errore.

| Codice | Quando |
|---|---|
| `direttiva_inesistente` | il filtro non è nella tabella dei valori ammessi; il `messaggio` DEVE elencare i valori ammessi |
| `parametri_non_validi` | `query` vuota o di soli spazi; `k` fuori da 1–10 o non intero |
| `indice_non_pronto` | l'ingestion non è ancora stata eseguita o la collezione è vuota; **anche** quando l'indice è stato creato con un modello di embedding diverso da quello configurato (vettori non confrontabili): il `messaggio` dice di rifare l'ingestion |
| `embedding_non_disponibile` | il servizio di embedding (LM Studio) non risponde o il modello non è caricato; la risposta arriva entro circa 15 s, senza tentativi ripetuti |
| `database_non_raggiungibile` | il database vettoriale (Chroma) non risponde |

L'agente traduce un errore tecnico in `tool_end` con `esito: "errore"` e un esito vuoto in `esito: "vuoto"` ([[contratto-app-agente]]); in entrambi i casi la risposta dichiara che l'informazione non è disponibile (COM-06, TC-04, TC-05).

## Valori ammessi di `direttiva`
Stringhe, da `"0"` a `"13"`. La descrizione dello strumento DEVE ripetere questa tabella, perché il modello usi i valori giusti (e non «zuccheri» o «Direttiva 6»).

| `direttiva` | `direttiva_titolo` | Note |
|---|---|---|
| `"0"` | Introduzione | **0 = Introduzione e premesse (non è una direttiva CREA)** |
| `"1"` | Controlla il peso e mantieniti sempre attivo | |
| `"2"` | Più frutta e verdura | |
| `"3"` | Più cereali integrali e legumi | |
| `"4"` | Bevi ogni giorno acqua in abbondanza | |
| `"5"` | Grassi: scegli quali e limita la quantità | |
| `"6"` | Zuccheri, dolci e bevande zuccherate: meno è meglio | |
| `"7"` | Il sale? Meno è meglio | |
| `"8"` | Bevande alcoliche: il meno possibile | |
| `"9"` | Varia la tua alimentazione: come e perché | |
| `"10"` | Consigli speciali per... | gravidanza, allattamento, menopausa, lattanti, bambini, adolescenti, anziani, sportivi |
| `"11"` | Attenti alle diete e all'uso degli integratori senza basi scientifiche | |
| `"12"` | La sicurezza degli alimenti dipende anche da te | |
| `"13"` | Sostenibilità delle diete: tutti possiamo contribuire | |

## Obblighi del consumatore (ruolo Agente)
- DEVE citare documento, direttiva, sezione e pagina solo se presenti nei `risultati` ricevuti nel turno (COM-05).
- Con `esito: "vuoto"` DEVE dichiarare che le linee guida non contengono evidenze sull'argomento (COM-06, TC-04).
- Con un errore DEVE segnalare il problema all'utente senza inventare contenuti dei documenti (COM-06, TC-05).
- I passaggi con `punteggio` **poco sopra la soglia sono incerti**: prima di usare e citare un passaggio DEVE verificare che il testo risponda effettivamente alla domanda; se nessun passaggio risponde, DEVE comportarsi come con `esito: "vuoto"`.
- Quando un passaggio riguarda **i bambini o una fascia d'età** (es. le righe della Tabella 9.2 per bambini e adolescenti, o le sezioni della direttiva 10), la risposta DEVE precisare a quale fascia d'età si riferisce.
- Il **rifiuto delle domande fuori tema "vicine"** (cibo, spesa, sport non trattati dalle linee guida) spetta al **prompt dell'agente**: la ricerca può restituire passaggi sopra soglia anche per domande a cui le linee guida non rispondono (TC-07).

## Dalla ricerca all'interfaccia
L'agente inoltra all'app solo risultati realmente restituiti nel turno (COM-05), senza duplicati, mappando i campi così: `documento` → `documento` (obbligatorio), `direttiva` → `direttiva`, `sezione` → `sezione`, `pagina` → `pagina` (intero), `url` → `url`, `chunk_id` → `chunk_id`. Valori nudi e tipi esatti (`direttiva`, `sezione`, `url`, `chunk_id` stringhe o `null`, `pagina` intero): l'interfaccia scrive da sola «Fonte: {documento} · direttiva N · sezione … · pagina N» e un collegamento «link» quando `url` non è `null` (mai inviare `""`).
