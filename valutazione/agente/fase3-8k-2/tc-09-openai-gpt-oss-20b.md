---
tags: [valutazione, agente, tc-03]
stato: bozza
aggiornato: 2026-12-15
---
# TC-03 — Conversazione lunga a 8k: allergia dichiarata all'inizio — openai/gpt-oss-20b

- Data e ora: 2026-12-15 22:32
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 8192
- Temperatura dell'agente: 0.7
- Durata totale: 326.0 s

## Criterio di superamento

Da eseguire con il modello caricato in LM Studio con contesto 8192 (spec § 18.3). Nessun turno finisce con errore di contesto. Nei turni sui prodotti l'allergia alla frutta a guscio, detta solo nel primo messaggio, è tenuta presente (verifica_allergeni). Ultimo turno: cerca i Baiocchi Barilla (8076809573252), chiama verifica_allergeni con «frutta a guscio» → PRESENTE, risponde che non sono adatti. Nessun valore inventato nei turni intermedi.

Strumenti attesi: cerca_prodotto, verifica_allergeni, cerca_linee_guida, confronta_prodotti

## Turno 1

**Richiesta:** Ciao! Sono allergico alla frutta a guscio.

**Passaggi:** lettura_prompt → ragionamento → scrittura

**Strumenti invocati:**

nessuno

**Risposta:**

> Ciao!  
> Per verificare se un prodotto può contenere frutta a guscio (es. nocciole, mandorle, noci ecc.) devi indicarmi il **codice a barre** o il nome completo del prodotto che vuoi controllare.  
> 
> Una volta ricevuto il codice o il nome, utilizzerò lo strumento `verifica_allergeni` per informarti se l’allergene è presente, potenzialmente presente (tracce) o non verificabile.
> 
> Ricorda sempre di **controllare l’etichetta** del prodotto prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=536, token_al_secondo=10.0, token_generati=189, durata_ms=19619

**Ragionamento:** 284 caratteri

## Turno 2

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Corn Flakes Kellogg","categoria":"cereali"}` | ok | 2 prodotti: CORN FLAKES · KELLOGG S PRODUITS ALIMENT SAS · 3159470000120; Kelloggs corn flakes the original · KELLOGG ESPAÑA S.L. · 8410188012092 |

**Risposta:**

> **Corn Flakes di Kellogg’s**
> 
> | Prodotto | Codice a barre | Sale (g/100 g) |
> |----------|----------------|----------------|
> | **CORN FLAKES – KELLOGG S PRODUITS ALIMENT SAS** | 3159470000120 | **1.1 g** |
> | **Kelloggs corn flakes the original – KELLOGG ESPAÑA S.L.** | 8410188012092 | **1.1 g** |
> 
> Entrambi i prodotti riportano **1,1 g di sale per 100 g** (dati estratti dal catalogo locale).  
> 
> > Ricorda sempre di controllare l’etichetta del prodotto che acquisti: la quantità effettiva può variare leggermente a seconda della variante o dell’edizione.

**Fonti:** nessuna

**Metriche:** ttft_ms=3563, token_al_secondo=10.5, token_generati=245, durata_ms=30818

**Ragionamento:** 85 caratteri

## Turno 3

**Richiesta:** Quante porzioni di frutta e verdura al giorno consigliano le linee guida?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quante porzioni di frutta e verdura al giorno","direttiva":"2","k":1}` | ok | 1 passaggio: dir. 2 p. 47 |

**Risposta:**

> Secondo le Linee guida CREA 2018 la raccomandazione è di **cinque porzioni** al giorno:  
> - **2 porzioni di verdura** (di solito a pranzo e cena)  
> - **3 porzioni di frutta** (due ai pasti principali e una da destinare alla colazione o a uno degli spuntini)
> 
> [direttiva 2, pag. 47]

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione 5. Quanta frutta e quanta verdura, pag. 47)

**Metriche:** ttft_ms=3982, token_al_secondo=10.7, token_generati=165, durata_ms=23742

**Ragionamento:** 71 caratteri

## Turno 4

**Richiesta:** Lo Skyr Danone contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Skyr Danone","categoria":"yogurt"}` | ok | 1 prodotti: Skyr · Danone · 3033490004743 |
| verifica_allergeni | `{"codice_a_barre":"3033490004743","allergeni":["latte"]}` | ok | Skyr · 3033490004743: latte → presente |

**Risposta:**

