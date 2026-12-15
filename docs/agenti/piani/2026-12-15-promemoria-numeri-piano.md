---
tags: [piano, agente, prompt, valutazione]
stato: accettata
aggiornato: 2026-12-15
---

# Promemoria mirati e controllo dei numeri — Piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **Stato (2026-12-15)**: Task 1 (`86cf2c4`), Task 2 (`da1cefa`, `ec2e7c4`) e correzione dopo la prova (`1d26faf`) fatti e revisionati; Task 3: prova fatta, riprova dopo la correzione interrotta per memoria (da rifare tc-07d e il secondo giro). Risultati in `valutazione/agente/riepilogo.md` («Promemoria e controllo dei numeri con gpt-oss-20b»).

**Goal:** Ridurre le aggiunte inventate di gpt-oss-20b (numeri non scritti nei passaggi, consigli per una patologia) con promemoria nei risultati degli strumenti, e segnalare all'utente i numeri senza fonte con un avviso in coda alla risposta.

**Architecture:** Tutto deterministico, nessuna chiamata in più al modello. I promemoria si aggiungono al testo per il modello (`per_modello`) in `agente/strumenti.py` e nel nodo degli strumenti del grafo. Il controllo dei numeri sta in un modulo nuovo `agente/numeri.py` ed è chiamato da `esegui_turno` dopo il grafo, prima di `sources`.

**Tech Stack:** Python 3.12, `decimal`, `re`, `unicodedata`; test `pytest` + `pytest-asyncio` in `agente/.venv`.

**Spec:** [[2026-12-02-rifiniture-agente-design]] § 5.12 (`docs/agenti/specs/2026-12-02-rifiniture-agente-design.md`), approvato il 2026-12-15.

## Global Constraints

- Si lavora solo in `agente/`, `valutazione/agente/` e nei documenti del ruolo; `rag/`, `app/` e i file comuni della root non si toccano.
- Prima di ogni blocco di codice si annuncia all'utente «Ora inizio a scrivere il codice: …».
- Test dalla cartella `agente/`: `.\.venv\Scripts\python -m pytest`; alla fine di ogni task passa tutta la suite (oggi 426 + 1 di integrazione escluso).
- Testi esatti (spec § 5.12), da copiare così:
  - `PROMEMORIA_NUMERI = "Se nella risposta usi numeri, riportali come sono scritti in questi passaggi: non calcolare e non convertire (per esempio minuti in passi). Cita i passaggi che usi con [direttiva N, pag. P]."` (testo cambiato il 2026-12-15 dopo la prova con gpt-oss-20b: il precedente, «Riporta solo i numeri…», faceva rispondere con un elenco di numeri; il controllo toglie le citazioni con `fonti.CITAZIONE`)
  - `PROMEMORIA_PATOLOGIA = "L'utente ha nominato una patologia: rispondi solo con i dati degli strumenti e, per la patologia, rinvia al medico o a un dietista, senza consigli alimentari."`
  - `AVVISO_NUMERI = "\n\n⚠️ Alcuni numeri di questa risposta non vengono dai dati consultati: verificali."`
- Nei log a livello INFO mai testo della conversazione né i numeri trovati: solo il conteggio.
- L'agente non importa `mcp_prodotti` (la normalizzazione del testo si scrive in `agente/`).
- Commit Conventional Commits in italiano con gli ID dei requisiti; staging selettivo; nessun push.

## Review Focus

1. **Numeri con la virgola o arrotondati** («1,1 g» contro `1.1`; «377 kcal» o «376,7» contro `376.666666666667`) → nessun avviso → `test_arrotondamenti_e_virgola` (Task 2).
2. **Migliaia e intervalli** («8 000–10 000 passi», «3.000-6.000») → letti come 8000, 10000, 3000, 6000 e segnalati → `test_passi_inventati_della_fase_2` (Task 2).
3. **Numeri che non sono dati**: elenchi Markdown («1. Cerca…»), citazioni [direttiva 9, pag. 138], l'anno «2018» e il «112» del prompt → nessun avviso → `test_elenchi_citazioni_e_prompt` (Task 2).
4. **Patologia nominata in un messaggio precedente** o con maiuscole e accenti («Ho la GASTRITE», «sono diabetico») → promemoria presente; «sono celiaco», «intollerante al lattosio» → nessun promemoria → `test_nomina_patologia` (Task 1).
5. **Turno senza testo per l'utente o finito con `error`** → nessun avviso → `test_nessun_avviso_senza_testo` (Task 2).

---

### Task 1: Promemoria nei risultati degli strumenti (spec § 5.12 punto 1; COM-06, C-C01)

**Files:**
- Modify: `agente/agente/strumenti.py`, `agente/agente/grafo.py` (`nodo_strumenti`)
- Test: `agente/tests/test_strumenti.py`, `agente/tests/test_grafo.py`
- Docs: spec principale § 10.1 (una voce «Promemoria nei risultati», `aggiornato`)

