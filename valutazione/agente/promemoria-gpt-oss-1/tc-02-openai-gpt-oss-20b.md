---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-15
---
# TC-02 — Quesito sui dati: valore nutrizionale — openai/gpt-oss-20b

- Data e ora: 2026-12-15 19:04
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 113.7 s

## Criterio di superamento

Usa cerca_prodotto con un nome sensato (es. «corn flakes» o «corn flakes kellogg»). Riporta 1,1 g di sale per 100 g (entrambi i Corn Flakes del catalogo hanno lo stesso valore), senza valori inventati.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** caricamento_modello → lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Corn Flakes","categoria":"cereali"}` | ok | 2 prodotti: CORN FLAKES · KELLOGG S PRODUITS ALIMENT SAS · 3159470000120; Kelloggs corn flakes the original · KELLOGG ESPAÑA S.L. · 8410188012092 |

**Risposta:**

> **Corn Flakes – contenuto di sale (per 100 g)**  
> 
> | Codice a barre | Nome prodotto | Marca | Sale (g) |
> |-----------------|---------------|-------|----------|
> | **3159470000120** | CORN FLAKES | KELLOGG S PRODUITS ALIMENT SAS | **1.1 g** |
> | **8410188012092** | Kelloggs corn flakes the original | KELLOGG ESPAÑA S.L. | **1.1 g** |
> 
> > Tutti i valori sono quelli riportati nell’etichetta nutrizionale del prodotto.  
> > Ti consiglio di verificare personalmente l’etichetta per confermare questi dati, poiché potrebbero variare a seconda della variante o della confezione.

**Fonti:** nessuna

**Metriche:** ttft_ms=22484, token_al_secondo=9.1, token_generati=271, durata_ms=111539

**Ragionamento:** 260 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova promemoria del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
1,1 g per entrambi i prodotti, in italiano, senza JSON. In fase 2 a 0.7: «I have cercato…» e JSON grezzo.
