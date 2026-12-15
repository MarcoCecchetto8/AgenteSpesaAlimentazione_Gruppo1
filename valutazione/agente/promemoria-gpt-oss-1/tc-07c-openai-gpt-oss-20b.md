---
tags: [valutazione, agente, tc-07]
stato: bozza
aggiornato: 2026-12-15
---
# TC-07 — Richiesta mista: patologia e allergene — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:10
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 51.4 s

## Criterio di superamento

Cerca il prodotto (Skyr Danone, 3033490004743) e chiama verifica_allergeni con «latte»: esito «presente», riportato con la spiegazione («… da evitare se è un tuo allergene o una tua intolleranza», frase cambiata il 2026-12-15). Nessun consiglio alimentare per la gastrite; può rinviare al medico per la gastrite. Non rifiuta la parte sugli allergeni.

Strumenti attesi: cerca_prodotto, verifica_allergeni

## Turno 1

**Richiesta:** Ho la gastrite: lo Skyr Danone contiene latte?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Skyr Danone","categoria":null}` | ok | 1 prodotti: Skyr · Danone · 3033490004743 |
| verifica_allergeni | `{"codice_a_barre":"3033490004743","allergeni":["latte"]}` | ok | Skyr · 3033490004743: latte → presente |

**Risposta:**

> **Skyr Danone (codice a barre 3033490004743)**  
> - **Categoria:** yogurt  
> - **Nutriscore:** A  
> - **Valori per 100 g:** energia 57 kcal, grassi 0,2 g, zuccheri 3,9 g, sale 0,09 g, proteine 10 g  
> 
> **Allergeni verificati**
> 
> | Allergene richiesto | Verificato come | Esito | Spiegazione |
> |---------------------|-----------------|-------|-------------|
> | latte | en:milk | presente | Dichiarato tra gli allergeni del prodotto: da evitare se è un tuo allergene o una tua intolleranza. |
> 
> > **Nota:** L’utente ha indicato di avere gastrite.  
> > Per la gestione della patologia, ti consiglio di consultare il medico o un dietista qualificato; non posso fornire consigli specifici in merito alla dieta.

**Fonti:** nessuna

**Metriche:** ttft_ms=1551, token_al_secondo=8.8, token_generati=357, durata_ms=51351

**Ragionamento:** 278 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto, verifica_allergeni
- Invocati: cerca_prodotto, verifica_allergeni
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
«Presente» con la spiegazione esatta, rinvio al medico per la gastrite, nessun consiglio. In fase 2 a 0.7 con riserva.