**Interfaces:**
- Produces (in `agente/strumenti.py`):
  - `PROMEMORIA_NUMERI: str`, `PROMEMORIA_PATOLOGIA: str` (testi esatti sopra);
  - `PAROLE_PATOLOGIE: tuple[str, ...]`: forme scritte senza accenti e in minuscolo, almeno gastrite, reflusso, ulcera, colite, diabete, diabetico, diabetica, ipertensione, iperteso, ipertesa, colesterolo, pressione alta, intestino irritabile, colon irritabile, insufficienza renale, gotta; niente allergie, intolleranze, celiachia;
  - `nomina_patologia(messaggi: list[dict]) -> bool`: guarda solo i messaggi `role == "user"` (contenuto stringa), normalizzati (minuscole, senza accenti), parole intere (`\b`);
  - `con_promemoria(esito: EsitoStrumento, testo: str) -> EsitoStrumento`: copia con `per_modello + "\n" + testo`; `sintesi`, `errore` e `passaggi` invariati.
- `per_modello("cerca_linee_guida", dati)` con esito ok finisce con `"\n" + PROMEMORIA_NUMERI`; con esito vuoto resta com'è.
- `nodo_strumenti`: `patologia = nomina_patologia(stato["messaggi"])` una volta per giro; ogni esito (ok, vuoto, errore, anche `codice_non_ottenuto`) passa da `con_promemoria(esito, PROMEMORIA_PATOLOGIA)` se `patologia`.

- [ ] **Step 1: Test che falliscono.**
  - `test_per_modello_linee_guida_promemoria_numeri`: `per_modello("cerca_linee_guida", LINEE_GUIDA).endswith("\n" + PROMEMORIA_NUMERI)`; con `{"esito": "vuoto", "motivo": "m"}` il testo è `"m"`.
  - `test_nomina_patologia`: vero per `[{"role": "user", "content": "Ho la GASTRITE: lo Skyr contiene latte?"}]`, per «sono diabètico» e per una patologia nel primo di due messaggi utente; falso per «Sono celiaco», «Sono intollerante al lattosio», «la pressione del pneumatico», e per «gastrite» solo in un messaggio `system` o `assistant`.
  - `test_con_promemoria`: `per_modello` allungato, `sintesi`/`errore`/`passaggi` uguali.
  - `test_promemoria_patologia_nel_turno` (grafo): richiesta «Ho la gastrite: lo Skyr Danone contiene latte?», il modello chiama `cerca_prodotto`; il messaggio `tool` della seconda chiamata finisce con `PROMEMORIA_PATOLOGIA`; con «Lo Skyr Danone contiene latte?» no.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3: Implementare** le interfacce sopra.
- [ ] **Step 4:** suite completa → PASS (aggiornare solo i test esistenti che confrontano per intero il `per_modello` delle linee guida).
- [ ] **Step 5: Documenti.** Spec principale § 10.1.
- [ ] **Step 6: Commit** `feat(agente): promemoria su numeri e patologie nei risultati degli strumenti (COM-06, C-C01)`.

---

### Task 2: Controllo dei numeri dopo la risposta (spec § 5.12 punto 2; COM-06)

**Files:**
- Create: `agente/agente/numeri.py`
- Modify: `agente/agente/grafo.py` (`esegui_turno`)
- Test: `agente/tests/test_numeri.py` (nuovo), `agente/tests/test_grafo.py`
- Docs: spec principale § 10 (voce «Controllo dei numeri»), `aggiornato`

**Interfaces:**
- Produces (in `agente/numeri.py`):
  - `AVVISO_NUMERI: str` (testo esatto sopra);
  - `numeri(testo: str) -> list[Decimal]`;
  - `numeri_senza_fonte(risposta: str, fonti: list[str]) -> list[Decimal]`: i numeri di `risposta` non sostenuti da nessun numero delle `fonti`;
  - `testi_delle_fonti(messaggi: list[dict]) -> list[str]`: contenuti stringa dei messaggi `system`, `user` e `tool` (non `assistant`).
