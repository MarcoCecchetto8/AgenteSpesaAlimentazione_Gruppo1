---
tags: [contratto, rag, retrieval, agente, mcp]
stato: bozza
aggiornato: 2026-11-28
---

# Contratto risultati di `cerca_linee_guida`

**Stato `bozza`.** Proprietario: ruolo Documenti e retrieval. Lo usa il ruolo Agente e strumenti (che chiama lo strumento e inoltra le fonti all'app nell'evento `sources` di [[contratto-app-agente]]). Va documentato nel README (COM-10). Le parti marcate **[proposta]** sono state scritte dal ruolo Applicazione per sbloccare il lavoro: il ruolo Documenti e retrieval le conferma o le cambia, avvisa il ruolo Agente e porta il file a `accettata`.

## Strumento MCP
- Nome: `cerca_linee_guida` (esatto, come da traccia).
- **[proposta]** Esposto dal server MCP `mcp-linee-guida` in `rag/` ([[adr-007-monorepo]], DA-12).
- Parametri (C-T01):
  | Parametro | Tipo | Obbligatorio | Note |
  |---|---|---|---|
  | `query` | string | sì | domanda in linguaggio naturale, in italiano |
  | `direttiva` | string | no | filtro (C-D04); valori ammessi = elenco pubblicato sotto, ripetuto nella descrizione dello strumento perché il modello li conosca. Un numero (`6`) inviato dal modello si converte in stringa, non si rifiuta: con `FastMCP` la validazione (pydantic v2) avviene prima della funzione e rifiuta un intero per un campo `str`, quindi annotare il parametro come `str | int` (o equivalente) e convertire nel codice |
  | `k` | integer | no | **[proposta]** default 4, minimo 1, massimo 10 |

## Campi obbligatori per ogni risultato (da C-T01 e C-D03)
| Campo | Tipo | Note |
|---|---|---|
| `testo` | string | contenuto del chunk, ripulito (niente intestazioni o piè di pagina del PDF) |
| `documento` | string | titolo del documento (es. `"Linee guida per una sana alimentazione (CREA 2018)"`). **Obbligatorio per l'app**: nell'evento `sources` è l'unico campo non facoltativo e, se manca, l'app scarta tutte le fonti del turno. Necessario anche se si aggiunge il Dossier (C-D02) |
| `direttiva` | string | **[proposta]** numero della direttiva come stringa nuda (`"6"`), uguale al valore usato nel filtro |
| `sezione` | string | titolo della sezione all'interno della direttiva |
| `pagina` | integer | **[proposta]** pagina **del file PDF**, a partire da 1 (non il numero stampato), così `url` può puntare a `…pdf#page=N`; documentata nel README |
| `punteggio` | number | **[proposta]** similarità coseno così come la restituisce il database (intervallo teorico `[-1, 1]`), **più alto = più pertinente**. Se il database restituisce una distanza (es. Chroma), convertirla in `1 - distanza` prima di restituirla. La soglia si esprime sulla stessa scala |

## Campi aggiuntivi [proposta]
| Campo | Tipo | Motivo |
|---|---|---|
| `chunk_id` | string | identificativo **stabile** tra due ingestion dello stesso PDF (es. `crea2018-d06-p112-02`): permette all'agente di verificare che ogni fonte citata sia nei risultati (COM-05) |
| `direttiva_titolo` | string | titolo leggibile della direttiva, utile al modello per scrivere la risposta |
| `url` | string \| null | collegamento **assoluto** (`https://…`) alla fonte, mostrato in UI-05 «ove disponibile»; finisce direttamente nel link dell'interfaccia, quindi mai un percorso del container |

## Forma della risposta [proposta]
Risultato pertinente:
```json
{"esito": "ok", "query": "quante volte mangiare dolci", "direttiva": null,
 "risultati": [{"chunk_id": "crea2018-d06-p112-02", "documento": "Linee guida per una sana alimentazione (CREA 2018)",
                "direttiva": "6", "direttiva_titolo": "…", "sezione": "…", "pagina": 112,
                "punteggio": 0.83, "url": null, "testo": "…"}]}
```
(valori di esempio: numeri e titoli veri delle direttive vanno presi dal PDF)
Nessun risultato pertinente (C-T01) — **non** è un errore tecnico:
```json
{"esito": "vuoto", "query": "…", "direttiva": "6", "risultati": [], "motivo": "Nessun passaggio delle linee guida supera la soglia di pertinenza."}
```
I risultati sono ordinati per `punteggio` decrescente; quelli sotto la soglia `SOGLIA_PERTINENZA` (variabile d'ambiente, valore da calibrare sui casi di prova e scritto nel README) non vengono restituiti.

## Errori [proposta]
Gli errori tecnici sono risultati MCP con `isError: true` e un testo JSON `{"codice": "...", "messaggio": "..."}` in italiano (con `FastMCP`: restituire esplicitamente un `CallToolResult(isError=True, ...)`; un'eccezione sollevata verrebbe avvolta in un testo non JSON). Gli errori di validazione dei parametri prodotti dall'SDK prima della funzione arrivano come testo libero: l'agente DEVE gestire anche quelli come errore.
| Codice | Quando |
|---|---|
| `direttiva_inesistente` | il filtro non è nell'elenco; il messaggio elenca i valori ammessi |
| `parametri_non_validi` | `query` vuota, `k` fuori intervallo |
| `indice_non_pronto` | l'ingestion non è ancora stata eseguita o la collezione è vuota |
| `embedding_non_disponibile` | il servizio di embedding (es. LM Studio) non risponde |
| `database_non_raggiungibile` | il database vettoriale non risponde |

L'agente traduce un errore tecnico in `tool_end` con `esito: "errore"` e un esito vuoto in `esito: "vuoto"` ([[contratto-app-agente]]); in entrambi i casi la risposta dichiara che l'informazione non è disponibile (COM-06, TC-04, TC-05).

## Valori ammessi di `direttiva`
Da compilare dal ruolo Documenti e retrieval dopo l'estrazione dell'indice del PDF: tabella `direttiva` (stringa nuda) → `direttiva_titolo`. Finché la tabella manca, il filtro non è utilizzabile in modo affidabile dall'agente.

## Dalla ricerca all'interfaccia
L'agente inoltra all'app solo risultati realmente restituiti nel turno (COM-05), senza duplicati, mappando i campi così: `documento` → `documento` (obbligatorio), `direttiva` → `direttiva`, `sezione` → `sezione`, `pagina` → `pagina` (intero), `url` → `url`, `chunk_id` → `chunk_id`. Valori nudi e tipi esatti (`direttiva`, `sezione`, `url`, `chunk_id` stringhe o `null`, `pagina` intero): l'interfaccia scrive da sola «Fonte: {documento} · direttiva N · sezione … · pagina N» e un collegamento «link» quando `url` non è `null` (mai inviare `""`).