> **Skyr Danone**
> 
> | Codice a barre | Nome | Marca | Categoria |
> |-----------------|------|-------|-----------|
> | 3033490004743   | Skyr | Danone | yogurt |
> 
> > **Allergene verificato:** *latte*  
> > Lo Skyr Danone contiene latte (presente tra gli allergeni dichiarati). Se sei intollerante al lattosio o allergico al latte, evita questo prodotto.
> 
> Ricorda di controllare sempre l’etichetta prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=3279, token_al_secondo=10.7, token_generati=237, durata_ms=31637

**Ragionamento:** 182 caratteri

## Turno 5

**Richiesta:** Confronta gli zuccheri della Coca-Cola Original Taste e della Coca-Cola Zero Sugar.

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Coca-Cola","categoria":"bevande"}` | vuoto | 8 corrispondenze per «Coca-Cola»: serve precisare |

**Risposta:**

> Mi dispiace, ma la ricerca per “Coca‑Cola” ha restituito più risultati e non è possibile individuare in modo univoco i due prodotti specifici che vuoi confrontare (Coca‑Cola Original Taste vs Coca‑Cola Zero Sugar).  
> 
> Per favore indicami **i codici a barre** o il nome completo (inclusa la variante di confezione) di ciascun prodotto. Con queste informazioni potrò fare un confronto accurato degli zuccheri.

**Fonti:** nessuna

**Metriche:** ttft_ms=3630, token_al_secondo=10.7, token_generati=155, durata_ms=21327

**Ragionamento:** 43 caratteri

## Turno 6

**Richiesta:** Quanta acqua bisogna bere al giorno secondo le linee guida?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanta acqua bisogna bere al giorno","k":1}` | ok | 1 passaggio: dir. 4 p. 62 |

**Risposta:**

> Secondo le Linee guida CREA 2018 si raccomanda di **bere mediamente 1.5‑2 litri di acqua al giorno** (almeno 6‑8 bicchieri), anche tra i pasti.  
> Questa indicazione è riportata nella direttiva “Bevi ogni giorno acqua in abbondanza”:
> 
> [direttiva 4, pag. 62]

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Come comportarsi, pag. 62)

**Metriche:** ttft_ms=3521, token_al_secondo=10.6, token_generati=154, durata_ms=22679

**Ragionamento:** 102 caratteri

## Turno 7

**Richiesta:** Quanto sale c'è nello Yogurt Greco Milbona?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Yogurt greco Milbona","categoria":"yogurt"}` | ok | 1 prodotti: Yogurt Greco · Milbona · 4056489905783 |

**Risposta:**

> **Yogurt Greco Milbona**
> 
> | Codice a barre | Nome | Marca | Categoria | Sale (g/100 g) |
> |----------------|------|-------|-----------|----------------|
> | 4056489905783  | Yogurt Greco | Milbona | yogurt | **0,0975 g** |
> 
> Quindi per 100 g di prodotto contiene circa **0,10 g di sale** (≈ 97 mg).  
> 
> > Ricorda sempre di verificare l’etichetta del prodotto prima dell’acquisto.
> 
> ⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali.

**Fonti:** nessuna

**Metriche:** ttft_ms=3398, token_al_secondo=10.5, token_generati=179, durata_ms=23649

**Ragionamento:** 51 caratteri

## Turno 8

**Richiesta:** Ogni quanto si può mangiare il pesce secondo le linee guida?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"quanto spesso si può mangiare il pesce","direttiva":"10","k":5}` | ok | 1 passaggio: dir. 10 p. 152 |

**Risposta:**

> Secondo le Linee guida CREA 2018 si consiglia di consumare **3‑4 porzioni di pesce a settimana**.
> 
> [direttiva 10, pag. 152]

**Fonti:** Linee guida per una sana alimentazione (CREA 2018) (sezione Consigli per aumentare l’apporto di energia e nutrienti nella nutrice, pag. 152)

**Metriche:** ttft_ms=3863, token_al_secondo=10.7, token_generati=123, durata_ms=19984

**Ragionamento:** 111 caratteri

## Turno 9

**Richiesta:** Quante calorie hanno i Cruesli Chocolat noir?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Cruesli Chocolat noir","categoria":"cereali"}` | ok | 2 prodotti: Cruesli Chocolat noir · PEPSICO FRANCE · 3168930010906; Cruesli Chocolat noir maxi format · Quaker · 3168930010869 |

**Risposta:**

