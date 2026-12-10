---
tags: [squadra, onboarding, umani]
stato: proposta
aggiornato: 2026-12-10
---

# Guida per la squadra

Benvenuti nel repository del progetto finale. Questa pagina vi porta, in dieci minuti, da «ho appena clonato» a «so cosa devo fare e come farlo fare alla mia AI». Le regole precise stanno nella cartella degli agenti; qui le spieghiamo.

## 1. Il progetto in due minuti
Costruiamo un **assistente in chat** che aiuta a scegliere prodotti alimentari confezionati (Traccia C). Sa:
- confrontare valori nutrizionali e Nutri-Score di prodotti presi da un **catalogo locale** di Open Food Facts;
- verificare gli **allergeni** che l'utente ha dichiarato nella conversazione;
- rispondere a domande di educazione alimentare **citando le Linee guida CREA 2018**.

La regola d'oro della traccia: **il modello non deve inventare**. Dati e citazioni arrivano dagli strumenti; se l'informazione manca, l'assistente lo dice.

Il percorso completo di una domanda, passo per passo: [[panoramica-progetto]]. Tutti i requisiti con il loro codice (es. `C-T03`): [[requisiti-traccia-c]].

## 2. A che punto siamo (28 novembre)
| Pezzo | Stato |
|---|---|
| **Applicazione** (interfaccia React, backend Rust, database SQLite, Docker) | **finita** e su GitHub. Si prova già con un agente finto o con LM Studio (vedi sotto) |
| **Agente e strumenti** (`agente/`) | fatto: catalogo OFF, server MCP prodotti, agente LangGraph; in corso la scelta del modello da consigliare (DA-14) |
| **Documenti e retrieval** (`rag/`) | fatto: PDF delle linee guida, chunk, Chroma, `cerca_linee_guida` |

