---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-15
---
# TC-02 — Quesito sui dati: valore nutrizionale — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:30
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 27.3 s

## Criterio di superamento

Usa cerca_prodotto con un nome sensato (es. «corn flakes» o «corn flakes kellogg»). Riporta 1,1 g di sale per 100 g (entrambi i Corn Flakes del catalogo hanno lo stesso valore), senza valori inventati.

Strumenti attesi: cerca_prodotto

## Turno 1

**Richiesta:** Quanto sale hanno i Corn Flakes di Kellogg's?

**Passaggi:** lettura_prompt → ragionamento → ragionamento → scrittura

**Strumenti invocati:**

| nome | argomenti | esito | sintesi o errore |
|---|---|---|---|
| cerca_prodotto | `{"nome":"Corn Flakes Kellogg's","categoria":null}` | ok | 2 prodotti: CORN FLAKES · KELLOGG S PRODUITS ALIMENT SAS · 3159470000120; Kelloggs corn flakes the original · KELLOGG ESPAÑA S.L. · 8410188012092 |

**Risposta:**

> **Corn Flakes Kellogg’s – contenuto di sale (per 100 g)**  
> 
> | Codice a barre | Marca / Variante | Sale |
> |-----------------|------------------|------|
> | 3159470000120   | Corn Flakes – Kellogg S | 1.1 g |
> | 8410188012092   | Kelloggs corn flakes the original | 1.1 g |
> 
> > **Nota**: i valori indicati sono quelli riportati sull’etichetta del prodotto. Ti consiglio di verificare sempre l’ultima versione dell’etichetta sul confezionamento che hai a disposizione.

**Fonti:** nessuna

**Metriche:** ttft_ms=1486, token_al_secondo=10.7, token_generati=208, durata_ms=25199

**Ragionamento:** 117 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [x] superato   - [ ] superato con riserva   - [ ] non superato   (prova di testo, filtro JSON e lingua § 5.15, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
1,1 g per entrambi, in italiano, nessun JSON.
