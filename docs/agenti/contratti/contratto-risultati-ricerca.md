---
tags: [contratto, rag, retrieval]
stato: bozza
aggiornato: 2026-11-24
---

# Contratto risultati di `cerca_linee_guida`

**Stato `bozza`.** Proprietario: ruolo Documenti e retrieval. Va documentato nel README (COM-10).

## Campi obbligatori per ogni passaggio (da C-T01 e C-D03)
| Campo | Tipo | Note |
|---|---|---|
| `testo` | string | contenuto del chunk |
| `direttiva` | string | capitolo delle linee guida CREA 2018; usato anche come filtro (C-D04) |
| `sezione` | string | sezione all'interno della direttiva |
| `pagina` | integer | pagina del PDF di origine |
| `punteggio` | number | similarità; specificare scala e verso (più alto = più rilevante?) |

## Campi proposti (non richiesti dalla traccia)
| Campo | Motivo |
|---|---|
| `id` | identificativo stabile del chunk, per verificare che ogni fonte citata sia nei risultati (COM-05) |
| `documento` | titolo del documento di origine; necessario se si aggiunge il Dossier scientifico (C-D02) |
| `url` | collegamento alla fonte, mostrato in UI-05 "ove disponibile" |

## Errori
- Nessun risultato pertinente (C-T01): DEVE essere distinguibile da un errore tecnico. Da definire la soglia di punteggio sotto la quale un risultato è "non pertinente".
- Filtro `direttiva` non esistente: da definire (errore esplicito o risultato vuoto con motivazione).
