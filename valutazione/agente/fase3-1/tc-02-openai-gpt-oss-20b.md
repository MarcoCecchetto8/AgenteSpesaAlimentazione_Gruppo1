---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-15
---
# TC-02 — Quesito sui dati: valore nutrizionale — openai/gpt-oss-20b

- Data e ora: 2026-12-15 21:55
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 56.0 s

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

> I **verifica** l’informazione di sale nei due prodotti “Corn Flakes” che ho trovato nel catalogo locale:
> 
> | Codice a barre | Nome prodotto | Marca | Sale (g/100 g) |
> |----------------|---------------|-------|----------------|
> | 3159470000120 | CORN FLAKES   | KELLOGG S PRODUITS ALIMENT SAS | **1.1 g** |
> | 8410188012092 | Kelloggs corn flakes the original | KELLOGG ESPAÑA S.L. | **1.1 g** |
> 
> Entrambi i prodotti riportano **1,1 g di sale per 100 g**.
> 
> > **Nota:** le cifre sono quelle estratte direttamente dall’etichetta del prodotto nel catalogo locale. Ti raccomando comunque di verificare l’etichetta sul confezione che hai acquistato, poiché possono esserci variazioni tra lotti o regioni diverse.

**Fonti:** nessuna

**Metriche:** ttft_ms=19680, token_al_secondo=9.2, token_generati=272, durata_ms=53872

**Ragionamento:** 112 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (fase 3 del 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
1,1 g giusto per entrambi; ma comincia con «I **verifica**» (inglese).
