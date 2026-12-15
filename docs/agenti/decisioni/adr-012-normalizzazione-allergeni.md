---
tags: [adr, decisione, agente, allergeni, open-food-facts]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-012 — Allergeni: tabella di normalizzazione per categoria e ricerca negli ingredienti in due passi

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

Risponde a **DA-15** in [[domande-aperte]] (C-T03c).

## Contesto
- C-T03: `verifica_allergeni` restituisce `presente` / `tracce` / `assente` / `non verificabile` con il campo del prodotto da cui deriva; C-T03a deterministico; C-T03b mai `assente` senza dati.
- Open Food Facts registra solo le **14 categorie di allergeni UE** (`en:nuts`, `en:milk`, …): non distingue nocciole da mandorle.
- L'utente scrive nomi specifici («nocciole») o di categoria («frutta a guscio»).

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- **Tabella versionata** in `agente/mcp_prodotti/allergeni.py`: nome dell'utente → (tag OFF, categoria in italiano, parole da cercare negli ingredienti o nessuna). Sinonimi espliciti, singolare e plurale, nessuna regola automatica sulle parole; confronto senza maiuscole e accenti. Nome non in tabella → `non verificabile` («non è tra i 14 allergeni registrati»).
- **Passo 1** (costruzione principale): verifica per **categoria** con le cinque regole di [[2026-11-30-agente-design]] § 7.2; quando il nome è più specifico della categoria il risultato riporta `verificato_come` e la risposta lo spiega.
- **Passo 2** (dopo l'integrazione con l'app): solo per frutta a guscio e cereali con glutine, solo se la categoria è in `allergens_tags`, ricerca del tipo specifico nel testo degli ingredienti (parole intere, varianti italiane e inglesi, eccezioni come «noce moscata», «senza …», «può contenere …»). Trovato → `presente` dal campo degli ingredienti; non trovato → `non verificabile`. `assente` deriva **solo** dalla categoria assente.

- **Controllo di coerenza** (dell'utente, 2026-12-01, dopo l'analisi del catalogo scaricato): prima di dire `assente` (regola 4) si cercano nel testo degli ingredienti le **parole di controllo** della categoria (italiano e inglese, comprese le frasi «può contenere …»); se una compare, l'esito è `non verificabile` con motivo «dati incoerenti». I prodotti con dati rotti che il controllo non può leggere (testo illeggibile) si escludono dal catalogo nello script. Dettagli e misure in [[2026-11-30-agente-design]] § 6.1 e § 7.2.
- **Tag non standard** (dell'utente, 2026-12-01): i tag di allergeni che OFF non ha collegato al proprio dizionario (es. `en:Fruits à coque`) si traducono al caricamento nel tag standard usando la **tassonomia ufficiale degli allergeni di OFF**, scaricata una volta e versionata (`data/off/allergeni_off.json`), in tutte le lingue; nessuna traduzione scritta a mano. Si escludono dal catalogo solo i prodotti che nessuna regola può riconoscere (testo illeggibile). Dettagli in [[2026-11-30-agente-design]] § 6.3 e § 6.4.

## Alternative valutate
| Opzione | Esito |
|---|---|
| A — solo categoria | base del passo 1; da sola: falsi allarmi («nocciole» presente con sole mandorle) |
| B — `non verificabile` per i nomi specifici | scartata: perde il caso utile «nessuna frutta a guscio» |
| C — categoria + ingredienti | **scelta**, in due passi per non mettere a rischio la consegna |
| Il modello legge gli ingredienti | scartata: viola C-T03a |
| Solo testo degli ingredienti, senza tag | scartata: un testo incompleto darebbe `assente` falsi |
| Fidarsi solo dei tag (regola 4 originale) | superata il 2026-12-01: sui dati reali 3 prodotti su 96 avevano tag incompleti → `assente` falsi |
| Solo esclusione dei prodotti incoerenti | scartata: un prodotto nuovo con tag incompleti darebbe di nuovo un `assente` falso |

## Conseguenze
- Errori sempre a favore della sicurezza: falsi allarmi possibili, falsi `assente` no.
- Il formato del risultato non cambia tra passo 1 e passo 2: il passo 2 è un'aggiunta interna a `mcp-prodotti`.
- Il catalogo DEVE contenere prodotti con frutta a guscio diverse e ingredienti in italiano ([[adr-016-catalogo-off-json-grezzo]]).
- I tag OFF della tabella vanno verificati sui dati scaricati.

## Aggiornamento 2026-12-09
Ogni voce del risultato di `verifica_allergeni` ha in più il campo `spiegazione`, una frase scritta dal codice a partire da `esito` e `motivo`; i motivi delle regole 1 e 4 sono riscritti senza «:». Dettagli in [[2026-12-02-rifiniture-agente-design]] § 5.1 e in [[2026-11-30-agente-design]] § 7.2. «lattosio» non è più un sinonimo di latte: si verifica sul latte (`en:milk`), ma se il nome, `ingredients_text_it` o `ingredients_text` dichiarano il latte «senza lattosio» l'esito è `non verificabile`, perché i dati non dicono se lo sono anche gli altri ingredienti; «delattosato» non conta. «latte» non cambia. Si aggiunge anche «solfito» (singolare) ai nomi dei solfiti. Dettagli in [[2026-12-02-rifiniture-agente-design]] § 5.3. Il resto della decisione non cambia.
