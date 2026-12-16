---
tags: [design, applicazione, interfaccia, animazione]
stato: accettata
aggiornato: 2026-12-15
---

# Design — animazione di presentazione «Il capolettera»

> **Aggiornata dalla grafica v3** ([[2026-12-15-grafica-v3-design]] §6): restano validi tempi (lunga 4,5 s, breve 1,3 s), comportamento (prima visita/visite successive, Esc e clic chiudono, movimento ridotto, attesa dei caratteri al massimo 800 ms) e struttura per i test (19 `tspan` con `--i`). Cambia l'aspetto: al posto della «A» in IM Fell tracciata a mano, il sacchetto-mascotte cade sul banco e il nome viene timbrato lettera per lettera in Bricolage Grotesque, con una linea a zig-zag al posto dello svolazzo.

**Approvato dall'utente il 2026-11-28.** Riguarda `app/frontend/` (ruolo Applicazione). Branch: `feat/presentazione-e-personalizzazione`. Riferimento visivo vincolante: bozza `.impeccable/reference/bozza-presentazione.html` (proposta 2) approvata dall'utente il 2026-11-28; si aggiunge allo stile di [[2026-11-27-grafica-v2-design]] senza cambiarlo.

## 1. Perché
L'utente vuole che l'app si presenti all'apertura con un'animazione elegante, classica e «di famiglia», coerente con il benvenuto in caratteri Fell. Serve anche ad aprire la dimostrazione in aula.

**Fuori perimetro (deciso dall'utente):** la personalizzazione con età, altezza, peso, sport. COM-09 esclude la gestione di profili; non si implementa.

## 2. Cosa si vede (decisioni dell'utente)
- Animazione «Il capolettera»: una grande **«A»** in IM Fell French Canon, colore `--accento`, si disegna tratto dopo tratto e poi si riempie; il resto del nome **«ssistente culinario»** in EB Garamond compare lettera per lettera, attaccato alla «A» (come la «B» del benvenuto); sotto corre uno **svolazzo**. Alla fine lo strato svanisce (dissolvenza con leggero ingrandimento e sfocatura) e resta l'app.
- **Prima apertura in assoluto: versione lunga, 4,5 s.** Tempi: «A» tracciata e riempita 0–2,2 s; lettere da 2,0 s, una ogni 55 ms; svolazzo 2,6–3,7 s; dissolvenza 3,8–4,5 s.
- **Ogni apertura successiva (anche ricaricando la pagina): versione breve, 1,3 s.** Tempi: «A» cresce già piena 0–0,45 s; lettere da 0,2 s, una ogni 15 ms; svolazzo 0,5–0,85 s; dissolvenza 0,9–1,3 s.
- **Click sul nome «Assistente culinario» nella barra laterale → riparte la versione lunga** (per la presentazione in aula).

## 3. Approcci considerati
| Approccio | Pro | Contro | Esito |
|---|---|---|---|
| **Componente React `Presentazione` sopra l'app, animazioni CSS in `stili.css`** | stessi schemi del resto del frontend, testabile con Vitest, un solo file CSS | parte quando React è montato (qualche ms dopo il primo disegno) | **scelto** [Claude, l'utente ha delegato il come] |
| Animazione scritta in `index.html` prima di React | parte all'istante | logica fuori da React e senza test; un posto in più da spiegare (ORG-01) | scartato |
| Libreria di animazioni (GSAP, Framer Motion) | curve e sequenze comode | vietata dal vincolo «nessuna libreria» ([[2026-11-25-grafica-design]] §8); peso inutile per un SVG | scartato |

## 4. Comportamento (scelte di Claude, da verificare)
1. **Memoria della prima volta:** chiave `localStorage` `presentazione-vista` = `"1"`, letta e scritta con `leggiPreferenza` / `salvaPreferenza` di `src/stato/preferenze.ts` (mai eccezioni). Si salva **all'avvio** della versione lunga, così chi ricarica a metà non la rivede intera. Se `localStorage` non è disponibile la chiave risulta assente: si vede la lunga (caso raro, accettato).
2. **Durata:** lo strato si smonta con un timer di 4,5 s / 1,3 s (non con `animationend`: è testabile con i timer finti di Vitest e non dipende da quale animazione finisce per ultima). Le durate CSS e quelle del timer stanno in costanti con lo stesso valore, commentate.
3. **Saltare:** click sullo strato o tasto **Esc** → lo strato si chiude subito (dissolvenza 0,2 s). *Nota di implementazione:* due livelli (strato esterno con `transition`, scena interna con l'animazione di uscita), perché un'opacità guidata da un'animazione non può avviare una transition quando l'animazione viene tolta. Esc è ascoltato in fase di cattura sulla finestra con `stopPropagation`, così non chiude anche il pannello del telefono (decisione 2026-11-28).
4. **Movimento ridotto** (`prefers-reduced-motion: reduce`): sotto l'impostazione del sistema operativo si applica la regola globale del progetto (`animation: none !important`): il nome DEVE comparire già completo (nessun tracciamento, cascata o svolazzo animato) e lo strato DEVE sparire alla fine dei 1,3 s **senza dissolvenza**; la durata è 1,3 s anche alla prima apertura. *Decisione presa durante l'implementazione (2026-11-28) dal controllore: sostituisce la dissolvenza 0,9–1,3 s prevista in origine, incompatibile con la regola globale.*
5. **Caratteri:** l'animazione parte dopo il caricamento di IM Fell French Canon ed EB Garamond (`document.fonts.load`), con un'attesa massima di 800 ms; nel frattempo lo strato mostra solo il fondo, così l'app non lampeggia prima di essere coperta.
6. **Accessibilità:** lo strato è decorativo (`aria-hidden="true"`), non intrappola il focus; il nome nella barra diventa un `<button>` con testo visibile «Assistente culinario» e descrizione per gli screen reader «Rivedi la presentazione» (`aria-describedby`). Bersaglio ≥ 44 px.
7. **Disposizione:** strato `position: fixed; inset: 0`, sopra tutto (anche il pannello del telefono, `z-index` 50), fondo `--fondo`; SVG largo `min(92vw, 640px)`, centrato. Funziona in tema chiaro e scuro.
8. **Colore dello svolazzo:** `--selezione` (mango nel chiaro, giallo nello scuro) al posto dell'oro della bozza, per restare nella palette di [[2026-11-27-grafica-v2-design]] §3.1 senza aggiungere un token.
9. L'app sotto lo strato si carica normalmente (elenco conversazioni, modelli) durante l'animazione.

## 5. Test attesi
Prima apertura → versione lunga e chiave salvata; apertura successiva → breve; Esc e click chiudono; il timer smonta lo strato; click sul nome → lunga; movimento ridotto → nessuna classe di tracciamento.

## 6. Vincoli
Validi quelli di [[2026-11-27-grafica-v2-design]] §11 (un solo file CSS con token, nessuna libreria, codice spiegabile alla lavagna, test verdi) e la regola: ogni `@media` dopo le regole base che modifica. Materiale di studio in `docs/umani/studio-frontend.md` aggiornato.
