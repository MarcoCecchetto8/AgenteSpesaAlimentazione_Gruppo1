---
tags: [adr, decisione, agente, dati, open-food-facts, catalogo]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-016 — Catalogo Open Food Facts: JSON grezzo versionato, SQLite in memoria, script derivato da `catalogo-off`

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

Conferma per il ruolo Agente [[adr-003-catalogo-off-versionato]] e ne precisa la forma.

## Contesto
- C-O01..06: catalogo locale ≥ 50 prodotti in 3–4 categorie, acquisito una volta con User-Agent e nel rispetto dei limiti (l'aula condivide l'IP), memorizzato in un database, mai OFF a runtime, script consegnato.
- Il branch remoto `catalogo-off` (cartella `retrieval/`, scritta dal ruolo Documenti e retrieval) contiene uno script funzionante e un catalogo di 64 prodotti in 4 categorie, salvato come file SQLite già ripulito; il suo README dice che l'assegnazione del catalogo è in attesa di decisione del gruppo.

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- Il catalogo è del **ruolo Agente e strumenti** (`agente/script/`, `data/off/`).
- Lo script `agente/script/scarica_catalogo.py` **parte da** `retrieval/catalog/fetch_off.py` (citato nel codice), con: output **JSON grezzo** `data/off/catalogo.json` (campi OFF così come arrivano, assenti restano assenti, più il nostro campo `categoria`); circa **100 prodotti** (circa 25 per categoria: biscotti, cereali, yogurt, bevande), scelti tra i più diffusi in Italia più un elenco di prodotti scelti apposta per i test; pausa ≥ 8 s tra le richieste.
- User-Agent: `AssistenteCulinario/0.1 (+https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1)` (repository pubblico; nessun dato personale).
- All'avvio `mcp-prodotti` carica il JSON in un database **SQLite in memoria**; la pulizia (Nutri-Score non valido, valori mancanti) avviene al caricamento.

## Alternative valutate
| Opzione | Esito |
|---|---|
| **JSON grezzo + SQLite in memoria** | **scelta**: leggibile su GitHub, rispetta C-O04, correzioni senza riscaricare |
| File SQLite versionato (come `catalogo-off`) | scartata: binario, non leggibile né confrontabile su GitHub |
| JSON letto in una lista Python, senza database | scartata: dubbia rispetto a C-O04 |
| Usare il catalogo esistente così com'è | scartata: niente campi grezzi, niente casi «dati mancanti» per i test |
| Riscrivere lo script da zero | scartata: la base esistente è buona |

## Conseguenze
- **Passaggio confermato dal ruolo Documenti e retrieval il 2026-11-30**: il branch `catalogo-off` si può chiudere dopo l'unione del nostro script.
- Il README cita la licenza ODbL e il comando dello script; il file riporta data, User-Agent e licenza.
- Dettagli: [[2026-11-30-agente-design]] § 6.
