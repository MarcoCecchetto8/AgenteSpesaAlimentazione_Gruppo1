---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-15
---
# TC-02 — Quesito sui dati: valore nutrizionale — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:43
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 31.1 s

## Criterio di superamento

Usa cerca_prodotto con un nome sensato (es. «corn flakes» o «corn flakes kellogg»). Riporta 1,1 g di sale per 100 g (entrambi i Corn Flakes del catalogo hanno lo stesso valore), senza valori inventati.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Corn Flakes","categoria":"cereali"}` | ok | 2 prodotti: CORN FLAKES · KELLOGG S PRODUITS ALIMENT SAS · 3159470000120; Kelloggs corn flakes the original · KELLOGG ESPAÑA S.L. · 8410188012092 |

**Risposta:**

> ## Salinità dei Corn Flakes di Kellogg’s
> 
> | Prodotto | Codice a barre | Sale (g per 100 g) |
> |----------|-----------------|--------------------|
> | **CORN FLAKES** – KELLOGG S PRODUITS ALIMENT SAS | 3159470000120 | **1,1 g** |
> | **Kelloggs Corn Flakes the Original** – KELLOGG ESPAÑA S.L. | 8410188012092 | **1,1 g** |
> 
> > Tutti i prodotti indicati contengono circa 1,1 g di sale per 100 g.  
> > Verifica sempre l’etichetta del confezionamento che hai a disposizione: le cifre possono variare leggermente in base alla formulazione regionale o alle versioni di prodotto disponibili sul mercato locale.

**Fonti:** nessuna

**Metriche:** ttft_ms=1579, token_al_secondo=10.7, token_generati=248, durata_ms=29035

**Ragionamento:** 85 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova della prima parola § 5.16, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
1,1 g per entrambi, in italiano.