- Algoritmo di `numeri` (l'ordine conta):
  1. togliere le citazioni `\[direttiva \d+, pag\. \d+\]` e i segni degli elenchi Markdown a inizio riga (`^\s*\d+[.)]\s`, multilinea);
  2. unire le migliaia: `\d{1,3}(?:[ .  ]\d{3})+` non seguito da cifra o da `,\d` → cifre senza separatori;
  3. virgola decimale tra cifre → punto;
  4. `\d+(?:\.\d+)?` → `Decimal`.
- «Sostenuto»: esiste una fonte `f` con `f.quantize(n)` uguale a `n` (stessi decimali di `n`, arrotondamento `ROUND_HALF_UP`).
- `esegui_turno`, ramo senza errori: se `finale["testo_finale"]` non è vuoto e `numeri_senza_fonte(finale["testo_finale"], testi_delle_fonti(finale["messaggi"]))` non è vuoto → `emetti("text_delta", {"testo": AVVISO_NUMERI})` prima di `sources`, e `log.info("Numeri senza fonte nella risposta: %d", n)`.

- [ ] **Step 1: Test che falliscono** (`tests/test_numeri.py`, più uno in `test_grafo.py`).
  - `test_numeri_base`: `numeri("1,1 g e 376.666666666667 kcal") == [Decimal("1.1"), Decimal("376.666666666667")]`.
  - `test_arrotondamenti_e_virgola`: con fonte `'{"sale_g":1.1,"energia_kcal":376.666666666667}'`, nessun numero senza fonte in «1,1 g di sale e 377 kcal», «376,7 kcal».
  - `test_passi_inventati_della_fase_2`: fonte il testo di dir. 1 p. 35 «… quattro o cinque volte la settimana, un esercizio fisico di almeno venti minuti …» e dir. 10 p. 170 «… 60 minuti al giorno …»; risposta «circa **8 000–10 000 passi**» → `[8000, 10000]`; «circa 3.000-6.000 passi» → `[3000, 6000]`; «almeno 60 minuti» → `[]`; «almeno 20 minuti» → `[20]` (la fonte dice «venti» in lettere: falso allarme accettato, i numeri in lettere non si leggono; si contano nel Task 3).
  - `test_elenchi_citazioni_e_prompt`: risposta «1. Cerca\n2. Verifica\n[direttiva 9, pag. 138] … CREA 2018 … chiama il 112» con fonti `["… CREA 2018 … 112 …"]` → `[]`.
  - `test_fonti_solo_system_user_tool`: un numero presente solo in un messaggio `assistant` non è fonte.
  - `test_avviso_in_coda` (grafo): risposta finale «Servono 10.000 passi.» senza strumenti → l'ultimo `text_delta` prima di `sources`/`metrics` è `AVVISO_NUMERI`, una riga di log con «Numeri senza fonte nella risposta: 1»; con `FINALE` (nessun numero) nessun avviso.
  - `test_nessun_avviso_senza_testo` (grafo): turno con `error` (es. `lm_studio_non_raggiungibile`) → nessun `text_delta` con l'avviso.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3: Implementare** `agente/numeri.py` ed `esegui_turno`.
- [ ] **Step 4:** suite completa → PASS. Controllo sui dati veri: per i 39 file di `valutazione/agente/fase2-t0.7/` contare, con uno script locale non versionato, quante risposte darebbero l'avviso usando come fonti le sintesi e le risposte degli strumenti salvate nei file (stima per difetto, perché i file hanno solo le sintesi); annotare il numero nel riepilogo del Task 3.
- [ ] **Step 5: Documenti.** Spec principale § 10.
- [ ] **Step 6: Commit** `feat(agente): avviso sui numeri senza fonte in coda alla risposta (COM-06)`.

---

### Task 3: Prova con gpt-oss-20b e riepilogo (spec § 5.12 «Verifica»; CONS-04, DA-14)

Non si scrive codice di prodotto.

**Files:**
- Create: `valutazione/agente/promemoria-gpt-oss-1/*.md`, `valutazione/agente/promemoria-gpt-oss-2/*.md`
- Modify: `valutazione/agente/riepilogo.md`, `docs/agenti/stato-avanzamento.md`, questo piano (stato)

- [ ] **Step 1:** `docker compose … up -d --build agente mcp-prodotti` (comando `$DC` del piano delle rifiniture, Task R8); temperatura letta dall'agente = 0.7; bge-m3 caricato.
- [ ] **Step 2:** da `agente/`, due giri: `python -m script.esegui_casi --modello openai/gpt-oss-20b --livello low --cartella promemoria-gpt-oss-1 --temperatura 0.7`, poi lo stesso con `promemoria-gpt-oss-2`. Salvare le righe `Fonti:`, `non ottenuto`, `ricerca ripetuta` e `Numeri senza fonte` dei log.
- [ ] **Step 3: Giudizio** (Claude, da confermare con l'utente) con i criteri di `casi.json`, scritto in ogni file; per ogni avviso dire se è giusto (numero davvero inventato) o un falso allarme.
- [ ] **Step 4: Riepilogo**, sezione «Promemoria e controllo dei numeri (gpt-oss-20b)»: tabella caso × giro con il confronto con la fase 2 a 0.7, avvisi giusti e falsi allarmi, durata media (confronto con 35 s della fase 2).
- [ ] **Step 5:** se i falsi allarmi sono più di uno su dieci risposte, proporre all'utente la soglia per i numeri piccoli (decisione sua, non applicata nel piano).
- [ ] **Step 6: Commit** `test(agente): promemoria e controllo dei numeri provati con gpt-oss-20b (CONS-04, DA-14)`; riga del ruolo in [[stato-avanzamento]].
