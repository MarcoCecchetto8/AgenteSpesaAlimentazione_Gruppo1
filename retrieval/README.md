# Catalogo prodotti Open Food Facts (assegnazione in attesa di decisione del gruppo)

Questa cartella contiene **solo** il catalogo locale dei prodotti. La ricerca nelle Linee guida
è stata spostata in `rag/`. Il gruppo deve ancora decidere a quale ruolo assegnare il catalogo:
finché non decide, i file restano qui e non vanno spostati né cancellati.

| File | Contenuto |
|---|---|
| `data/catalogo.db` | catalogo SQLite (tabella `prodotti`) |
| `catalog/fetch_off.py` | script che ha creato il catalogo da Open Food Facts |
| `tests/test_catalogo.py` | test della normalizzazione e del catalogo salvato |

## Contenuto
64 prodotti venduti in Italia, tutti con Nutri-Score e valori nutrizionali:
biscotti (16), cereali_colazione (16), yogurt (16), bevande (16: 8 succhi di frutta, 8 bibite).

Tabella `prodotti`:

| Colonna | Tipo | Note |
|---|---|---|
| `codice_a_barre` | TEXT PK | EAN |
| `nome`, `marca`, `categoria` | TEXT | |
| `nutriscore` | TEXT | `a`–`e` |
| `energia_kcal`, `grassi`, `zuccheri`, `sale`, `proteine` | REAL | per 100 g, NULL se assenti |
| `allergeni`, `tracce` | TEXT | lista JSON di tag OFF (es. `["en:gluten","en:nuts"]`); **NULL = dato non disponibile → "non verificabile"** |
| `ingredienti` | TEXT | |

## Script
Il catalogo è già nel repository: **non serve rieseguire lo script**. Se necessario, lo script rispetta i
limiti di Open Food Facts (una ricerca ogni 7 s, retry su 429/503) e salva le risposte grezze in
`data/cache_off/` (esclusa da git). Variabile facoltativa: `OFF_USER_AGENT` (User-Agent personalizzato,
obbligatorio per Open Food Facts; c'è un valore predefinito generico).

```
pip install -r retrieval/requirements.txt
python retrieval/catalog/fetch_off.py     # solo se si vuole ricreare il catalogo
python -m pytest retrieval/tests
```

I dati di Open Food Facts sono inseriti da volontari: l'agente deve raccomandare di verificare l'etichetta.
