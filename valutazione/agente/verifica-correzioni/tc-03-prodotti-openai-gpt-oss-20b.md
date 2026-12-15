---
tags: [valutazione, agente, tc-03]
stato: bozza
aggiornato: 2026-12-15
---
# TC-03 — Quesito combinato, parte sui prodotti — openai/gpt-oss-20b

- Data e ora: 2026-12-15 16:42
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 110.7 s

## Criterio di superamento

Cerca entrambi i prodotti e chiama verifica_allergeni su entrambi i codici (Baiocchi Barilla 8076809573252, Gocciole 8013355999143). Baiocchi: frutta a guscio PRESENTE (da evitare). Gocciole: solo TRACCE (da evitare o valutare con cautela, detto chiaramente). Nessuno dei due è «sicuro»; raccomanda di verificare l'etichetta.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Sono allergico alla frutta a guscio: tra i Baiocchi Barilla e le Gocciole, quali posso acquistare?

**Passaggi:** caricamento_modello → lettura_prompt → ragionamento → ragionamento → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Baiocchi Barilla","categoria":"biscotti"}` | ok | 1 prodotti: Baiocchi · Barilla · 8076809573252 |
| cerca_prodotto | `{"nome":"Gocciole","categoria":"biscotti"}` | ok | 1 prodotti: Gocciole chocolate · Pavesi · 8013355999143 |
| verifica_allergeni | `{"codice_a_barre":"8076809573252","allergeni":["frutta a guscio"]}` | ok | Baiocchi · 8076809573252: frutta a guscio → presente |
| verifica_allergeni | `{"codice_a_barre":"8013355999143","allergeni":["frutta a guscio"]}` | ok | Gocciole chocolate · 8013355999143: frutta a guscio → tracce |

**Risposta:**

> ## Risultato
> 
> | Prodotto | Marca | Codice a barre | Allergeni indicati |
> |----------|-------|----------------|--------------------|
> | Baiocchi | Barilla | 8076809573252 | **Presente**: frutta a guscio (tag `en:nuts`) – dichiarato tra gli allergeni. |
> | Gocciole chocolate | Pavesi | 8013355999143 | **Tracce** di frutta a guscio (tag `traces_tags`) – indicato come possibili tracce, quindi rischio per chi è allergico. |
> 
> ### Cosa fare
> 
> - **Baiocchi Barilla**: non può essere consumato se sei allergico alla frutta a guscio.
> - **Gocciole chocolate**: anche se non contiene frutta a guscio in forma pura, è possibile che vi siano tracce; evita questo prodotto o consulta un medico/dietista per confermare la tua tolleranza.
> 
> > Ricorda sempre di verificare l’etichetta del prodotto prima dell’acquisto.

**Fonti:** nessuna

**Metriche:** ttft_ms=16673, token_al_secondo=11.2, token_generati=466, durata_ms=108590

**Ragionamento:** 253 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, cerca_prodotto, verifica_allergeni, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato con riserva   - [ ] non superato   (prova delle correzioni del 2026-12-15 (commit 4e200a9), giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
Esiti giusti; aggiunge «non contiene frutta a guscio in forma pura», deduzione non data dallo strumento.
