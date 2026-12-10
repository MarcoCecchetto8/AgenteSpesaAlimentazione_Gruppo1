---
tags: [adr, decisione, agente, contesto, cronologia, lm-studio]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-015 — Contesto consigliato ≥ 16k e una sola regola di troncamento della cronologia

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

Risponde a **DA-11** in [[domande-aperte]] (assegnata al ruolo Agente dal design dell'app § 14).

## Contesto
- A ogni chiamata il modello riceve istruzioni, descrizioni degli strumenti, cronologia (con le righe di [[adr-014-strumenti-nella-cronologia]]) e risultati del turno. Su questo PC un modello era caricato con soli 8192 token di contesto.
- Sul processore la **lettura del prompt** è la parte lenta: un prompt più corto fa partire prima la risposta.
- I messaggi dell'utente sono corti e contengono le dichiarazioni importanti (allergie, C-F02); le risposte dell'assistente sono lunghe e i loro dati si possono richiamare con gli strumenti.

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- **Contesto consigliato ≥ 16k** (README). Se il modello non è caricato, l'agente lo carica chiedendo `CONTESTO_CARICAMENTO_TOKEN` (default 16384; API da verificare); un modello già caricato non viene ricaricato.
- L'agente legge il contesto del modello caricato da LM Studio e si adatta: **nessun valore fisso nel codice**; funziona anche a 8k (il troncamento scatta prima); sotto circa 6k non è praticabile.
- **Una sola regola**, solo se la cronologia stimata supera lo spazio disponibile, dal turno più vecchio: il testo di una vecchia risposta dell'assistente è sostituito da «[risposta omessa: usare gli strumenti elencati per recuperare i dati]»; **restano** le sue righe degli strumenti, **tutti** i messaggi dell'utente e l'ultima risposta. Se non basta → errore `contesto_superato`.
- Il troncamento vale solo per la richiesta corrente: la conversazione salvata e mostrata dall'app non cambia.
- Stima dei token: caratteri ÷ 3 (prudente); spazio = contesto − parte fissa − `RISERVA_TURNO_TOKEN`.

## Alternative valutate
| Opzione | Esito |
|---|---|
| Nessun troncamento, solo errore | scartata: chat lunghe inutilizzabili presto a 8k, e sempre più lente |
| Togliere i messaggi più vecchi | scartata: perde le allergie dichiarate all'inizio, senza avviso (viola C-F02) |
| Troncamento in più passi | scartata: più complesso senza vantaggi pratici |
| **Contesto più grande + una regola** | **scelta** |

## Conseguenze
- Le allergie dichiarate non si perdono mai; i prompt restano contenuti, quindi più veloci.
- Limiti noti: una vecchia risposta omessa non è più leggibile dal modello (regola nel prompt: non indovinarla, ricostruirla con gli strumenti); stima dei token approssimata; crescita dei risultati dentro un turno non troncabile.
- Verifica: test automatici della regola e un caso di prova con conversazione lunga a 8k ([[2026-11-30-agente-design]] § 18.3).
