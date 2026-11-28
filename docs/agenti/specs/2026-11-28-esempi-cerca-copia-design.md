---
tags: [design, applicazione, interfaccia]
stato: accettata
aggiornato: 2026-11-28
---

# Design — domande di esempio, ricerca tra le conversazioni, «Copia»

**Approvato dall'utente il 2026-11-28.** Riguarda `app/frontend/` (ruolo Applicazione). Riferimento visivo: bozza `esempi-cerca-copia.html` approvata dall'utente il 2026-11-28 con le domande **a pillole**, da versionare in `.impeccable/reference/bozza-esempi-cerca-copia.html`. Si aggiunge a [[2026-11-27-grafica-v2-design]] senza cambiarne colori e caratteri.

## 1. Perché
- **Domande di esempio:** in aula si fanno partire i casi di prova con un click invece di scrivere davanti a tutti; chi apre l'app capisce subito che tipo di domande può fare.
- **Ricerca:** con decine di conversazioni di prova serve trovare quella giusta.
- **Copia:** incollare le risposte vere nel rapporto di valutazione (CONS-04) e nei messaggi al gruppo.

## 2. Approcci considerati
| Tema | Scelto | Scartati |
|---|---|---|
| Domande che riempiono il campo | **Il testo del campo «sale» a `VistaChat`**, che lo passa a `CampoMessaggio` (componente controllato) e lo imposta al click [Claude] | campo che riceve un comando «riempiti» con un contatore; scrittura diretta nel DOM |
| Ricerca | **Filtro nel browser sull'elenco già caricato, per titolo** [Claude] | ricerca nel testo dei messaggi: richiede un endpoint nuovo nel backend (fuori da questo lavoro) |
| Copia | **`navigator.clipboard.writeText`, con ripiego per i contesti non sicuri** [Claude] | — |
| Aspetto delle domande | **Pillole** (decisione dell'utente) | schede 2×2 con etichetta |

## 3. Comportamento
### 3.1 Domande di esempio (decisioni dell'utente: testi, click che riempie il campo, pillole)
- Compaiono sotto «Benvenuto, accomodati a tavola.» **solo** in una conversazione aperta senza messaggi.
- Testi (in un solo file, es. `src/esempi.ts`, facile da cambiare quando il catalogo del ruolo Agente sarà definito):
  1. «Sono allergico alla frutta a guscio: quali biscotti posso comprare?»
  2. «Confronta due yogurt: quale ha meno zuccheri?»
  3. «Quante volte a settimana si possono mangiare i dolci?»
  4. «Che cereali mi consigli per la colazione di un bambino?»
- Pillole centrate, una per riga quando non ci stanno affiancate, fondo `--superficie-piena`, bordo `--filetto-forte`, raggio pieno, altezza ≥ 44 px; al passaggio bordo `--accento`, leggera ombra e sollevamento di 1 px (nessun movimento con `prefers-reduced-motion`).
- Elenco `<ul aria-label="Domande di esempio">` di `<button>`. Il click **sostituisce** il testo del campo con la domanda e porta il cursore alla fine del campo; **non invia**. Se il campo è disattivato (generazione in corso, modello non disponibile) le pillole sono disattivate anch'esse.

### 3.2 Ricerca tra le conversazioni [scelte di Claude]
- Campo «Cerca…» in cima alla barra, sotto il pulsante «+», solo a barra espansa (e nel pannello su telefono). Nome accessibile «Cerca tra le conversazioni»; icona lente decorativa.
- Filtra mentre si scrive: confronto sul titolo **senza maiuscole e senza accenti** (normalizzazione NFD), spazi iniziali/finali ignorati. I gruppi per giorno restano; i gruppi vuoti spariscono. La parte trovata del titolo è evidenziata con `<mark>`.
- Nessun risultato: «Nessuna conversazione trovata.» al posto dell'elenco.
- Pulsante ✕ «Svuota la ricerca» visibile solo con testo; Esc nel campo svuota (con `stopPropagation`, per non chiudere il pannello su telefono). Il filtro non viene salvato: ricaricando la pagina riparte vuoto.
- Aspetto: pillola alta 40 px, fondo `--su-barra` all'8%; con il focus fondo `--superficie-piena`, testo `--testo`, anello 2 px `--accento`.
- La conversazione aperta resta aperta anche se il filtro la nasconde.

### 3.3 Copia [scelte di Claude]
- Pulsante «Copia» (icona due fogli + testo) in fondo alla riga dei dettagli della risposta, allineato a destra; compare solo su risposte **completate** con testo.
- Copia il testo della risposta così com'è salvato (Markdown), senza fonti, modello né tempi.
- Dopo la copia: icona spunta e testo «Copiata» per 2 s, poi torna «Copia»; un'area `aria-live="polite"` annuncia «Risposta copiata». Se la copia fallisce: «Copia non riuscita» per 2 s.
- `navigator.clipboard.writeText` quando disponibile; altrimenti ripiego con un `<textarea>` temporaneo e `document.execCommand("copy")`, commentato come soluzione per i contesti non sicuri (app aperta via rete da un altro dispositivo).

## 4. Vincoli
Quelli di [[2026-11-27-grafica-v2-design]] §11: un solo `stili.css` con token, nessuna libreria, ogni `@media` dopo la regola base che modifica, bersagli ≥ 44 px (40 px per il campo di ricerca e il pulsante Copia, che non sono azioni primarie; 32 px per la ✕ «Svuota la ricerca» dentro il campo, come nella bozza approvata), temi chiaro e scuro, codice spiegabile alla lavagna (ORG-01), test per ogni comportamento sopra. Nessuna modifica al backend né ai contratti.
