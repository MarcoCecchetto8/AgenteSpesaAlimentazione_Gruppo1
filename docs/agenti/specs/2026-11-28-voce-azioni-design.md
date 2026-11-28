---
tags: [design, applicazione, interfaccia, barra-laterale]
stato: accettata
aggiornato: 2026-11-28
---

# Design — rinomina ed elimina «nella voce»

**Approvato dall'utente il 2026-11-28.** Riguarda `app/frontend/` (ruolo Applicazione), componente `VoceConversazione` e i suoi stili. Riferimento visivo: bozza approvata `menu-voce-proposte.html`, opzione **B «La voce si trasforma»** (scelta dall'utente il 2026-11-28), da versionare in `.impeccable/reference/bozza-voce-azioni.html`. Modifica [[2026-11-27-grafica-v2-design]] §5 (voci della barra) senza cambiarne colori e caratteri.

## 1. Perché (problema segnalato dall'utente)
- **Difetto:** aprendo «•••» su una voce compare uno scroll verticale nella barra. Causa verificata: `.voce-menu` è `position: absolute; top: 100%` dentro `.gruppi`, che ha `overflow-y: auto`; il menu allunga l'area scorrevole (misurato: +90 px) e, sull'ultima voce, finisce fuori vista.
- **Aspetto:** il menu, il campo di rinomina (casella bianca con bordo nero) e la conferma di eliminazione (`window.confirm`, finestra grigia del browser) non sono nello stile dell'app.
- Il menu non si chiude con Esc né con un click fuori.

## 2. Approcci considerati
| Approccio | Esito |
|---|---|
| A — menu a scheda che galleggia (aperto verso l'alto in fondo alla lista), conferma dentro il menu | scartato dall'utente |
| **B — la voce stessa si trasforma: azioni, conferma e rinomina occupano la riga** | **scelto dall'utente** |
| C — menu + scheda centrata con sfondo sfocato per rinomina ed elimina | scartato dall'utente |

B elimina alla radice il difetto: niente elementi in posizione assoluta dentro la zona che scorre.

## 3. Comportamento (decisioni dell'utente: forma B; il resto sono scelte di Claude, da verificare)
1. **Riposo:** voce come oggi (titolo, ora · modello, «•••» visibile al passaggio, con il focus, sulla voce aperta e sempre su telefono).
2. **Azioni** (click su «•••»): la riga mostra il titolo attenuato a sinistra e tre pulsanti tondi a icona da 40 px: **matita** «Rinomina», **cestino** «Elimina» (colore `--errore`; sulla voce aperta, che ha fondo `--selezione`, usa il colore del testo della voce per restare leggibile), **✕** «Chiudi». Nomi accessibili come indicati; il focus va sulla matita.
3. **Conferma eliminazione** (cestino): la riga diventa rosa tenue (`--errore` al 14% sul fondo della barra) con «Eliminare?» e due pulsanti a pillola «Annulla» (contorno) ed «Elimina» (pieno `--errore`). Il focus va su «Annulla» (scelta sicura). Il gruppo ha nome accessibile «Eliminare la conversazione «<titolo>»?». `window.confirm` non si usa più.
4. **Rinomina** (matita): la riga diventa un campo arrotondato (fondo `--superficie-piena`, anello 2 px `--accento`) con il titolo selezionato, un pulsante ✓ «Salva» e un ✕ «Annulla»; sotto, in piccolo, «Invio per salvare · Esc per annullare». Validazione e messaggi d'errore come oggi (`validaTitolo`, errore del backend), mostrati sotto il campo in `--errore`.
5. **Chiusura:** Esc (con `stopPropagation`, come oggi nella rinomina, per non chiudere il pannello su telefono) o un click fuori dalla voce tornano a riposo; dopo la chiusura il focus torna su «•••» (o sul titolo dopo un salvataggio). Il click fuori chiude la voce **senza spostare il focus**, che resta su ciò che l'utente ha cliccato (decisione del 2026-11-28, durante l'implementazione); Esc, ✕ «Chiudi» e «Annulla» riportano il focus su «•••». Anche il fuoco che esce dalla voce con la tastiera (`focusin` fuori dalla `<li>`) la chiude. Una sola voce alla volta è trasformata: aprire «•••» su un'altra voce chiude la precedente (è un click fuori).
6. Nessun elemento in posizione assoluta dentro `.gruppi`: tutto è nel flusso della riga.

## 4. Vincoli
Quelli di [[2026-11-27-grafica-v2-design]] §11: un solo `stili.css` con token, nessuna libreria, ogni `@media` dopo la regola base che modifica, bersagli ≥ 40–44 px, temi chiaro e scuro, codice spiegabile alla lavagna (ORG-01). I test esistenti di rinomina in `BarraLaterale.test.tsx` vanno aggiornati al nuovo flusso (stessi nomi accessibili dove possibile: «Menu conversazione», «Rinomina», «Nuovo titolo»).
