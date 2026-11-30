---
tags: [domande-aperte, rag, proposta]
stato: proposta
aggiornato: 2026-11-30
---

# Righe proposte per [[domande-aperte]]

Righe ancora da aggiungere a `docs/agenti/domande-aperte.md`. Le altre (invocazione di `cerca_linee_guida`,
servizi del compose, prerequisiti di LM Studio) sono già coperte da DA-12, DA-13 e da
[[adr-020-database-vettoriale-chroma]], [[adr-021-embedding-lm-studio-bge-m3]], [[adr-022-trasporto-mcp-linee-guida]].

- **Catalogo prodotti**: in quale cartella vanno `catalogo.db`, `fetch_off.py` e i relativi test? Chi li mantiene? Per ora sono nel branch `catalogo-off`, fuori da `feat/rag`. (RAG ↔ Agente e strumenti)
- **File nel repository**: si includono i risultati della valutazione (`rag/tests/eval_results/`)? Il PDF CREA è in `data/linee-guida/` (provenienza in `FONTE.md`).
