---
tags: [stato, avanzamento, ripresa, agenti]
stato: accettata
aggiornato: 2026-11-28
---

# Stato di avanzamento e istruzioni di ripresa

Documento da leggere **per primo** in una nuova sessione o chat che riprende il lavoro. Aggiornarlo a ogni cambio di fase.

## Dove siamo (2026-11-28)

| Area | Stato |
|---|---|
| Requisiti della traccia | trascritti con ID in [[requisiti-traccia-c]] |
| Decisioni | ADR 001–008 in `decisioni/` (tutti `accettata`, tranne parti marcate `proposta` in ADR-002, ADR-003, ADR-007); **ADR-009 `proposta`**: scelte prese dall'agente durante l'implementazione, da confermare ([[adr-009-scelte-implementazione-applicazione]]) |
| Design componente Applicazione | **approvato** dall'utente: [[2026-11-24-applicazione-design]] (§7.1 aggiornata con il campo facoltativo `strumento_invocazione_id`) |
| Piano componente Applicazione | [[2026-11-24-applicazione-piano]] — **Task 0–11 completati** |
| Componente Applicazione | **completo e unito in `main`** (2026-11-27): backend Rust (77 test), agente finto, frontend React (97 test), Docker. Ogni task revisionato; revisione finale dell'intero branch eseguita e correzioni applicate e verificate |
| Checkpoint 2026-12-03 | **raggiunto il 2026-11-24** (Task 3: conversazioni su SQLite, persistenti dopo il riavvio). Il fallback FastAPI di [[adr-001-stack-applicazione]] non serve |
| Verifica CONS-06 (2026-11-25) | (a) `docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build` → app su `http://localhost:8080`, risposta in streaming; (b) dati presenti dopo `down` + `up`; (c) senza agente → "Agente non raggiungibile", errore nella conversazione, interfaccia usabile. Tutte superate. Immagine: 146 MB |
| Verifica nel browser | eseguita con l'agente finto: scenario normale, `[errore]`, `[strumento-ko]`, cambio conversazione durante la risposta, selettori dei modelli |
| Documentazione per la squadra | `README.md` (sezione Applicazione), [[guida-squadra]], [[brief-ruolo-agente]], [[brief-ruolo-rag]], proposta v0.1 in [[contratto-app-agente]] |
| Materiale di studio | `docs/umani/`: [[studio-rust-backend]], [[studio-database]], [[studio-streaming]], [[studio-frontend]], [[studio-docker]] |
| Ambiente | Rust in **WSL Ubuntu-24.04** (cargo 1.100.0 + build-essential; in Windows la build è bloccata da Smart App Control); Node 24 e npm funzionano in Windows; Docker 29, Git 2.56; **`gh` (GitHub CLI) non installato** |
| Push su GitHub | **fatto** (2026-11-28): `main` pubblicato su `origin` = https://github.com/MarcoCecchetto8/AgenteSpesaAlimentazione_Gruppo1; `main` segue `origin/main` |
| Agente ponte (TEMPORANEO) | `app/backend/src/ponte.rs` + `src/bin/agente_ponte.rs` + `docker-compose.lmstudio.yml`: inoltra il contratto v0.1 a LM Studio sull'host, **senza strumenti né fonti**, per provare l'interfaccia con un modello vero. Avvio: `docker compose -f docker-compose.yml -f docker-compose.lmstudio.yml up --build`. **Usa e getta**: si toglie con `git revert` del suo commit dedicato quando arriva l'agente vero. Scoperto il 2026-11-25: LM Studio elenca i livelli di ragionamento come `off`/`on`, ma `/v1/chat/completions` accetta solo `none…xhigh` (il ponte traduce `off`→`none`, `on`→campo omesso): l'agente vero dovrà fare lo stesso |
| Grafica v2 «Assistente culinario» | **unita in `main`** (branch `feat/grafica` eliminato; la v1 «L'etichetta» è [[2026-11-25-grafica-design]]). Design v2 [[2026-11-27-grafica-v2-design]] approvato sulla bozza `.impeccable/reference/bozza-v2.html`; piano [[2026-11-27-grafica-v2-piano]] **Task 1-6 completati** via subagenti, con revisione per ogni task e revisioni finali di codice e di design. Test frontend: 144. `DESIGN.md` riscritto per la v2. Nome scelto: «Assistente culinario». Livelli di pensiero: [[adr-010-quattro-livelli-pensiero]] |
| Presentazione «Il capolettera» (UI-01, UI-02) | **unita in `main`** (branch eliminato). Design [[2026-11-28-presentazione-design]] approvato il 2026-11-28 sulla bozza `.impeccable/reference/bozza-presentazione.html`. Implementata in `app/frontend` (componente `Presentazione.tsx`, nome nella barra come pulsante che la rilancia, versione lunga 4,5 s alla prima visita e breve 1,3 s poi); verificata nel browser a 1440×900 e 390×844, temi chiaro e scuro. Revisione finale del branch eseguita e correzioni applicate (dissolvenza della chiusura anticipata, Esc, ritocchi); test frontend: 163. |
| Azioni nella voce (UI-01, UI-02) | **unite in `main`** (branch eliminato). Design [[2026-11-28-voce-azioni-design]] approvato sulla bozza `.impeccable/reference/bozza-voce-azioni.html`: il menu fluttuante «•••» è sostituito da una trasformazione della riga (azioni, conferma, rinomina), senza scroll né finestre del browser. Implementata in `VoceConversazione.tsx` (un solo stato `modo`); verificata nel browser a 1440×900 e 390×844, temi chiaro e scuro, sull'ultima voce e sulla voce aperta (correzione: campo di rinomina nella larghezza della barra). Revisione finale del branch eseguita e correzioni applicate (una sola riga trasformata anche da tastiera, contrasto, 320 px). Test frontend: 180. |
| Domande di esempio, ricerca, «Copia» (UI-01, UI-02, UI-04, UI-07) | **unite in `main`** (branch eliminato). Design [[2026-11-28-esempi-cerca-copia-design]] approvato sulla bozza `.impeccable/reference/bozza-esempi-cerca-copia.html` (variante pillole); piano [[2026-11-28-esempi-cerca-copia-piano]] **Task 1-4 completati**. Quattro domande a pillole nella chat vuota (il click riempie il campo, non invia: il testo del campo è ora stato di `VistaChat`); campo «Cerca…» nella barra che filtra per titolo senza accenti né maiuscole; pulsante «Copia» del Markdown sotto le risposte completate, con ripiego per i contesti non sicuri. Verificato nel browser (container ricostruiti, API finte con `page.route`, nessuna richiesta di modifica inviata) a 1440×900 e 390×844, temi chiaro e scuro; correzione emersa: il «+» si schiacciava a 31 px con un elenco lungo e il campo di ricerca saltava filtrando (`flex: none`). Revisione finale del branch eseguita (due correzioni nei documenti). Poi, su richiesta dell'utente (2026-11-28): **una bozza per conversazione** — il testo scritto e non inviato resta nella sua chat e le altre partono vuote; vive solo in memoria (si perde chiudendo o ricaricando la pagina); stato `bozze` (id → testo) in `VistaChat`. Test frontend: 217. |
| Passaggi senza dettaglio (UI-06, [[adr-006-lista-passaggi]]) | (2026-11-28, su segnalazione dell'utente) nella lista dei passaggi si aprono **solo** strumento e ragionamento (quest'ultimo se in corso o con testo); `lettura_prompt`, `scrittura` e `caricamento_modello` non hanno contenuto per il [[contratto-app-agente]] e sono righe semplici senza pulsante (prima aprivano un riquadro vuoto). Righe apribili con freccia e `aria-expanded`. Funzione `haDettaglio` in `ListaPassaggi.tsx`; verificato nel browser a 1440×900 e 390×844, temi chiaro e scuro. Test frontend: 221. |
| Parte RAG | sospesa per decisione dell'utente (non la sviluppa il ruolo Applicazione); il brief resta valido |

Branch: tutto è in `main` e pubblicato su `origin/main` (unioni fast-forward; i branch di lavoro sono stati eliminati dopo l'unione). Il prossimo lavoro del ruolo Applicazione parte da un nuovo branch creato da `main`.

## Regole vincolanti per chi riprende
1. **Prima di scrivere qualsiasi codice**, dire esplicitamente all'utente: "Ora inizio a scrivere il codice: …" e cosa verrà scritto.
2. Dopo ogni blocco di codice: aggiornare il materiale di studio `docs/umani/studio-*.md` e spiegare all'utente il codice in chat (sta imparando Rust).
3. **cargo DEVE girare in WSL (Ubuntu-24.04), non in Windows.** Smart App Control blocca i build script compilati da cargo (`os error 4551`). Comando completo in `app/AGENTS.md` § Comandi (`CARGO_TARGET_DIR=$HOME/cargo-target/traccia4`). Il Rust per Windows resta installato ma non va usato per questo progetto. npm invece funziona in Windows.
4. Per provare l'app senza LM Studio: `docker compose -f docker-compose.yml -f docker-compose.mock.yml up --build`; parole chiave dell'agente finto nel README. Sulla macchina dell'utente la porta 8000 è occupata da altri progetti: per avviare il mock fuori da Docker usare `MOCK_PORTA=8123`.
5. Il volume Docker `progetto_finale_traccia4_app-data` contiene conversazioni di prova; si cancella con `docker compose down -v`.

## Prossimi passi
- **Decisioni dell'utente**: confermare [[adr-009-scelte-implementazione-applicazione]]; DA-17 (lista dei passaggi a righe alternate) in [[domande-aperte]]; quando arriva l'agente vero, togliere l'agente ponte con `git revert 46edb2e`.
- **Rilievi minori lasciati aperti** (nessuno blocca la consegna): accessibilità dei menu (frecce, `aria-expanded`, focus che torna al pulsante), richieste con metodo sbagliato (405) senza la forma `{"errore": …}`, l'evento con `ts_ms` non numerico accettato con l'ora di ricezione, due commit (`642c219`, `0c0d8bc`) senza ID dei requisiti.
- **Grafica v2**: confermare con il ruolo Agente i quattro livelli di [[adr-010-quattro-livelli-pensiero]].
- **Integrazione con i compagni**: quando l'agente vero esiste, aggiungere il servizio `agente` nel `docker-compose.yml` (blocco commentato già presente) e provare con LM Studio.

## In sospeso, fuori dal codice
- **Cartella `agent/` e `agent.zip`** nella root: creati dall'utente, non versionati, contengono copie di `AGENTS.md`, `CLAUDE.md`, `README.md`. Non includerli nei commit; l'utente decide se eliminarli. Anche `.claude/launch.json` (configurazione locale dell'anteprima) non è versionato.
- **Conferme dai compagni** (proposta: entro il 2026-11-27): formato v0.1 di [[contratto-app-agente]] (incluso `ts_ms` intero, DA-18), [[contratto-risultati-ricerca]], struttura delle cartelle e due server MCP ([[adr-007-monorepo]]), domande DA-10..DA-16 e DA-18 in [[domande-aperte]].