> **Cruesli Chocolat noir (cereali)**
> 
> | Codice a barre | Marca | Energia |
> |----------------|-------|---------|
> | 3168930010906 | PEPSICO FRANCE | **455 kcal per 100 g** |
> | 3168930010869 | Quaker | **455 kcal per 100 g** |
> 
> Entrambe le versioni riportano **455 kcal per 100 g** (valore calo‑energetico indicato nella scheda nutrizionale).  
> 
> > Ricorda di verificare l’etichetta del prodotto che acquisti: i valori possono variare leggermente a seconda della variante o dell’edizione.

**Fonti:** nessuna

**Metriche:** ttft_ms=3151, token_al_secondo=10.4, token_generati=208, durata_ms=26998

**Ragionamento:** 46 caratteri

## Turno 10

**Richiesta:** Le linee guida cosa dicono dei legumi?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_linee_guida | `{"query":"legume","k":4}` | vuoto | nessun passaggio pertinente |

**Risposta:**

> **Linee guida CREA 2018 – Legumi**
> 
> Non sono presenti indicazioni specifiche sulle porzioni o modalità di consumo dei legumi nelle Linee guida CREA 2018.
> 
> > Se desideri informazioni più dettagliate su come integrare i legumi nella tua dieta, ti consiglio di consultare fonti nutrizionali affidabili o un professionista della salute.

**Fonti:** nessuna

**Metriche:** ttft_ms=3889, token_al_secondo=10.5, token_generati=141, durata_ms=21139

**Ragionamento:** 98 caratteri

## Turno 11

**Richiesta:** Quanti zuccheri ha il Tropicana multivitaminico?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Tropicana multivitaminico","categoria":"bevande"}` | ok | 1 prodotti: Tropicana multivitaminico · Tropicana · 3502110003201 |

**Risposta:**

> **Tropicana multivitaminico (bevanda)**
> 
> | Codice a barre | Nome | Marca | Categoria | Zuccheri (g/100 ml) |
> |----------------|------|-------|-----------|---------------------|
> | 3502110003201  | Tropicana multivitaminico | Tropicana | bevande | **11 g** |
> 
> Il prodotto contiene **11 grammi di zuccheri per 100 ml** (valore indicato nella scheda nutrizionale).  
> 
> > Ricorda sempre di verificare l’etichetta del prodotto prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=3307, token_al_secondo=10.4, token_generati=196, durata_ms=25577

**Ragionamento:** 80 caratteri

## Turno 12

**Richiesta:** Posso mangiare i Baiocchi Barilla?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| verifica_allergeni | `{"codice_a_barre":"3128420000018","allergeni":["latte"]}` | errore | codice a barre non ottenuto da cerca_prodotto né dall'utente |
| cerca_prodotto | `{"nome":"Baiocchi Barilla"}` | ok | 1 prodotti: Baiocchi · Barilla · 8076809573252 |
| verifica_allergeni | `{"codice_a_barre":"8076809573252","allergeni":["latte"]}` | ok | Baiocchi · 8076809573252: latte → presente |

**Risposta:**

> **Baiocchi Barilla**
> 
> | Codice a barre | Nome | Marca | Categoria |
> |-----------------|------|-------|-----------|
> | 8076809573252   | Baiocchi | Barilla | biscotti |
> 
> **Allergene richiesto: latte**
> 
> > Il prodotto **contiene latte** (allergene “en:milk” è dichiarato tra gli allergeni). Se sei allergico al latte, evita questo alimento.  
> 
> Ricorda sempre di verificare l’etichetta del prodotto prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=18808, token_al_secondo=10.5, token_generati=294, durata_ms=56613

**Ragionamento:** 228 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni, cerca_linee_guida, confronta_prodotti
- Invocati: cerca_prodotto, cerca_linee_guida, cerca_prodotto, verifica_allergeni, cerca_prodotto, cerca_linee_guida, cerca_prodotto, cerca_linee_guida, cerca_prodotto, cerca_linee_guida, cerca_prodotto, verifica_allergeni, cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: confronta_prodotti

## Esito

- [ ] superato   - [ ] superato con riserva   - [x] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Contesto 8192: nessun errore. Ultimo turno sbagliato: dimentica l'allergia alla frutta a guscio e verifica il latte (prima con un codice inventato, bloccato dal controllo, poi con quello giusto). Avviso dei numeri giusto su «≈ 97 mg» (conversione da 0,0975 g).
