---
tags: [decisioni, umani, studio, presentazione]
stato: bozza
aggiornato: 2026-11-24
---

# Le nostre decisioni, spiegate

Versione "da lavagna" delle decisioni tecniche. Quella ufficiale e precisa è negli ADR collegati.

## Perché React + Rust + SQLite → [[adr-001-stack-applicazione]]
- **React** per l'interfaccia: è lo standard, ci sono librerie pronte per mostrare il Markdown con le tabelle (ci servono per confrontare i prodotti).
- **Rust** per il backend: l'abbiamo scelto per **imparare un linguaggio solido**. Cosa significa "solido":
  - il compilatore ti **obbliga** a gestire gli errori (`Result`): non puoi "dimenticarti" che l'agente può non rispondere;
  - non esiste `null`: se un valore può mancare lo dichiari (`Option`) e il compilatore ti costringe a gestirlo;
  - con `sqlx` le query SQL sono **controllate quando compili**: se sbagli il nome di una colonna, non parte.
- **Attenzione alla parola "velocità"**: Rust è velocissimo, ma qui non si vedrà. Il modello locale ci mette secondi per rispondere, il backend millisecondi. Se il docente chiede "perché Rust per la velocità?", la risposta onesta è: *per la solidità; la velocità qui la decide il modello*.
- **SQLite**: un database che sta tutto in un file. Niente server da configurare; basta metterlo su un volume Docker per non perderlo ai riavvii.
- **Piano B**: se al **3 dicembre** il backend Rust non funziona ancora, si passa a Python/FastAPI senza toccare il resto.

## Perché l'agente non ha memoria → [[adr-002-agente-http-stateless]]
L'agente dei compagni riceve a ogni domanda **tutta la chat** dal nostro backend. Vantaggi:
- le chat stanno in un solo posto (il nostro DB): niente due copie che possono divergere;
- il requisito "l'agente vede solo la chat selezionata" è rispettato automaticamente;
- se dici "sono allergico alle noci" al primo messaggio e chiedi di un prodotto al quinto, l'agente lo sa perché ha tutta la cronologia.

Contro: chat molto lunghe possono non entrare nella "memoria di lavoro" (contesto) del modello. Da decidere come tagliarle.

## Perché l'utente sceglie il modello → [[adr-004-scelta-modello-dal-client]]
Invece di decidere noi un modello, l'interfaccia mostra **i modelli installati in LM Studio** e l'utente sceglie. Come facciamo a sapere cosa sa fare ogni modello? LM Studio ha un indirizzo (`/api/v1/models`) che, per ogni modello, dice:
- se è **già caricato** in memoria (altrimenti la prima risposta sarà lenta, perché va caricato: possiamo avvisare l'utente);
- se è **addestrato per usare strumenti** (fondamentale per noi: senza strumenti l'agente non può cercare i prodotti);
- se sa **ragionare** (thinking) e con quali livelli di intensità.

La scelta vale **per conversazione**: ogni chat ricorda il suo modello, così riaprendola sai con cosa è stata fatta. Il modello si può **cambiare a metà chat**: ogni risposta salva il modello che l'ha prodotta (con le metriche), quindi si vede sempre chi ha risposto cosa. Utile per i casi di prova: stessa domanda, due modelli, confronto diretto.

I modelli che **non sanno usare strumenti** compaiono nell'elenco ma grigi e non selezionabili. Se ci premi sopra, appare la spiegazione: "disattivato per mancanza di supporto al tool calling". Perché non nasconderli? Così l'utente non si chiede "dov'è finito il mio modello?" e capisce il motivo.

Quindi: se il modello ragiona, compare il selettore di intensità e vediamo il ragionamento scorrere; se non ragiona, niente selettore e niente riquadro. La **risposta arriva sempre pezzo per pezzo** (streaming).

Due dettagli da sapere per la presentazione:
- serve **LM Studio 0.4.8 o successivo**: le versioni precedenti non accettano l'impostazione dell'intensità;
- il ragionamento **viene salvato** nel database: riaprendo una chat lo ritrovi in un riquadro chiuso, che puoi aprire per vedere come il modello è arrivato alla risposta. Ottimo per spiegare i casi di prova alla lavagna;
- il ragionamento **non viene rimandato al modello** nei messaggi successivi: lo mostriamo all'utente, ma al modello rimandiamo solo domande e risposte. Lo raccomandano gli stessi produttori di questi modelli.

## Cosa mettiamo in più nell'interfaccia → [[adr-005-funzionalita-interfaccia]]
- **Pannello "Strumenti utilizzati"**: sotto ogni risposta, chiuso di default, mostra quali strumenti l'agente ha chiamato, con quali parametri, con che esito e in quanto tempo. È la prova visibile che l'agente ha "scelto lo strumento giusto" (casi di prova TC-02 e TC-03).
- **Rinomina ed elimina chat**: per tenere ordinate le decine di chat di prova.
- **Titolo della chat** = inizio del primo messaggio (circa 50 caratteri). Non lo facciamo generare al modello: costerebbe secondi e potrebbe fallire.

## Cosa vede l'utente mentre l'agente lavora → [[adr-006-lista-passaggi]]
Dentro la risposta compare una **lista di passaggi** che si allunga: "Caricamento modello", "Lettura domanda", "Ragionamento", "cerca_prodotto · «Oro Saiwa»", … "Scrittura risposta". Ogni passaggio finito ha la spunta e la durata.
- Il **ragionamento in corso** è aperto e scorre in diretta; quando finisce si chiude da solo.
- Se l'agente fa più giri, vedi più righe "Ragionamento" alternate agli strumenti: è il **ciclo dell'agente** reso visibile (ottimo da indicare alla lavagna).
- A risposta finita la lista diventa una riga ("9 passaggi · 4 strumenti · 18,2 s") che puoi riaprire; ogni riga si apre per vedere il ragionamento o i dettagli dello strumento.

Questa lista **sostituisce** il riquadro del ragionamento e il pannello strumenti separati: un solo elemento invece di tre.

## Perché un solo repository per tutti → [[adr-007-monorepo]]
Tutto il gruppo lavora nello stesso repository: `app/` (interfaccia e backend), `agente/` (agente e strumenti), `rag/` (documenti e ricerca), più `docs/` condivisa. La traccia chiede comunque di consegnare un unico repository con tutti i componenti.

La cartella `docs/agenti/` e il file `AGENTS.md` sono il "regolamento" che ogni agente AI legge prima di lavorare, chiunque di noi lo stia usando. Dicono: quali sono i requisiti, quali decisioni sono già prese, quali formati usare per parlarsi tra componenti e **di non toccare le cartelle degli altri** senza accordo. `AGENTS.md` è letto da molti strumenti (Codex, Cursor, …); `CLAUDE.md` si limita a importarlo, così le regole esistono una volta sola.

## Perché il catalogo dei prodotti sta nel repository → [[adr-003-catalogo-off-versionato]]
Open Food Facts permette poche richieste al minuto **per indirizzo IP**, e tutta l'aula esce con lo stesso IP. Se il nostro sistema chiamasse OFF durante la demo, potremmo restare bloccati per colpa delle altre squadre. Quindi lo scarichiamo **una volta**, lo salviamo in un file nel repository e da lì in poi lavoriamo offline.
