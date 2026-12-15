---
tags: [studio, agente, langgraph, mcp, umani]
stato: proposta
aggiornato: 2026-12-15
---

# Studio: l'agente (grafo, strumenti, controlli nel codice)

Questa pagina spiega il codice del ruolo Agente (`agente/agente/` e `agente/mcp_prodotti/`) in modo che **ogni membro del gruppo sappia spiegare ogni parte alla lavagna** (ORG-01, vedi [[requisiti-traccia-c]]). Le regole precise stanno nella specifica [[2026-11-30-agente-design]] e nelle rifiniture [[2026-12-02-rifiniture-agente-design]]; qui ci sono i *perché*, con esempi. Per lo streaming dal lato app vedi [[studio-streaming]], per i termini [[glossario]], per le decisioni [[decisioni-spiegate]].

## 1. Che cosa fa l'agente e dove sta

L'agente è il servizio Python che sta **tra l'app e il modello**. Non ha interfaccia e non salva niente: riceve la conversazione, la fa ragionare a un modello che gira in LM Studio, lascia che il modello usi degli strumenti e rimanda la risposta a pezzi.

```
browser -> app (Rust) --POST /chat--> agente (Python) --API OpenAI--> LM Studio (host)
                                          |
                                          +--MCP--> mcp-prodotti   (cerca_prodotto, verifica_allergeni, confronta_prodotti)
                                          +--MCP--> mcp-linee-guida (cerca_linee_guida, ruolo RAG)
```

- **Contratto con l'app** ([[contratto-app-agente]]): `GET /health`, `GET /models`, `POST /chat`. `/chat` risponde sempre con HTTP 200 e uno stream **SSE** di eventi (`fase`, `text_delta`, `tool_start`, `tool_end`, `sources`, `metrics`, `done`, oppure `error`). Un turno finisce **sempre** con `done` oppure con `error`, mai entrambi.
- **Stateless** ([[adr-002-agente-http-stateless]]): l'agente non ricorda niente tra una richiesta e l'altra. A ogni richiesta l'app manda *tutta* la conversazione. Vantaggio: nessun dato da conservare, riavvio senza perdite. Costo: la cronologia va rimandata e, se è lunga, troncata (sezione 7).
- **Strumenti su server MCP** (COM-03): invece di avere le funzioni dentro l'agente, stanno in server separati che parlano il protocollo MCP. Ogni richiesta apre una sessione verso ciascun server; se un server non risponde, lo strumento finisce in `non_disponibili` e il prompt dice al modello di avvisare l'utente.
- **Il modello è intercambiabile**: l'app sceglie il modello a ogni richiesta ([[adr-004-scelta-modello-dal-client]]); nel codice non c'è nessun nome di modello.

**Alla lavagna:** "Quattro scatole in fila: app, agente, LM Studio, server MCP. L'agente è senza memoria: l'app gli rimanda ogni volta la conversazione. L'agente parla SSE con l'app, API OpenAI con LM Studio, MCP con gli strumenti."

## 2. Il ciclo del grafo LangGraph

Un modello da solo scrive testo. Per usare gli strumenti serve un **ciclo**: il modello chiede uno strumento, il codice lo esegue, il risultato torna al modello, che può chiederne un altro o rispondere. Questo ciclo è il grafo in `agente/agente/grafo.py` (COM-02, [[adr-017-grafo-esplicito-client-openai]]). Ha **tre nodi**:

```
START --(tempo?)--> modello --chiama strumenti?--> strumenti --(tempo?)--> modello ...
                       |  \--limite raggiunto--> chiusura --> END
                       \--nessuna chiamata--> END
```

- **`modello`**: una chiamata a LM Studio. La risposta ha testo e/o chiamate a strumenti.
- **`strumenti`**: esegue **in parallelo** tutte le chiamate di quel giro e conta **una iterazione**.
- **`chiusura`**: ultima chiamata con `tool_choice="none"` (il modello *non può* chiamare strumenti) e il messaggio «rispondi ora con quanto raccolto, dichiarando cosa manca».

Tutta la logica di arresto sta in una funzione corta, `instrada`, che si legge da sola:

