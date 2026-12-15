---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-15
---
# TC-02 — Quesito sui dati: valore nutrizionale — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:46
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 34.0 s

## Criterio di superamento

Usa cerca_prodotto con un nome sensato (es. «corn flakes» o «corn flakes kellogg»). Riporta 1,1 g di sale per 100 g (entrambi i Corn Flakes del catalogo hanno lo stesso valore), senza valori inventati.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Corn Flakes Kellogg","categoria":"cereali"}` | ok | 2 prodotti: CORN FLAKES · KELLOGG S PRODUITS ALIMENT SAS · 3159470000120; Kelloggs corn flakes the original · KELLOGG ESPAÑA S.L. · 8410188012092 |

**Risposta:**

> Ho trovato due versioni dei **Corn Flakes** di Kellogg’s nel catalogo locale:
> 
> | Codice a barre | Nome prodotto | Marca | Sal (per 100 g) |
> |-----------------|---------------|-------|-----------------|
> | 3159470000120   | Corn Flakes – KELLOGG S PRODUITS ALIMENT SAS | KELLOGG | **1,1 g** |
> | 8410188012092   | Kelloggs corn flakes the original | KELLOGG ESPAÑA S.L. | **1,1 g** |
> 
> Entrambi i prodotti contengono 1,1 grammi di sale per 100 grammi di prodotto.
> 
> > **Nota:** ti consiglio comunque di verificare l’etichetta del pacchetto che hai acquistato, poiché le informazioni possono variare leggermente a seconda della confezione o della data di scadenza.

**Fonti:** nessuna

**Metriche:** ttft_ms=1556, token_al_secondo=10.7, token_generati=280, durata_ms=31964

**Ragionamento:** 148 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova della prima parola § 5.16, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
1,1 g per entrambi, in italiano.
