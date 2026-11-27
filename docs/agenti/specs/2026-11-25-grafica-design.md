---
tags: [design, applicazione, interfaccia, grafica]
stato: accettata
aggiornato: 2026-11-27
---

# Design — nuova grafica dell'interfaccia ("L'etichetta")

> **Parzialmente superato** il 2026-11-27 da [[2026-11-27-grafica-v2-design]] (§4, §6, §7 punti 2–3).

**Approvato dall'utente il 2026-11-25** (compresi i testi del §7). Riguarda solo `app/frontend/` (ruolo Applicazione). Contesto di prodotto in `PRODUCT.md` (root); contratto di direzione per gli strumenti di design in `.impeccable/surfaces/app-frontend.md`.

## 1. Perché
L'interfaccia attuale è un'impalcatura funzionale senza identità (grigio + blu generico) e **su telefono è rotta**: la barra laterale occupa tutto lo schermo. L'utente vuole una grafica **calda e amichevole, con colori che ricordano il cibo**, con la calma e la struttura della chat di claude.ai, usabile su **telefono, PC e proiettore in aula**.

## 2. Obiettivi, non obiettivi, anti-obiettivi
- **Obiettivi**: identità visiva propria; layout adattivo (telefono ↔ desktop); leggibilità da proiettore; dettagli tecnici (passaggi, fonti, metriche) chiari ma in secondo piano; attese lunghe sempre "vive".
- **Non obiettivi**: nuove funzioni, modifiche al backend, al contratto con l'agente o al DB; tema scuro; logo disegnato.
- **Anti-obiettivi** (il risultato è sbagliato anche se funziona): sembra un clone grigio di un chatbot qualsiasi; sembra una trattoria kitsch; colori tenui che spariscono al proiettore; codice CSS che il gruppo non sa spiegare alla lavagna (ORG-01).

## 3. Approcci considerati (scelta dell'utente sulla pagina di decisione, 2026-11-25)
| Direzione | Idea | Esito |
|---|---|---|
| **L'etichetta** | ogni risposta ha la sua "etichetta nutrizionale": strumenti, fonti, tempi; barra verde oliva, fondo farina, inchiostro nero, pomodoro per ciò che accade ora | **scelta** |
| Piastrelle di cucina | bianco smaltato, fascia a maiolica, colori dell'orto | scartata: rischio "trattoria", più prevedibile |
| Chat calda standard | la chat avorio tipica degli assistenti AI | scartata: senza carattere, sbiadisce al proiettore |

