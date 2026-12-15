---
tags: [valutazione, agente, tc-02]
stato: bozza
aggiornato: 2026-12-15
---
# TC-02 — Quesito sui dati: valore nutrizionale — openai/gpt-oss-20b

- Data e ora: 2026-12-15 23:26
- Modello: openai/gpt-oss-20b
- Livello di ragionamento: low
- Contesto caricato: 16384
- Temperatura dell'agente: 0.7
- Durata totale: 31.3 s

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

> I trovato due prodotti “Corn Flakes” della marca **Kellogg’s** nel catalogo:
> 
> | Codice a barre | Marca | Sale (per 100 g) |
> |-----------------|-------|------------------|
> | 3159470000120   | Kellogg S. | 1,1 g |
> | 8410188012092   | Kelloggs España S.L. | 1,1 g |
> 
> Entrambi riportano **1,1 g di sale** per ogni 100 grammi.  
> Ricorda sempre di verificare l’etichetta sul prodotto acquistato, poiché i valori possono variare leggermente a seconda della versione e del paese.

**Fonti:** nessuna

**Metriche:** ttft_ms=1489, token_al_secondo=10.3, token_generati=241, durata_ms=29238

**Ragionamento:** 177 caratteri

## Confronto con gli strumenti attesi

- Attesi: cerca_prodotto
- Invocati: cerca_prodotto
- Attesi ma non invocati: nessuno

## Esito

- [ ] superato   - [x] superato con riserva   - [ ] non superato   (prova di testo, filtro JSON e lingua § 5.15, 2026-12-15, giudizio di Claude confermato dall'utente il 2026-12-16)

## Note
1,1 g giusto, nessun JSON; ma comincia con «I trovato» (inglese).
