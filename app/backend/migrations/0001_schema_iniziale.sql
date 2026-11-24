-- Schema iniziale (design §6). Id = UUID v4 testuali; date = ISO 8601 UTC testuali.

CREATE TABLE conversazioni (
    id                   TEXT PRIMARY KEY,
    titolo               TEXT NOT NULL DEFAULT 'Nuova conversazione',
    titolo_manuale       INTEGER NOT NULL DEFAULT 0,
    modello_id           TEXT,
    livello_ragionamento TEXT,
    creata_il            TEXT NOT NULL,
    aggiornata_il        TEXT NOT NULL
);

-- L'elenco si ordina per ultima attività: serve un indice.
CREATE INDEX idx_conversazioni_aggiornata_il ON conversazioni (aggiornata_il);

CREATE TABLE messaggi (
    id                   TEXT PRIMARY KEY,
    conversazione_id     TEXT NOT NULL REFERENCES conversazioni (id) ON DELETE CASCADE,
    posizione            INTEGER NOT NULL,
    ruolo                TEXT NOT NULL CHECK (ruolo IN ('utente', 'assistente')),
    contenuto            TEXT NOT NULL,
    stato                TEXT NOT NULL CHECK (stato IN ('in_corso', 'completato', 'errore')),
    errore_codice        TEXT,
    errore_messaggio     TEXT,
    modello_id           TEXT,
    livello_ragionamento TEXT,
    ttft_ms              INTEGER,
    durata_ms            INTEGER,
    token_al_secondo     REAL,
    token_generati       INTEGER,
    creato_il            TEXT NOT NULL,
    UNIQUE (conversazione_id, posizione)
);

CREATE TABLE passaggi (
    id                       TEXT PRIMARY KEY,
    messaggio_id             TEXT NOT NULL REFERENCES messaggi (id) ON DELETE CASCADE,
    posizione                INTEGER NOT NULL,
    tipo                     TEXT NOT NULL CHECK (tipo IN
        ('caricamento_modello', 'lettura_prompt', 'ragionamento', 'strumento', 'scrittura')),
    stato                    TEXT NOT NULL CHECK (stato IN ('in_corso', 'ok', 'errore')),
    inizio_ms                INTEGER NOT NULL,
    durata_ms                INTEGER,
    testo                    TEXT,
    strumento_nome           TEXT,
    strumento_invocazione_id TEXT,
    argomenti_json           TEXT,
    esito_json               TEXT,
    UNIQUE (messaggio_id, posizione)
);

CREATE TABLE fonti (
    id           TEXT PRIMARY KEY,
    messaggio_id TEXT NOT NULL REFERENCES messaggi (id) ON DELETE CASCADE,
    posizione    INTEGER NOT NULL,
    documento    TEXT NOT NULL,
    direttiva    TEXT,
    sezione      TEXT,
    pagina       INTEGER,
    url          TEXT,
    chunk_id     TEXT,
    UNIQUE (messaggio_id, posizione)
);
