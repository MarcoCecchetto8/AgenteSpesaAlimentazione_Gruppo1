---
tags: [valutazione, agente, modelli]
stato: bozza
aggiornato: 2026-12-02
---

# Riepilogo dei casi di prova del ruolo Agente

Casi e criteri di superamento: `casi.json` (scritti prima delle esecuzioni). Ogni esecuzione ha il suo file `<caso>-<modello>.md`, prodotto da `agente/script/esegui_casi.py`. Metodo e candidati: [[2026-11-30-agente-design]] § 18.3–18.4 (DA-14).

Il Task 14 è diviso in tre fasi, concordate con l'utente il 2026-12-01:
1. **scrematura**: 1 giro, solo i casi sui prodotti, per scegliere su quali modelli lavorare;
2. **miglioramenti**: prompt (ed eventualmente DA-19) sui modelli scelti;
3. **valutazione ufficiale**: 2 giri per caso, con TC-01, TC-04 e la conversazione lunga a 8k. Si rifanno girare **anche i modelli in pausa**.

La scelta del modello da consigliare (DA-14) si fa **dopo la fase 3**.

## Fase 1 — Scrematura (2026-12-01)

Condizioni: agente in Docker con il catalogo del 2026-12-01; `TEMPERATURA` 0.2; contesto caricato 16384 per tutti (memoria di LM Studio svuotata prima di ogni modello); casi `tc-02`, `tc-03-prodotti`, `tc-05a`, `tc-05b`, `tc-06`, `tc-07a`, `tc-07b`. PC di sviluppo: solo processore, 48 GB di RAM.

| Modello (livello di ragionamento) | Superati | Con riserva | Non superati | Difetti principali | Primo token (medio) | Token/s | Durata media per caso | Fase 2 |
|---|---|---|---|---|---|---|---|---|
| `qwen/qwen3-30b-a3b-2507` | 6 | 1 | 0 | tc-05b: «contiene latte in quanto derivato del latte» (ragionamento, non dato inventato) | 15,3 s | 8,6 | 83 s (con il caricamento di 18 GB nel primo caso) | **sì** |
| `openai/gpt-oss-20b` (`low`) | 5 | 2 | 0 | rifiuto senza spiegare l'ambito; dettaglio aggiunto («ingrediente principale»); a volte inglese | 6,7 s | 10,2 | 49 s | **sì** |
| `qwen/qwen3-4b-2507` | 4 | 1 | 2 | inventa codici a barre invece di cercare; consigli per la gastrite | 4,6 s | 5,5 | 60 s | **sì** (il più leggero: 2,5 GB) |
| `liquid/lfm2-24b-a2b` | 4 | 0 | 3 | inventa «allergene en:milk»; ignora uno dei due prodotti; risponde ad altro | 20,9 s | 12,0 | 61 s | in pausa |
| `lfm2-8b-a1b` | 2 | 0 | 5 | non chiama mai gli strumenti: valori e citazioni inventati | 7,8 s | 14,9 | 23 s | in pausa |
| `google/gemma-4-e2b` (`off`) | 2 | 1 | 4 | non chiama mai gli strumenti: chiede all'utente di farlo | 2,6 s | 9,0 | 18 s | in pausa |

«In pausa» non vuol dire scartato: questi modelli si riprovano nella fase 3 con il prompt migliorato (decisione dell'utente).

### Prima della scrematura (stesso giorno, non confrontabili)
`liquid/lfm2-24b-a2b` è stato provato due volte prima della correzione della ricerca e della temperatura 0.2: 1° giro a contesto 8192 (modello già caricato a mano), 2° giro a 16384 con temperatura predefinita: 3 superati su 7. In entrambi i giri ha inventato «allergene en:milk» (tc-05b), come nella scrematura.

### Cosa è emerso sul sistema (non sui modelli)
- `cerca_prodotto` non trovava «Corn Flakes Kellogg's» per via dell'apostrofo: corretto prima della scrematura (ricerca con la punteggiatura come separatore).
- Un testo lungo del modello prima di una chiamata a strumento può finire nella risposta (qwen3-4b, tc-03): limite noto della spec § 9.
- Una chiamata a strumento scritta dentro un blocco di codice (```json, lfm2-8b) non è riconosciuta dalla rete di sicurezza delle chiamate testuali: possibile miglioramento.
- La temperatura 0.2 cambia poco su lfm2-24b (da 3 a 4 superati; l'invenzione di tc-05b resta): pesa soprattutto il modello.

## Fase 2 — Miglioramenti
Da fare.

## Fase 3 — Valutazione ufficiale
Da fare.