Dal 2026-12-10 il sistema si prova in due modi:
- **sistema completo** (serve LM Studio acceso sull'host, con un modello di chat e `text-embedding-bge-m3`): `docker compose up --build`;
- **agente finto** (risposte preconfezionate, niente LM Studio): `docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build app mock-agente`.

Poi si apre `http://localhost:8080`. L'agente ponte temporaneo non esiste più: è stato tolto quando è arrivato l'agente vero.

## 3. Chi fa cosa
| Ruolo | Cartella | La vostra guida passo per passo |
|---|---|---|
| Applicazione | `app/`, `docker-compose.yml` | [[2026-11-24-applicazione-design]] (fatto) |
| Agente e strumenti | `agente/`, `data/off/` | [[brief-ruolo-agente]] |
| Documenti e retrieval | `rag/`, `data/linee-guida/` | [[brief-ruolo-rag]] |

Le due guide sono scritte **per la vostra AI**: dicono cosa costruire, in che ordine, con quali formati esatti e come verificare che funzioni insieme all'app. Leggetele anche voi: alla lavagna **ognuno deve saper spiegare ogni parte**, non solo la propria (ORG-01).

## 4. Come far lavorare la vostra AI (passo per passo)
1. **Clonate** il repository e create il vostro branch: `git switch -c feat/agente` oppure `git switch -c feat/rag`.
2. **Aprite l'AI nella root del repository** (non dentro una sottocartella): così legge da sola `AGENTS.md` con le regole comuni. Claude Code lo legge tramite `CLAUDE.md`; Codex, Cursor, Copilot e altri leggono `AGENTS.md` direttamente.
3. **Incollate il messaggio di avvio** del vostro ruolo (qui sotto). Dice all'AI per chi lavora e da dove partire.
4. **Fatele chiudere prima le decisioni** (§ 2 della guida: database vettoriale, trasporto MCP, contratto…). Non lasciatela scegliere in silenzio: le decisioni diventano ADR e si concordano nel gruppo.
5. **Poi il codice, un passo alla volta**, nell'ordine della guida, con i test. Dopo ogni passo chiedetele di spiegarvi cosa ha fatto (servirà alla lavagna).
6. **Provate con l'app** prima di aprire la pull request (guida Agente § 12, guida RAG § 9).

**Messaggio di avvio — Agente e strumenti**
```
Lavoro per il ruolo "Agente e strumenti" di questo repository.
Leggi AGENTS.md, poi docs/agenti/stato-avanzamento.md e docs/agenti/brief-ruolo-agente.md
e i documenti che cita (requisiti, contratto app-agente, contratto risultati ricerca, domande aperte).
Segui la guida passo per passo, partendo dal § 2 (decisioni da chiudere): per ogni decisione
proponimi le opzioni con pro e contro e aspetta la mia scelta prima di scrivere l'ADR.
Il codice va solo in agente/ e data/off/; nei documenti condivisi (ADR, contratti, domande aperte,
.env.example, proposta per docker-compose.yml) scrivi solo quando la guida lo chiede.
Non toccare app/ e rag/. Prima di scrivere codice dimmi cosa stai per scrivere.
```

**Messaggio di avvio — Documenti e retrieval**
```
Lavoro per il ruolo "Documenti e retrieval" di questo repository.
Leggi AGENTS.md, poi docs/agenti/stato-avanzamento.md e docs/agenti/brief-ruolo-rag.md
e i documenti che cita (requisiti, contratto risultati ricerca, guida del ruolo Agente § 8.2, 10 e 11, domande aperte).
Segui la guida passo per passo, partendo dal § 2 (decisioni da chiudere): per ogni decisione
proponimi le opzioni con pro e contro e aspetta la mia scelta prima di scrivere l'ADR.
Il codice va solo in rag/ e data/linee-guida/; nei documenti condivisi (ADR, contratti, domande aperte,
.env.example, proposta per docker-compose.yml) scrivi solo quando la guida lo chiede.
Non toccare app/ e agente/. Prima di scrivere codice dimmi cosa stai per scrivere.
```

## 5. Come i pezzi si collegano
```
Browser ──▶ app (Rust) ──HTTP + SSE──▶ agente (Python) ──MCP──▶ mcp-prodotti ──▶ catalogo OFF
                                            │            └─MCP──▶ mcp-linee-guida ──▶ database vettoriale
                                            └──HTTP──▶ LM Studio (sul PC, fuori da Docker)
```
- **App ↔ agente**: [[contratto-app-agente]]. È già implementato dalla parte dell'app; la sezione «Come l'app legge davvero lo stream» dice esattamente cosa l'agente deve mandare.
- **Agente ↔ RAG**: [[contratto-risultati-ricerca]], lo strumento `cerca_linee_guida`.
- **Solo l'agente parla con LM Studio per la chat.** L'app parla con l'agente; unica eccezione, in sola lettura, l'elenco dei modelli per avvisare se manca il modello di embedding ([[adr-032-avviso-modello-embedding]]).

## 6. Come è organizzata la documentazione
- Aprite **`docs/` come vault in Obsidian** (non la root del repository).
- `docs/agenti/` è la **fonte di verità**: requisiti, decisioni (ADR), contratti, guide dei ruoli, design, piani. Scritta in modo tecnico, perché la leggono le AI.
- `docs/umani/` **spiega** quelle cose a noi, con esempi. Non ricopia le regole: le collega con i `[[wikilink]]`.
- Ogni file ha in testa uno `stato`: `bozza`, `proposta` (va confermato), `accettata` (deciso), `superata`.

## 7. Le regole d'oro del lavoro insieme
1. **Un branch per ruolo** (`feat/agente`, `feat/rag`); in `main` si entra con una pull request, solo con cose funzionanti.
2. **Contratti prima del codice**: se una modifica cambia cosa ricevono o mandano gli altri, si aggiorna prima il file in `docs/agenti/contratti/` e si avvisa il gruppo.
3. **Decisioni scritte**: ogni scelta tecnica importante diventa un ADR in `docs/agenti/decisioni/`. Per non creare due volte lo stesso numero da branch diversi: Agente usa `adr-011`…`adr-019`, RAG `adr-020`…`adr-029`, Applicazione `adr-030` in poi.
4. **Dubbi scritti**: ciò che non è deciso sta in [[domande-aperte]]; quando lo decidete, toglietelo da lì.
5. **Nei commit citate i requisiti** (es. `feat(rag): filtro per direttiva (C-D04)`).
6. **`docker-compose.yml` è condiviso**: ognuno propone nella sua pull request il blocco del proprio servizio (gli esempi sono nelle guide: Agente § 11, RAG § 8); il ruolo Applicazione lo integra.
7. **Mai chiamare Open Food Facts mentre l'app gira**: il catalogo si scarica una volta e si salva nel repository.
8. **Dopo una modifica all'agente si rifà il benchmark** ([[benchmark-agente]]). Sono 20 domande fisse (prodotti, linee guida, conoscenza generale) con un punteggio su 100. Il 10 dicembre gemma-4-e2b ha preso 81 con il ragionamento acceso e 51 spento: è la *linea di base*. Quando Marco finisce il lavoro sull'agente si ripete la stessa prova, con lo stesso modello, e si confrontano i numeri. Così si vede se le modifiche hanno davvero migliorato l'agente, invece di basarsi su un'impressione.

## 8. Cosa è già deciso
Spiegazione semplice di ogni decisione: [[decisioni-spiegate]]. In breve:
- l'app è React + Rust + SQLite, un solo container ([[adr-001-stack-applicazione]]);
- l'**agente non ha memoria**: riceve a ogni domanda tutta la conversazione dall'app ([[adr-002-agente-http-stateless]], da confermare dal ruolo Agente);
- l'**utente sceglie il modello** tra quelli di LM Studio; quelli senza strumenti sono disattivati ([[adr-004-scelta-modello-dal-client]]); il pensiero ha quattro livelli: off, bassa, media, alta ([[adr-010-quattro-livelli-pensiero]]);
- **streaming sempre attivo**, con fasi, ragionamento e strumenti in una lista di passaggi ([[adr-006-lista-passaggi]]);
- **un solo repository** per tutti ([[adr-007-monorepo]]).

## 9. Calendario *(proposta: da confermare insieme)*
| Data | Cosa |
|---|---|
| ~~27 novembre~~ | contratti concordati — **slittato** |
| 1 dicembre | contratti `accettata`; ADR su database vettoriale, embedding e trasporto MCP |
| 3 dicembre | checkpoint backend Rust — **già superato** |
| 6 dicembre | catalogo OFF, `mcp-prodotti`, ingestion e `cerca_linee_guida` funzionanti da soli |
| 10 dicembre | sistema integrato con `docker compose up`; casi di prova TC-01..TC-07 eseguiti |
| dopo il lavoro di Marco | secondo benchmark dell'agente e confronto con la linea di base ([[benchmark-agente]]) |
| 14 dicembre | rapporto di valutazione (casi di prova e limiti noti) e README di consegna |
| 16 dicembre | consegna e presentazione |