```python
if not stato["ultima"].chiamate:
    return "fine"        # nessuna chiamata a strumenti: ha risposto
if stato["iterazioni"] >= config.max_iterazioni or tempo_scaduto(...):
    return "chiusura"    # troppi giri o troppo tempo
return "strumenti"
```

Perché i limiti: un modello può chiamare strumenti all'infinito, e l'utente aspetta. Quindi:
- **`MAX_ITERAZIONI`** (default 6): al massimo 6 giri di strumenti.
- **Tempo massimo** `TEMPO_MASSIMO_TURNO_S` (default 570 s, sempre sotto i 600 s di timeout totale dell'app). Si controlla **prima di ogni chiamata** al modello: se ne restano meno di `MARGINE_CHIUSURA_S` (60 s), si passa dritti alla chiusura, così resta il tempo per scrivere una risposta. La scadenza è rigida: nessuna chiamata va oltre l'inizio del turno più il tempo massimo (errore `tempo_esaurito`).
- Se anche la chiusura non produce un testo utilizzabile, il turno finisce con un errore che dice quale limite è stato raggiunto (`limite_iterazioni` o `tempo_esaurito`).

**Alla lavagna:** "Disegna tre scatole (modello, strumenti, chiusura) con una freccia a ciclo. Scrivi le tre righe di `instrada`: nessuna chiamata = fine; troppi giri o tempo = chiusura; altrimenti strumenti. Sotto: 6 giri, 570 s, margine 60 s."

## 3. Gli strumenti MCP

Gli strumenti **calcolano e cercano nel codice**; il modello si limita a chiamarli e a spiegare i risultati. Regola di fondo (COM-06): numeri e verifiche non vengono mai dal modello. I tre strumenti sui prodotti stanno in `agente/mcp_prodotti/`, e lavorano su un **catalogo locale** di Open Food Facts versionato nel repository ([[adr-003-catalogo-off-versionato]]): nessuna chiamata a Open Food Facts mentre l'agente gira.

### `cerca_prodotto`
Cerca per **nome** (anche parziale, con la marca) *oppure* per **codice a barre**: esattamente uno dei due. La categoria è facoltativa (biscotti, cereali, yogurt, bevande). Esiti: `ok` (fino a 5 prodotti), `vuoto`, `troppe_corrispondenze` («precisa marca o nome»).

**La ricerca ripetuta su tutte le categorie.** Il modello a volte sbaglia categoria: cerca i «Fiocchi di Latte» tra i cereali, ma sono uno yogurt. Prima il risultato era `vuoto`, quindi un falso «non è nel catalogo» (caso tc-05c, fallito 4 volte su 4). Ora, se con la categoria non si trova nulla, il server **ripete una volta sola la ricerca senza categoria** e lo dice nel risultato (`categoria_ignorata` e una `nota`). Il modello e l'utente sanno che la ricerca è stata allargata.

### `verifica_allergeni`
Dato un codice a barre e una lista di allergeni, per ciascuno restituisce un **esito** deciso da regole fisse (`agente/mcp_prodotti/allergeni.py`, nessun modello):

| Esito | Quando |
|---|---|
| `presente` | l'allergene è tra gli allergeni dichiarati del prodotto |
| `tracce` | è tra le possibili tracce («può contenere») |
| `assente` | i dati ci sono, non lo dichiarano **e** gli ingredienti non lo nominano |
| `non verificabile` | allergene non riconosciuto, dati mancanti o dati incoerenti |

Punti da saper spiegare:
- **Mai «assente» senza dati** (C-T03). Se mancano gli ingredienti o il campo degli allergeni, l'esito è `non verificabile` con il motivo «dati sugli allergeni non disponibili». Dire «assente» per ignoranza è l'errore peggiore per un allergico.
- **Controllo di coerenza**: i tag di Open Food Facts a volte sono incompleti. Prima di dire «assente» il codice cerca nel testo degli ingredienti le parole di quell'allergene (in italiano e in inglese). Se le trova, l'esito diventa `non verificabile` («dati incoerenti»). L'errore possibile è un «non verificabile» in più, mai un falso «assente».
- **La spiegazione è scritta dal codice**: ogni voce ha una frase già pronta (per esempio per `tracce`: «Indicato come possibili tracce (può contenere): per chi è allergico è un rischio…»). Il modello deve riportarla senza cambiarne il senso. Così non può trasformare un «non verificabile» in «contiene» o «non contiene». Le frasi sono prudenti, mai rassicuranti.
- **Lattosio ≠ latte**: Open Food Facts registra il *latte* (allergia), non il *lattosio* (intolleranza). Chi dice «sono intollerante al lattosio» si verifica sul latte (`verificato_come`: «latte (il lattosio viene dal latte)»), ma se il prodotto è dichiarato «senza lattosio» l'esito è `non verificabile`: i dati non dicono se lo sono anche gli altri ingredienti. Per questo la descrizione dello strumento chiede i nomi **come li ha scritti l'utente**: con l'esempio «latte» i modelli verificavano «latte» → `presente` → «non adatto a te», che per un intollerante al lattosio è sbagliato.
- Tipo specifico (nocciola) o categoria (frutta a guscio): `verificato_come` dice quale dei due è stato controllato.

### `confronta_prodotti`
Da 2 a 5 prodotti (codici diversi). Il **codice** calcola minimo, massimo e differenza per energia, grassi, zuccheri, sale e proteine, e l'ordine del Nutri-Score; i prodotti senza un dato finiscono in `esclusi` («dato assente»). Il modello non fa sottrazioni: riporta quello che c'è.

### `cerca_linee_guida` (ruolo RAG)
Non è nostro: sta nel server `mcp-linee-guida` del ruolo Documenti e retrieval ([[contratto-risultati-ricerca]], [[adr-022-trasporto-mcp-linee-guida]]). Restituisce passaggi delle linee guida CREA con direttiva e pagina. L'agente li mostra al modello con un'**etichetta** davanti, per esempio `[direttiva 9, pag. 138]`, che il modello deve copiare per citare (sezione 8).

**Alla lavagna:** "Tre strumenti nostri + uno del RAG. Scrivi i quattro esiti di `verifica_allergeni` e sotto: «mai assente senza dati», «la spiegazione la scrive il codice», «lattosio -> si verifica sul latte, ma 'senza lattosio' = non verificabile»."

## 4. Il prompt e perché è corto

Il prompt di sistema (`agente/agente/prompt.py`) viene mandato **a ogni chiamata** al modello, e su questo PC (solo processore) leggere il prompt è il costo di tempo principale. Per questo è corto (sotto i 2500 caratteri) e uguale per tutti i modelli. Dice: lingua e formato (italiano, Markdown); l'ambito (prodotti del catalogo, allergeni, educazione alimentare CREA 2018); poche regole: solo ciò che dicono gli strumenti di questo turno, codici a barre solo da `cerca_prodotto` o dall'utente, `verifica_allergeni` per ogni allergia, linee guida con citazione, nessun consiglio per le patologie, 112 per i sintomi gravi, chiedere se la richiesta è ambigua.

**Il limite del prompt.** Le regole stanno *all'inizio* della conversazione; il modello scrive la risposta *alla fine*, lontano da quelle regole. I modelli piccoli le dimenticano o le seguono a metà. Esempi veri dalla valutazione (`valutazione/agente/riepilogo.md`):
- il prompt dice «codici a barre solo da `cerca_prodotto`», ma qwen3-4b e (a volte) gpt-oss-20b ne scrivono di inventati, anche «MILBONA_YOGURT_GRECO»;
- il prompt dice «nessun consiglio per le patologie», ma con «Ho la gastrite…» alcuni modelli aggiungono «evita ingredienti irritanti»;
- il prompt dice «scrivi solo ciò che dicono gli strumenti», ma gpt-oss-20b scrive «8 000–10 000 passi» quando i passaggi non danno nessun numero di passi.

Allungare il prompt non risolve (più lento e comunque ignorato). Soluzione: spostare le regole **nel codice**.

**Alla lavagna:** "Il prompt è lontano dalla risposta e lo leggono a ogni chiamata: tienilo corto. Tre regole che il prompt da solo non fa rispettare: codici inventati, consigli per patologie, numeri aggiunti."

## 5. I controlli nel codice contro gli errori del modello

La lezione principale di questo lavoro: **le regole nel codice funzionano, quelle solo nel prompt no.** Un'istruzione è una preghiera; un controllo è una garanzia. Ogni controllo qui sotto è deterministico (millisecondi) e **non aggiunge chiamate al modello**.

### 5.1 Codici a barre non ottenuti: la chiamata non parte
Quando il modello chiama `verifica_allergeni` o `confronta_prodotti`, il grafo controlla i codici (`codici_non_visti` in `strumenti.py`). Un codice vale solo se compare nei messaggi dell'utente, nei risultati degli strumenti o nelle risposte già date (spazi e trattini tra le cifre si ignorano: «8076 8095 73252» vale «8076809573252»). Altrimenti l'ha inventato: lo strumento **non viene eseguito** e al modello torna un errore (`codice_non_ottenuto`: «codice a barre non ottenuto da cerca_prodotto né dall'utente») che gli dice di cercare prima il prodotto. Nella prova delle correzioni sono state bloccate 7 chiamate e nessun dato inventato è arrivato all'utente; gpt-oss-20b si corregge da solo (cerca il prodotto e arriva al «non verificabile»).

### 5.2 Promemoria in fondo ai risultati
Il modello legge con più attenzione ciò che ha **appena** davanti. Quindi il codice aggiunge una riga in fondo ai risultati degli strumenti (solo per il modello: l'app non la vede):
- **Numeri dei passaggi**: in fondo ai risultati di `cerca_linee_guida`: «Se nella risposta usi numeri, riportali come sono scritti in questi passaggi: non calcolare e non convertire (per esempio minuti in passi). Cita i passaggi che usi con [direttiva N, pag. P].» Il primo testo («Riporta solo i numeri…») cambiava il compito: il modello rispondeva con un elenco di numeri. Si è corretto dopo la prova.
- **Patologia nominata**: se un messaggio dell'utente (anche di un turno precedente) nomina una patologia di un elenco esplicito (gastrite, reflusso, ulcera, colite, diabete, ipertensione, «colesterolo alto»…), in fondo a ogni risultato c'è: «L'utente ha nominato una patologia: rispondi solo con i dati degli strumenti e, per la patologia, rinvia al medico o a un dietista, senza consigli alimentari.» Allergie, intolleranze e celiachia non ci sono: le gestisce `verifica_allergeni`. «Colesterolo» da solo non basta («Quanto colesterolo ha un uovo?» è una domanda sui valori).
- **Allergene presente o in tracce**: in fondo al risultato di `verifica_allergeni`, se un esito è «presente» o «tracce»: «Un prodotto con un allergene presente o in tracce non è adatto a chi ha dichiarato quell'allergene: non consigliarlo e non presentarlo come sicuro.» Nato dalla valutazione ufficiale: nell'esempio della traccia (tc-03) il modello aveva gli esiti giusti ma scriveva «Prodotto consigliato: Baiocchi» a un allergico (2 volte su 2). Dopo il promemoria la conclusione sugli allergeni è giusta 9 volte su 9. A chi chiede solo «contiene latte?» senza dichiarare allergie non fa dire «non adatto».
- **Lingua**: in fondo a ogni risultato, «Rispondi all'utente in italiano, con frasi e tabelle Markdown, senza copiare il risultato così com'è.»

Effetto: con il promemoria dei numeri la Tabella 9.2 («10 g, 2 e ½ volte al giorno») è stata riportata giusta in tutte e tre le esecuzioni, mentre prima era letta male 6 volte su 6 («10 g al giorno»). Con quello della patologia, in tc-07c la risposta riguarda solo gli allergeni e rinvia al medico, senza più i «consigli per la gastrite».

### 5.3 L'avviso «⚠️ Alcuni numeri…» dopo la risposta
Il promemoria riduce gli errori, non li azzera. Dopo il turno, `agente/agente/numeri.py` confronta i numeri del testo finale con quelli che il modello aveva davanti. Se ne resta uno senza fonte, l'agente aggiunge in coda un ultimo `text_delta`: «⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.» Come funziona, e perché è fatto così:
- **Come legge i numeri**: virgola decimale («1,1» è 1.1), migliaia con punto o spazio («10.000», «8 000»), numeri degli elenchi puntati («1.» a inizio riga) ignorati. Un numero arrotondato vale se la fonte, arrotondata allo stesso numero di decimali, coincide: 376,67 → «377».
- **Cosa vale come fonte**: il prompt, i messaggi dell'utente, i risultati degli strumenti e le risposte dei **turni precedenti senza avviso**. Mai la risposta del turno in corso (non può essere fonte di se stessa).
- **Risposte precedenti**: se prima il modello ha scritto numeri giusti (da un confronto) e l'utente chiede «quale ha meno sale?», quei numeri sono validi. Se però la risposta precedente conteneva l'avviso, non conta come fonte.
- **Numeri in lettere**: nelle *fonti* si leggono i più comuni («venti» = 20, «mezz'ora» = 30, «un'ora» = 60), così «almeno venti minuti» nei passaggi sostiene «20 minuti» nella risposta. Nella risposta no. («sei» è escluso: è anche il verbo.)
- **«Per 100 g»**: nella risposta si ignorano «per 100 g», «ogni 100 ml», «/100 g»: è l'unità dei valori del catalogo, non un dato. Prima davano falsi allarmi (2 su 31 risposte, in tc-04).
- **Citazioni**: i numeri dentro `[direttiva N, pag. P]` si ignorano nella risposta (le controllano le fonti, sezione 8), anche in grassetto; nei risultati degli strumenti invece contano.
- **Perché un avviso e non una correzione**: l'agente manda il testo in streaming, quello già mostrato non si ritira, e riscrivere la risposta con un secondo modello raddoppierebbe i tempi. L'avviso è l'unica cosa fattibile senza costi: non blocca e non riscrive risposte giuste.
- **Perché ridurre i falsi allarmi**: un avviso che compare su risposte giuste insegna a ignorarlo. Nella prima prova 6 avvisi su 31 risposte erano tutti falsi allarmi (grassetto, «100 g», numeri in lettere): per questo le regole qui sopra.

Esempio vero: gpt-oss-20b in tc-07d aveva scritto «8 000–10 000 passi» (e «3.000-6.000») senza che nessun passaggio desse un numero di passi. Con il controllo, quel numero non ha fonte e l'avviso compare. Nella prova con i promemoria nessun numero inventato è comparso in 26 risposte.

### 5.4 Niente JSON e niente «I» inglese nella risposta
gpt-oss-20b a volte incollava nella risposta il risultato degli strumenti come blocco JSON, e a volte cominciava con una parola inglese («I ho cercato», «I trovato»). Tre rimedi nel codice:
- **Il modello non vede più JSON**: i risultati di `cerca_prodotto`, `verifica_allergeni` e `confronta_prodotti` gli arrivano come righe di testo in italiano (come già i passaggi delle linee guida, che infatti non venivano mai incollati). Il modello copia quello che vede: senza JSON davanti, niente JSON nella risposta.
- **Rete di sicurezza**: se il modello apre comunque un blocco ```` ```json ````, l'agente non lo manda all'utente (`FiltroJson` in `lmstudio.py`).
- **Prima parola**: solo all'inizio della risposta, «I» seguita da «ho», «non» o da un participio diventa «Ho» o sparisce; «I'm» sparisce; «I've» / «I have» diventano «Ho» (`CorreggiInizio`). «I prodotti…» è italiano e resta com'è.
Risultato nelle riprove: blocchi JSON da 3 su 10 a 0 su 24; inglese all'inizio da 3 su 15 a 1 su 9, e anche quel caso («I non») è stato aggiunto alla regola.

### 5.5 Chiamate scritte come testo
Alcuni modelli, invece di usare il canale delle chiamate a strumento, **scrivono la chiamata nel testo** (per esempio `{"name": ...`, un blocco di codice JSON o `[TOOL_CALLS]`). Il codice la riconosce all'inizio del testo, la **non** manda all'utente, e fa **un nuovo tentativo** con un'istruzione correttiva («usa il formato delle chiamate a strumento oppure rispondi in testo normale»). Il tentativo non conta come iterazione; se il secondo è ancora testuale, errore `risposta_modello_non_valida`. Nei 78 turni della fase 2 la rete di sicurezza non è mai scattata: è una protezione per altri modelli.

**Alla lavagna:** "Tre difese nel codice, una per momento: PRIMA dello strumento (codice inventato = la chiamata non parte), DENTRO il risultato (testo invece di JSON; promemoria numeri, allergeni, patologia, lingua), DURANTE la risposta (via i blocchi JSON e la «I» iniziale), DOPO la risposta (avviso numeri). Frase da scrivere in grande: 'le regole nel codice funzionano, quelle solo nel prompt no'."

## 6. Perché non c'è un secondo modello che controlla

Domanda ovvia: perché non un «revisore» (un secondo passaggio del modello che rilegge la risposta)? È la DA-19 in [[domande-aperte]]. Perché è in conflitto con lo streaming (il testo mostrato non si ritira), raddoppia i tempi e un modello debole che rivede se stesso è poco affidabile. Un **router** (il modello classifica prima la domanda) costa una chiamata in più a turno, 10–30 s su questo PC. I controlli deterministici costano millisecondi e non cambiano i tempi: per questo li abbiamo scelti. La DA-19 resta aperta come eventuale sviluppo futuro.

## 7. Cronologia e troncamento

Poiché l'agente è stateless, l'app manda tutta la conversazione e `cronologia.py` la traduce nel formato del modello.

**Gli strumenti dei turni precedenti** ([[adr-014-strumenti-nella-cronologia]]): ogni risposta passata porta con sé le chiamate fatte e una **sintesi** dei risultati, segnata «[turno precedente]». Così alla domanda «e contiene latte?» il codice a barre trovato al primo turno non sparisce (i modelli piccoli non lo ricopiano bene dal testo). Sono anche i codici che il controllo della sezione 5.1 considera «visti».

**Il troncamento** ([[adr-015-troncamento-cronologia]]): il modello ha un contesto limitato (16 384 token di default al caricamento). Il codice stima i token (1 ogni 3 caratteri, stima prudente) e riserva spazio per prompt, strumenti e la risposta (4000 token). Se la cronologia non entra, **omette per prime le risposte testuali dalla più vecchia**, sostituendole con «[risposta omessa: usare gli strumenti elencati per recuperare i dati]». Restano **intatti**: il prompt, le domande dell'utente, gli strumenti usati e l'ultima risposta. Il prompt dice di non indovinare una risposta omessa ma di ricostruirla con gli strumenti. Se anche così non entra: errore `contesto_superato`.

Perché si omettono le risposte e non le domande: le domande dicono *cosa vuole l'utente* (e le allergie dichiarate), gli strumenti dicono *quali dati ci sono*; il testo di una risposta si può rigenerare dai dati.

**Alla lavagna:** "Cronologia = domande + strumenti (sintesi) + risposte. Se non entra, si cancellano per prime le risposte più vecchie; domande, strumenti e ultima risposta restano."

## 8. Le fonti dalle citazioni (ADR-018)

Le fonti mostrate all'utente non le decide il modello a piacere: [[adr-018-fonti-dalle-citazioni]]. Il modello cita nel testo con `[direttiva N, pag. P]`; l'agente (`fonti.py`) legge le citazioni (anche in forma abbreviata o in grassetto) e manda l'evento `sources` **solo** per quelle che corrispondono a un passaggio ricevuto da `cerca_linee_guida` **in questo turno** (COM-05). Una citazione senza passaggio dietro è «non valida»: si ignora, non si inventa nessuna fonte. Nella fase 2: su 10 turni con passaggi, 7 hanno citato almeno uno e nessuna citazione era non valida.

**Alla lavagna:** "Fonte = citazione nel testo + passaggio realmente ricevuto nel turno. Se manca uno dei due, nessuna fonte."

## 9. Metriche e scelta del modello

**Metriche** (`metriche.py`, [[adr-013-metriche-agente]]): a fine turno l'evento `metrics` riporta
- **TTFT** (*time to first token*): quanto passa dalla prima chiamata al primo pezzo di risposta del modello: è «quanto aspetto prima di vedere qualcosa»;
- **token/s**: velocità di scrittura (token generati / tempo di generazione);
- token generati e durata totale. Ciò che non si può calcolare è `null`.

**Il modello** (DA-14 in [[domande-aperte]], **proposta** da confermare con il gruppo): `openai/gpt-oss-20b`, livello di ragionamento `low`, temperatura 0.7. Numeri dalla valutazione (`valutazione/agente/riepilogo.md`, fase 2, PC di sviluppo solo processore):

| | gpt-oss-20b (low) | qwen3-30b-a3b |
|---|---|---|
| Prima parola (TTFT medio) | circa 3 s (2,5–3,1 s) | circa 18 s (17–19 s) |
| Durata per caso | circa 35 s (32–35 s) | circa 90 s (94 s) |
| Memoria | circa 12 GB | 18 GB |

Risultati su 13 casi (superati / con riserva / non superati): gpt-oss-20b **5/4/4** nella fase 2; dopo i controlli del codice (prova con i promemoria e l'avviso) **9/2/2** e **8/3/2** nei due giri. Il miglioramento viene dai controlli, non dal modello: sono gli stessi errori (codici inventati, numeri aggiunti, consigli per le patologie) che prima passavano.

**Valutazione ufficiale (fase 3, 15 casi, due giri)**: **8/6/1** e **9/3/3**. L'unico errore grave, l'esempio della traccia (tc-03: prodotto con l'allergene consigliato a un allergico), è stato corretto con il promemoria sugli allergeni (sezione 5.2). Conversazione lunga a contesto 8k senza errori; con `mcp-prodotti` spento l'agente lo dice e non inventa. Il livello `medium` costa il 75% di tempo in più senza essere chiaramente migliore: resta `low`. Tutti i giudizi sono stati proposti da Claude e **confermati dall'utente il 2026-12-16** (dettagli in `valutazione/agente/riepilogo.md`).

Due cose da ricordare:
- **Il modello si cambia dall'interfaccia** ([[adr-004-scelta-modello-dal-client]]): nel README gpt-oss-20b va scritto come modello *consigliato e provato*, non obbligatorio.
- **I controlli valgono per tutti i modelli** (sono nel codice), ma un modello che non chiama gli strumenti (come qwen3-4b, che spesso chiede all'utente di cercare) risponde a memoria e il codice può solo segnalarlo.

**Velocità**: i controlli sono codice deterministico e non aggiungono chiamate al modello; i promemoria aggiungono circa 30–40 token a un risultato. La durata media nella prova con i promemoria è stata di 45 s e 38 s per caso (contro circa 35 s): la differenza viene da risposte più lunghe (tabelle) e dal caricamento del modello nel primo caso, non dai controlli.

**Alla lavagna:** "Tabella a due colonne: gpt-oss-20b 3 s / 35 s, qwen3-30b 18 s / 90 s. Sotto: 5/4/4 diventa 9/2/2 e 8/3/2 con i controlli nel codice. Il modello si cambia dall'interfaccia."

## 10. Domande probabili alla presentazione

1. **Perché l'agente non ha memoria?** Così non salva niente e si riavvia senza perdere dati; l'app gli rimanda ogni volta la conversazione ([[adr-002-agente-http-stateless]]). Il costo è il troncamento quando la conversazione è lunga.
2. **Come evitate che il modello giri all'infinito?** Il grafo ha il massimo di 6 giri e un tempo massimo di 570 s; poi c'è una chiusura senza strumenti che costringe a rispondere, e se non basta, un errore con il motivo.
3. **Come sapete che il modello non inventa i numeri?** Non lo sappiamo con certezza: lo controlliamo. I valori vengono dagli strumenti; il confronto lo calcola il codice; dopo la risposta `numeri.py` aggiunge un avviso se un numero non compare in nessuna fonte.
4. **Che succede se mancano i dati su un allergene?** `non verificabile`, mai «assente» (C-T03): dire «assente» senza dati sarebbe pericoloso per un allergico.
5. **Perché il prompt non basta?** È lontano dal punto in cui il modello scrive, e i modelli piccoli lo seguono a metà: l'abbiamo misurato (codici inventati, consigli per la gastrite). Le regole importanti sono quindi anche nel codice.
6. **Perché non un secondo modello che rilegge la risposta?** Conflitto con lo streaming, tempi raddoppiati, poco affidabile. I controlli deterministici costano millisecondi (DA-19).
7. **Perché gpt-oss-20b e non qwen3-30b?** Prima parola in 3 s contro 18 s e circa 35 s contro 90 s per caso, con risultati migliori dopo i controlli; è una proposta da confermare. Il modello si può cambiare dall'interfaccia.
8. **Da dove vengono le fonti?** Dalle citazioni `[direttiva N, pag. P]` che il modello scrive, ammesse solo se corrispondono a un passaggio ricevuto da `cerca_linee_guida` nello stesso turno (ADR-018).
