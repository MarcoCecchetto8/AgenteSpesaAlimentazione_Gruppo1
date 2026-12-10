---
tags: [adr, decisione, agente, fonti, rag]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-018 — Fonti mostrate: solo quelle citate dal modello e presenti nei risultati del turno

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

## Contesto
- COM-05: ogni informazione tratta dai documenti va accompagnata dalla fonte; le fonti devono essere nei risultati di `cerca_linee_guida`.
- [[contratto-risultati-ricerca]]: i passaggi poco sopra la soglia possono non essere pertinenti; il consumatore deve verificarli.
- L'app mostra una riga «Fonte: …» per ogni fonte ricevuta, senza numeri. In TC-04 il modello deve dichiarare che le linee guida non trattano l'argomento.

## Decisione (dell'utente, ruolo Agente, 2026-11-30)
- Il modello riceve ogni passaggio con l'etichetta `[direttiva N, pag. P]` e cita con quel formato (esempio nel prompt).
- A fine turno il codice riconosce le citazioni nel testo con un'espressione regolare **tollerante** e manda come fonti solo i risultati del turno con la stessa coppia (direttiva, pagina), senza doppioni. Nessuna citazione → nessuna fonte.
- Protezioni: etichette pronte da copiare, esempio nel prompt, sintesi di `cerca_linee_guida` con le etichette trovate (visibile nel dettaglio del passaggio), log «ricevuti / citati / non validi» usato anche per scegliere il modello (DA-14).

## Alternative valutate
| Opzione | Esito |
|---|---|
| (a) tutte le fonti restituite nel turno | scartata: mostra passaggi non usati e contraddice la risposta in TC-04 |
| **(b) solo le fonti citate e verificate** | **scelta** |
| (c) (b) con ripiego su (a) se il modello non cita | scartata: ripropone il problema di TC-04 |

## Conseguenze
- Se un modello non cita, la risposta resta senza fonti e TC-01 fallisce con quel modello: limite del modello, dichiarato nel rapporto; nel README si consigliano modelli che citano.
- Una citazione inventata nel testo non diventa mai una fonte, ma resta nel testo già inviato: registrata come errore nei casi di prova.
- Dettagli: [[2026-11-30-agente-design]] § 12.