## 4. Sistema visivo (token CSS in `:root`)
### 4.1 Colori — ogni colore ha **un solo compito**
| Token | Valore | Compito |
|---|---|---|
| `--inchiostro` | `#1D1B16` | testo, filetti dell'etichetta, bordi forti |
| `--inchiostro-tenue` | `#4A463D` | testo secondario (contrasto ≥ 7:1 su farina) |
| `--farina` | `#F2EFE8` | fondo dell'area conversazione |
| `--carta` | `#FFFFFF` | superfici: messaggio utente, etichetta, campo messaggio, tabelle |
| `--filetto-tenue` | `#DDD8CC` | separatori leggeri |
| `--oliva` | `#3E4A2F` | barra laterale (fondo) e voce aperta |
| `--oliva-chiaro` | `#56633F` | voce aperta / hover nella barra |
| `--su-oliva` | `#F4F1E8` | testo sulla barra |
| `--pomodoro` | `#B83C26` (scurito da #C8442D il 2026-11-25 per contrasto AA su --farina, come consentito da questa sezione) | **solo** azione di invio, passaggio in corso, errori |
| Nutri-Score A–E | `#038141 #85BB2F #FECB02 #EE8100 #E63E11` | **solo** dati nutrizionali (MAI per stati dell'interfaccia) |

I valori esatti POSSONO essere ritoccati in implementazione per rispettare il contrasto WCAG AA (testo normale ≥ 4.5:1), verificato anche pensando al proiettore.

### 4.2 Caratteri
- Una sola famiglia: **Archivo** (pesi 400, 500, 700, 900), **ospitata localmente** con il pacchetto npm `@fontsource/archivo` (nuova dipendenza): nessuna chiamata a Google Fonts dal browser, funziona anche senza Internet in aula. Ripiego: `system-ui, sans-serif`.
- Corpo del testo 17–18 px (leggibile da proiettore), interlinea 1.6; cifre tabellari (`font-variant-numeric: tabular-nums`) in etichetta, tabelle e tempi.
- Nell'etichetta il rango si esprime con **peso e spessore dei filetti**, non con dimensioni diverse.

## 5. Disposizione
- **Desktop (≥ 900 px)**: barra laterale oliva fissa (≈ 288 px) + area destra con barra superiore (titolo + selettori) e **colonna di lettura centrata** (max ≈ 760 px); campo messaggio ancorato in basso, stessa larghezza della colonna.
- **Telefono (< 900 px)**: la barra laterale diventa un **pannello a scomparsa** aperto da un pulsante menu nella barra superiore (si chiude scegliendo una conversazione, con il tasto Esc o toccando fuori); i selettori vanno a capo sotto il titolo; colonna a tutta larghezza con margini di 16 px; bersagli tattili ≥ 44 px.
- **Proiettore**: nessuna modalità separata; ci pensano corpo del testo grande e contrasti forti.

## 6. Componenti
| Componente | Cosa cambia |
|---|---|
| Barra laterale | fondo oliva; in alto nome del prodotto + sottotitolo "Assistente per la spesa e l'alimentazione"; pulsante "Nuova conversazione" chiaro su oliva; voci **raggruppate per giorno** ("Oggi", "Ieri", poi data); sotto il titolo ora e modello; voce aperta evidenziata con fondo oliva chiaro e barretta a sinistra (UI-02). Menu "…" (Rinomina/Elimina) invariato nelle funzioni |
| Barra superiore | titolo conversazione + selettori modello e ragionamento come "pillole" con bordo inchiostro; su telefono pulsante menu a sinistra |
| Messaggio utente | scheda bianca a destra con bordo tenue (UI-03) |
| Lista passaggi (ADR-006) | sopra la risposta; riga riassuntiva con spunta oliva; passaggio in corso con indicatore pomodoro + cronometro; un passaggio appena concluso resta evidenziato ~1 s prima di tornare normale |
| Risposta | testo semplice, senza fumetto (UI-04, stile claude.ai); tabelle Markdown su carta bianca con filetto spesso sotto l'intestazione |
| **Etichetta della risposta** (elemento firma) | riquadro bianco con bordo inchiostro 2–3 px, sotto la risposta, che **riunisce Fonti (UI-05) e Metriche**: titolo, filetto spesso, righe "Fonti" (documento · direttiva · sezione · pagina · link), "Modello", "Ragionamento", "Primo token · velocità", "Durata"; se ci sono strumenti, una riga riassuntiva "Strumenti usati: N" (il dettaglio resta nella lista passaggi, ADR-006). Compare solo quando c'è almeno un dato |
| Errori | riquadro con bordo e testo pomodoro dentro la conversazione (UI-P03); banner di errore globale con lo stesso stile |
| Campo messaggio | scheda bianca con bordo inchiostro 2 px e pulsante invio pomodoro (icona freccia con `aria-label="Invia"`); Invio invia (UI-07); durante l'attesa l'indicatore compare sopra il campo e l'invio è bloccato (UI-04) |
| Stato vuoto | stesso testo di oggi, impaginato con calma al centro della colonna |

Movimento: solo transizioni brevi (apertura pannello, evidenza del passaggio concluso); tutto disattivato con `prefers-reduced-motion`.

## 7. Testi
I testi restano quelli del piano, tranne queste **aggiunte/modifiche da approvare**:
1. Intestazioni dei gruppi nella barra: "Oggi", "Ieri", poi la data.
2. Titolo del riquadro firma: "Etichetta della risposta" (oggi "Fonti" + riga metriche separate).
3. Livelli di ragionamento `off`/`on` mostrati come "spento"/"acceso" (il valore inviato resta quello di LM Studio).
4. Pulsante "Invia" → icona con nome accessibile "Invia".
5. Nome del prodotto in testa alla barra: **da scegliere** (vedi §9).

## 8. Vincoli tecnici
- Resta un **unico file CSS** (`src/stili.css`) con variabili in `:root`; nessuna libreria di componenti, nessun framework CSS. Ogni regola non ovvia ha un commento sul perché.
- La logica (stato, SSE, API) NON cambia. I componenti cambiano solo nel markup necessario (raggruppamento per giorno, pannello a scomparsa, etichetta).
- I test esistenti (56) DEVONO continuare a passare; si aggiornano solo dove il markup cambia di proposito, e si aggiungono test per raggruppamento per giorno e apertura/chiusura del pannello.
- Il materiale di studio `docs/umani/studio-frontend.md` va aggiornato (CSS responsive, variabili, font locali).

## 9. Da decidere
- **Nome del prodotto** (l'utente ha chiesto proposte).
