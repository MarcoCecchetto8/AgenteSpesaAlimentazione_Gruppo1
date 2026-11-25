---
tags: [adr, decisione, applicazione, implementazione]
stato: proposta
aggiornato: 2026-11-25
---

# ADR-009 — Scelte prese durante l'implementazione del componente Applicazione

## Contesto
Il componente Applicazione è stato implementato il 2026-11-24/25 seguendo [[2026-11-24-applicazione-piano]], un task alla volta, con un agente implementatore e un revisore per task e una revisione finale dell'intero branch `feat/applicazione`. Dove il piano o il design [[2026-11-24-applicazione-design]] non dicevano abbastanza, l'agente coordinatore ha deciso. Questo ADR raccoglie quelle decisioni perché l'utente le possa confermare o ribaltare.

Stato `proposta`: le scelte marcate **[utente]** sono già state decise dall'utente; tutte le altre sono dell'agente e DEVONO essere confermate. Ogni voce riporta il costo se la scelta fosse sbagliata.

## Decisioni

### Ambiente e repository
| # | Decisione | Perché | Costo se sbagliata |
|---|---|---|---|
| 1 | **[utente]** Rust si compila e si testa dentro **WSL Ubuntu-24.04** (`CARGO_TARGET_DIR=$HOME/cargo-target/traccia4`). | Smart App Control di Windows blocca i build script di cargo (`os error 4551`). Comando completo in `app/AGENTS.md`. | Nessuno per i compagni: su Linux/macOS valgono i comandi semplici. |
| 2 | `.gitattributes` forza fine riga LF per `*.sql`, `*.sh`, `Dockerfile`. | `sqlx::migrate!` calcola un checksum dei byte della migrazione: CRLF e LF darebbero DB incompatibili tra build Windows e Linux/Docker. | Nullo. |
| 3 | Il codice dell'app sta sul branch `feat/applicazione`, non su `main`. | Isolare il lavoro finché non è revisionato. | Nullo: unione o rinomina in qualsiasi momento. |

### Backend
| # | Decisione | Perché | Costo se sbagliata |
|---|---|---|---|
| 4 | `reqwest` **senza TLS** (`default-features = false`). | L'agente si raggiunge in `http` dentro il compose; evita OpenSSL in WSL e nell'immagine. | Aggiungere la feature `rustls-tls` se un giorno servisse HTTPS. |
| 5 | Titolo: si considerano i primi 51 caratteri e si taglia all'ultimo spazio con indice ≤ 50, poi `…`; senza spazi, 50 caratteri + `…`. | "Senza spezzare le parole" (design) e coerenza con il test d'esempio del piano. | Titolo di una parola più corto o più lungo. |
| 6 | La cronologia inviata all'agente **include** il messaggio utente corrente; si esclude solo il segnaposto assistente `in_corso`. | Senza il messaggio corrente l'agente non avrebbe la domanda. | — |
| 7 | Lo slot globale si libera **prima** di inviare `fine` al browser; il `Drop` della guardia resta la garanzia per errori e panic. | Un nuovo invio subito dopo `fine` non riceve un falso 409. Verificato senza race in revisione. | — |
| 8 | Se il task di generazione va in panic, il messaggio resta `in_corso` finché `recupera_interrotti` non lo marca in errore al riavvio. | Coerente con design §8 e Review Focus 4; un panic non è un caso previsto. | Messaggio "Risposta in corso…" fino al riavvio. |
| 9 | `ts_ms` dell'agente: richiesto **intero** nel contratto; per robustezza l'app accetta anche un decimale (lo tronca) e, se manca, usa l'istante di ricezione. Un passaggio chiuso da un timeout usa come fine il maggiore tra l'ultimo `ts_ms` e l'ora attuale. | Un agente Python che manda `time.time()*1000` (decimale) faceva scartare ogni evento. | Piccolo sfasamento se gli orologi di agente e app differiscono (stesso host: trascurabile). |
| 10 | Il campo `strumento_invocazione_id` viaggia in `passaggio_inizio` (facoltativo) e si salva nel DB. | La colonna era prevista dal design §6 ma restava sempre vuota. | — |
| 11 | Errori del database: il dettaglio va nei log, all'utente arriva "Errore interno del server.". Testi italiani aggiunti per 404/409/422 di `avvia` e per il codice `errore_interno`. | Non esporre dettagli tecnici; i Global Constraints non elencavano questi testi. | Testi da ritoccare. |

### Agente finto e test
| # | Decisione | Perché | Costo se sbagliata |
|---|---|---|---|
| 12 | L'agente finto scrive il formato v0.1 con `json!` letterali, **senza** riusare i tipi di `agente.rs`. | Una controparte indipendente verifica davvero il parser. | Nomi dei campi duplicati nel mock. |
| 13 | Il codice d'errore dello scenario `[errore]` del mock è `lm_studio_non_raggiungibile` (inventato: il contratto non elenca codici). | Serviva un esempio realistico. | Da allineare quando il ruolo Agente fisserà i codici (DA-10). |

### Frontend
| # | Decisione | Perché | Costo se sbagliata |
|---|---|---|---|
| 14 | Selettore del modello come elenco personalizzato con `aria-disabled` (non `<select>`). | Un `<option disabled>` non riceve click: il messaggio "Disattivato: …" non comparirebbe mai. | — |
| 15 | La durata nella riga riassuntiva è l'**intervallo reale** (`max(fine) − min(inizio)`), non la somma delle durate. | Strumenti paralleli e fase di ragionamento aperta durante gli strumenti si sovrappongono: la somma contava due volte. | — |
| 16 | Lo scorrimento automatico segue la risposta solo se l'utente è già vicino al fondo (e sempre quando invia). | Durante una risposta lunga l'utente deve poter risalire a leggere i passaggi. | — |
| 17 | Se l'agente risponde a `/health` ma `/models` fallisce (es. LM Studio spento), il selettore mostra "Elenco modelli non disponibile". | Il selettore spento senza spiegazione confondeva. | Testo da ritoccare. |

### Docker
| # | Decisione | Perché | Costo se sbagliata |
|---|---|---|---|
| 18 | Build Rust con cache BuildKit (`--mount=type=cache`) e `--locked`, senza `cargo-chef`. | Più semplice da spiegare alla lavagna. | Su una CI senza cache la build parte da zero. |
| 19 | Il compose pubblica la porta come `127.0.0.1:8080:8080`. | App senza autenticazione (COM-09) con dati sulle allergie: raggiungibile solo dal PC stesso. | Per una demo da un altro dispositivo va cambiata la riga `ports` (spiegato nel commento). |
| 20 | `extra_hosts: host.docker.internal:host-gateway` sta nel blocco (commentato) del servizio `agente`, non in `app`. | Solo l'agente parla con LM Studio; l'app non lo raggiunge mai (design §2). | — |

## Non deciso qui
- Se `tool_start` debba chiudere la fase aperta (lista passaggi a righe alternate "Ragionamento / strumento") → [[domande-aperte]] DA-17.
- Formato definitivo del contratto con l'agente → DA-10.
