---
tags: [panoramica, umani, studio]
stato: bozza
aggiornato: 2026-11-24
---

# Panoramica del progetto

## Cosa costruiamo
Un **assistente che chatta** e aiuta a scegliere prodotti alimentari confezionati. Sa fare tre cose (dettagli: [[requisiti-traccia-c]]):

1. **Confrontare prodotti**: valori nutrizionali e Nutri-Score (es. due biscotti a confronto).
2. **Controllare gli allergeni**: se ho detto "sono allergico alla frutta a guscio", verifica ogni prodotto.
3. **Rispondere su come mangiare sano**, citando le *Linee guida CREA 2018* con capitolo e pagina.

La cosa importante è che **il modello non deve inventare**. I dati sui prodotti arrivano da un catalogo vero, le regole sull'alimentazione da un documento vero, e se l'informazione manca l'assistente deve dirlo.

## I pezzi e chi li fa

| Pezzo | Cosa fa, in parole semplici | Chi |
|---|---|---|
| **Interfaccia web** (React) | la pagina con la lista delle chat a sinistra e la chat a destra | Applicazione (tu) |
| **Backend** (Rust) | il "centralino": salva i messaggi, li passa all'agente, salva la risposta | Applicazione (tu) |
| **DB conversazioni** (SQLite) | il quaderno dove sono scritte tutte le chat | Applicazione (tu) |
| **Agente** (Python + LangGraph) | il "cervello": decide quali strumenti usare e scrive la risposta | compagno Agente |
| **Server MCP** | la "cassetta degli attrezzi" dell'agente: cerca prodotti, verifica allergeni, cerca nelle linee guida | compagno Agente |
| **RAG** (DB vettoriale) | la "biblioteca": le linee guida tagliate a pezzetti e cercabili per significato | compagno Documenti |
| **LM Studio** | il modello linguistico che gira sul PC | — |

Schema tecnico completo: [[architettura]].

## Il viaggio di una domanda
Prendiamo l'esempio della traccia: *«Sono allergico alla frutta a guscio: quale di questi due biscotti posso acquistare? Con quale frequenza è opportuno consumare dolci?»*

1. **Browser**: scrivi e premi Invio. Il pulsante si blocca e compare l'indicatore di attesa (UI-04).
2. **Backend Rust**: salva il tuo messaggio nel DB, recupera **tutta la cronologia di questa chat** (e solo di questa) e la manda all'agente. Perché tutta? Perché l'agente non ricorda nulla da solo: vedi [[adr-002-agente-http-stateless]].
3. **Agente**: chiede al modello "cosa faccio?". Il modello risponde "usa `cerca_prodotto`". L'agente esegue lo strumento, passa il risultato al modello e si ripete il giro. È il **ciclo dell'agente**, con un numero massimo di giri per non girare all'infinito (COM-02).
4. **Strumenti** (nell'ordine probabile):
   - `cerca_prodotto` per trovare i due biscotti nel catalogo locale;
   - `verifica_allergeni` per ognuno: risponde "presente / tracce / assente / non verificabile". Lo fa **il codice, non il modello**, così non può inventare;
   - `cerca_linee_guida("frequenza consumo dolci")` per trovare i passaggi rilevanti, con direttiva e pagina.
5. **Agente**: il modello scrive la risposta finale citando **solo** le fonti che lo strumento ha davvero restituito (COM-05) e ricorda di controllare l'etichetta (C-C03).
6. **Backend**: salva la risposta con fonti e strumenti usati e la rimanda al browser.
7. **Browser**: mostra la risposta in Markdown, sotto le fonti e, se lo facciamo, il pannello degli strumenti usati.

Se in qualunque punto qualcosa si rompe (LM Studio spento, timeout), il backend salva un **messaggio di errore nella chat** e l'interfaccia resta utilizzabile (UI-P03).

## Cosa NON facciamo
Login, utenti, permessi, pubblicazione online (COM-09). E l'assistente non dà consigli medici (C-C01).
