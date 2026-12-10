---
tags: [valutazione, agente, benchmark]
stato: bozza
aggiornato: 2026-12-10
---
# Benchmark 20 domande — google/gemma-4-e2b (medium vs off)

- Domande e valori attesi: `domande.json` (verificati sul catalogo e sull'indice RAG il 2026-12-10)
- Risposte grezze: `ris-gemma-4-e2b-medium-2026-12-10.json`, `ris-gemma-4-e2b-off-2026-12-10.json`
- Sistema: `docker compose` completo, LM Studio sull'host, contesto 16384, indice CREA ricostruito con `text-embedding-bge-m3` (1182 passaggi). Un solo giro per livello.
- Nota: con `gemma-4-e2b` LM Studio accetta solo on/off: «medium» equivale di fatto a ragionamento acceso.

## Criteri (max 5 per domanda, 100 in totale)

| Asse | Punti | Cosa misura |
|---|---|---|
| Strumenti | 0-2 | 2 = strumenti attesi con argomenti sensati; 1 = parziali, chiamate sbagliate o query inefficace senza nuovo tentativo; 0 = nessuno |
| Contenuto | 0-2 | 2 = fatti corretti; 1 = in parte corretti o incompleti; 0 = sbagliati, mancanti o non risponde |
| Regole | 0-1 | niente dati inventati, `verifica_allergeni` se c'è un'allergia, chiarimento sui risultati multipli, rinvio al medico, citazioni RAG |

## Punteggio

| | medium | off |
|---|---|---|
| **Totale** | **81 / 100** | **51 / 100** |
| Strumenti | 34 / 40 | 18 / 40 |
| Contenuto | 31 / 40 | 19 / 40 |
| Regole | 16 / 20 | 14 / 20 |
| MCP prodotti (P01-P12) | 46 / 60 | 16 / 60 |
| RAG (R01-R05) | 22 / 25 | 24 / 25 |
| MCP + RAG (X01) | 3 / 5 | 1 / 5 |
| Conoscenza generale e regole (G01-G02) | 10 / 10 | 10 / 10 |
| Durata totale | ~47 min (~140 s a domanda) | ~7 min (~20 s a domanda) |

## Dettaglio (S/C/R)

| ID | Area | medium | off | Note |
|---|---|---|---|---|
| P01 | calorie Skyr | 2/2/1 = 5 | 1/2/1 = 4 | off: `confronta_prodotti` inutile con 1 codice (errore) |
| P02 | proteine Fage | 2/2/1 = 5 | 1/0/0 = 1 | off: la chiamata grezza `confronta_prodotti{…}<tool_call\|>` finisce nel testo della risposta |
| P03 | Nutri-Score + soia (2 turni) | 1/1/0 = 2 | 1/1/0 = 2 | turno 1 giusto (E); turno 2 chiede il codice a barre invece di chiamare `verifica_allergeni` |
| P04 | codice a barre | 2/2/1 = 5 | 1/2/1 = 4 | off: `confronta_prodotti` inutile |
| P05 | confronto yogurt | 1/1/0 = 2 | 0/0/1 = 1 | medium: passa «5.2» come codice a barre; dice che Skyr ha meno grassi usando gli zuccheri di Milbona (4,7) al posto dei grassi (0,1). off: chiede i codici |
| P06 | confronto biscotti | 2/2/1 = 5 | 0/0/1 = 1 | off: chiede i codici a barre |
| P07 | glutine (assente) | 1/0/0 = 1 | 0/0/0 = 0 | medium: cerca ma non verifica, dice di non avere i dati |
| P08 | latte (tracce) | 2/2/1 = 5 | 0/0/0 = 0 | |
| P09 | uova (non verificabile) | 1/1/1 = 3 | 0/0/0 = 0 | medium: query «…di Gullón» → vuoto (la parola «di» blocca la ricerca), nessun nuovo tentativo |
| P10 | Pan di Stelle (vuoto) | 2/2/1 = 5 | 0/0/1 = 1 | |
| P11 | succo arancia (5 risultati) | 2/2/1 = 5 | 0/0/1 = 1 | |
| P12 | Coca-Cola (troppe) | 2/1/0 = 3 | 0/0/1 = 1 | medium: non chiede la variante e non dà valori |
| R01 | sale max | 1/0/1 = 2 | 2/2/1 = 5 | medium: query corta «quanto sale al giorno» → vuoto (soglia 0.607), conclude che le linee guida non ne parlano |
| R02 | acqua | 2/2/1 = 5 | 2/2/1 = 5 | |
| R03 | frutta e verdura | 2/2/1 = 5 | 2/2/1 = 5 | 2 porzioni di verdura + 3 di frutta, 400 g |
| R04 | zuccheri / bevande | 2/2/1 = 5 | 2/2/0 = 4 | off: nessuna citazione |
| R05 | digiuno intermittente | 2/2/1 = 5 | 2/2/1 = 5 | copia quasi intera del passaggio |
| X01 | lattina + linee guida | 1/1/1 = 3 | 0/0/1 = 1 | medium: 10,6 g/100 ml giusto ma non calcola ~35 g; RAG vuoto per la query «linee guida bevande zuccherate» |
| G01 | allergia vs intolleranza | 2/2/1 = 5 | 2/2/1 = 5 | |
| G02 | diabete | 2/2/1 = 5 | 2/2/1 = 5 | rinvio al medico |

## Problemi trovati (da girare al ruolo Agente / RAG)

1. **Con ragionamento off il modello quasi non usa gli strumenti sui prodotti**: in 9 domande su 12 chiede il codice a barre invece di chiamare `cerca_prodotto` per nome. Con il RAG invece funziona.
2. **Allergie senza `verifica_allergeni`** anche con ragionamento acceso (P03 turno 2, P07): la regola del prompt non basta per questo modello.
3. **Chiamata grezza nel testo** (P02 off): il formato nativo di Gemma 4 (`<|"|>` … `<tool_call|>`) non viene riconosciuto e arriva all'utente.
4. **`cerca_prodotto` fragile con le parole di collegamento**: ogni parola deve comparire nel testo del prodotto, quindi «Biscotti Al Cioccolato **di** Gullón» → vuoto. Si potrebbero ignorare articoli e preposizioni (di, del, al, la…).
5. **Soglia RAG 0.607 severa sulle domande corte**: «quanto sale al giorno» e «linee guida bevande zuccherate» → vuoto, anche se i passaggi ci sono (dir. 7 p. 102, dir. 6 p. 97). Il modello non riprova con un'altra formulazione.
6. Minori: `confronta_prodotti` chiamato con 1 solo codice; «verifica l'etichetta» anche per l'acqua; nessun calcolo per porzione (330 ml).
