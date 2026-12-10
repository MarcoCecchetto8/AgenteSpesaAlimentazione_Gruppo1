// Unico file che contiene SQL. Il resto dell'app chiama queste funzioni.
// Si usano `sqlx::query` / `query_as` (testo SQL verificato a runtime) e mai le
// macro `query!`, che a compile-time vorrebbero un database raggiungibile.
use crate::modelli_dati::*;
use crate::titolo::{deriva_titolo, TITOLO_PREDEFINITO};
use sqlx::sqlite::{SqliteConnectOptions, SqliteJournalMode, SqlitePoolOptions};
use sqlx::SqlitePool;
use std::str::FromStr;

/// Testo mostrato quando una risposta è rimasta a metà per un riavvio.
const TESTO_INTERROTTO: &str = "Risposta interrotta dal riavvio del sistema";

fn nuovo_id() -> String {
    uuid::Uuid::new_v4().to_string()
}

fn adesso() -> String {
    chrono::Utc::now().to_rfc3339()
}

/// Apre (o crea) il database e applica le migrazioni.
/// Le opzioni valgono per OGNI connessione del pool: in SQLite `foreign_keys`
/// è un'impostazione della singola connessione e di default è spenta, quindi
/// senza di essa `ON DELETE CASCADE` non farebbe nulla.
pub async fn connetti(url: &str) -> Result<SqlitePool, sqlx::Error> {
    let opzioni = SqliteConnectOptions::from_str(url)?
        .create_if_missing(true)
        .foreign_keys(true)
        .journal_mode(SqliteJournalMode::Wal);
    let pool = SqlitePoolOptions::new().connect_with(opzioni).await?;
    // I file .sql sono incorporati nel programma al momento della compilazione.
    sqlx::migrate!("./migrations")
        .run(&pool)
        .await
        .map_err(|e| sqlx::Error::Migrate(Box::new(e)))?;
    Ok(pool)
}

pub async fn crea_conversazione(
    db: &SqlitePool,
    modello_id: Option<&str>,
    livello: Option<&str>,
) -> Result<Conversazione, sqlx::Error> {
    let id = nuovo_id();
    let ora = adesso();
    sqlx::query(
        "INSERT INTO conversazioni (id, titolo, modello_id, livello_ragionamento, creata_il, aggiornata_il)
         VALUES (?, ?, ?, ?, ?, ?)",
    )
    .bind(&id)
    // Il testo sta in una sola costante (titolo.rs): non lo ricopiamo nell'SQL.
    .bind(TITOLO_PREDEFINITO)
    .bind(modello_id)
    .bind(livello)
    .bind(&ora)
    .bind(&ora)
    .execute(db)
    .await?;
    sqlx::query_as::<_, Conversazione>("SELECT * FROM conversazioni WHERE id = ?")
        .bind(&id)
        .fetch_one(db)
        .await
}

/// Modello (e livello) dell'ultima conversazione attiva che ne ha uno.
pub async fn ultimo_modello_usato(
    db: &SqlitePool,
) -> Result<Option<(String, Option<String>)>, sqlx::Error> {
    sqlx::query_as::<_, (String, Option<String>)>(
        "SELECT modello_id, livello_ragionamento FROM conversazioni
         WHERE modello_id IS NOT NULL ORDER BY aggiornata_il DESC, rowid DESC LIMIT 1",
    )
    .fetch_optional(db)
    .await
}

// Nelle due query che ordinano per `aggiornata_il` il secondo criterio `rowid DESC`
// rende l'ordine deterministico: a parità di istante vince la riga inserita dopo.
pub async fn elenca_conversazioni(db: &SqlitePool) -> Result<Vec<ConversazioneSintesi>, sqlx::Error> {
    sqlx::query_as::<_, ConversazioneSintesi>(
        "SELECT id, titolo, aggiornata_il, modello_id FROM conversazioni
         ORDER BY aggiornata_il DESC, rowid DESC",
    )
    .fetch_all(db)
    .await
}

/// Legge una conversazione con messaggi, passaggi e fonti.
/// Una query per ogni messaggio è lenta con migliaia di righe, ma qui le
/// conversazioni sono piccole e il codice resta semplice da spiegare.
pub async fn leggi_conversazione(
    db: &SqlitePool,
    id: &str,
) -> Result<Option<ConversazioneCompleta>, sqlx::Error> {
    let conversazione =
        sqlx::query_as::<_, Conversazione>("SELECT * FROM conversazioni WHERE id = ?")
            .bind(id)
            .fetch_optional(db)
            .await?;
    let Some(conversazione) = conversazione else {
        return Ok(None);
    };

    let mut messaggi = sqlx::query_as::<_, Messaggio>(
        "SELECT * FROM messaggi WHERE conversazione_id = ? ORDER BY posizione",
    )
    .bind(id)
    .fetch_all(db)
    .await?;

    for messaggio in messaggi.iter_mut() {
        messaggio.passaggi = sqlx::query_as::<_, Passaggio>(
            "SELECT * FROM passaggi WHERE messaggio_id = ? ORDER BY posizione",
        )
        .bind(&messaggio.id)
        .fetch_all(db)
        .await?;
        messaggio.fonti = sqlx::query_as::<_, Fonte>(
            "SELECT * FROM fonti WHERE messaggio_id = ? ORDER BY posizione",
        )
        .bind(&messaggio.id)
        .fetch_all(db)
        .await?;
    }

    Ok(Some(ConversazioneCompleta { conversazione, messaggi }))
}

/// Applica le modifiche presenti (titolo, modello, livello). `None` = non toccare.
pub async fn aggiorna_conversazione(
    db: &SqlitePool,
    id: &str,
    modifica: &ModificaConversazione,
) -> Result<Option<Conversazione>, sqlx::Error> {
    let attuale = sqlx::query_as::<_, Conversazione>("SELECT * FROM conversazioni WHERE id = ?")
        .bind(id)
        .fetch_optional(db)
        .await?;
    let Some(attuale) = attuale else {
        return Ok(None);
    };

    // Rinominare a mano fissa il titolo: `titolo_manuale = 1`.
    let (titolo, titolo_manuale) = match &modifica.titolo {
        Some(nuovo) => (nuovo.clone(), true),
        None => (attuale.titolo, attuale.titolo_manuale),
    };
    let modello_id = match &modifica.modello_id {
        Some(nuovo) => nuovo.clone(),
        None => attuale.modello_id,
    };
    let livello = match &modifica.livello_ragionamento {
        Some(nuovo) => nuovo.clone(),
        None => attuale.livello_ragionamento,
    };

    sqlx::query(
        "UPDATE conversazioni
         SET titolo = ?, titolo_manuale = ?, modello_id = ?, livello_ragionamento = ?, aggiornata_il = ?
         WHERE id = ?",
    )
    .bind(titolo)
    .bind(titolo_manuale)
    .bind(modello_id)
    .bind(livello)
    .bind(adesso())
    .bind(id)
    .execute(db)
    .await?;

    sqlx::query_as::<_, Conversazione>("SELECT * FROM conversazioni WHERE id = ?")
        .bind(id)
        .fetch_optional(db)
        .await
}

/// Elimina la conversazione; messaggi, passaggi e fonti spariscono a cascata.
/// Restituisce `false` se l'id non esisteva.
pub async fn elimina_conversazione(db: &SqlitePool, id: &str) -> Result<bool, sqlx::Error> {
    let esito = sqlx::query("DELETE FROM conversazioni WHERE id = ?")
        .bind(id)
        .execute(db)
        .await?;
    Ok(esito.rows_affected() > 0)
}

/// Inizia un turno: salva il messaggio dell'utente e crea quello (vuoto)
/// dell'assistente. Tutto in una transazione: o ci sono entrambi i messaggi
/// e il titolo aggiornato, o non è cambiato nulla.
pub async fn inizia_turno(
    db: &SqlitePool,
    conversazione_id: &str,
    testo: &str,
) -> Result<Turno, sqlx::Error> {
    let mut tx = db.begin().await?;

    // fetch_one: se la conversazione non esiste restituisce RowNotFound
    // (il chiamante la controlla prima, quindi qui sarebbe un errore vero).
    let conversazione =
        sqlx::query_as::<_, Conversazione>("SELECT * FROM conversazioni WHERE id = ?")
            .bind(conversazione_id)
            .fetch_one(&mut *tx)
            .await?;

    // Prossima posizione: 0 se non ci sono messaggi, altrimenti massimo + 1.
    let ultima: Option<i64> =
        sqlx::query_scalar("SELECT MAX(posizione) FROM messaggi WHERE conversazione_id = ?")
            .bind(conversazione_id)
            .fetch_one(&mut *tx)
            .await?;
    let primo_messaggio = ultima.is_none();
    let posizione_utente = ultima.map_or(0, |p| p + 1);

    let ora = adesso();
    let id_utente = nuovo_id();
    let id_assistente = nuovo_id();

    sqlx::query(
        "INSERT INTO messaggi (id, conversazione_id, posizione, ruolo, contenuto, stato, creato_il)
         VALUES (?, ?, ?, 'utente', ?, 'completato', ?)",
    )
    .bind(&id_utente)
    .bind(conversazione_id)
    .bind(posizione_utente)
    .bind(testo)
    .bind(&ora)
    .execute(&mut *tx)
    .await?;

    sqlx::query(
        "INSERT INTO messaggi
            (id, conversazione_id, posizione, ruolo, contenuto, stato, modello_id, livello_ragionamento, creato_il)
         VALUES (?, ?, ?, 'assistente', '', 'in_corso', ?, ?, ?)",
    )
    .bind(&id_assistente)
    .bind(conversazione_id)
    .bind(posizione_utente + 1)
    .bind(&conversazione.modello_id)
    .bind(&conversazione.livello_ragionamento)
    .bind(&ora)
    .execute(&mut *tx)
    .await?;

    // Il titolo si deriva solo dal primo messaggio e solo se non è stato rinominato a mano.
    let titolo = if primo_messaggio && !conversazione.titolo_manuale {
        deriva_titolo(testo)
    } else {
        conversazione.titolo
    };
    sqlx::query("UPDATE conversazioni SET titolo = ?, aggiornata_il = ? WHERE id = ?")
        .bind(&titolo)
        .bind(&ora)
        .bind(conversazione_id)
        .execute(&mut *tx)
        .await?;

    tx.commit().await?;

    Ok(Turno {
        messaggio_utente_id: id_utente,
        messaggio_assistente_id: id_assistente,
        titolo,
        modello_id: conversazione.modello_id,
        livello_ragionamento: conversazione.livello_ragionamento,
    })
}

/// Messaggi della conversazione in ordine cronologico, per ricostruire la cronologia.
/// Per ogni risposta completata dell'assistente legge anche gli strumenti usati
/// (passaggi di tipo `strumento`, nell'ordine di `posizione`): l'agente li
/// rimette nella cronologia del modello (adr-014-strumenti-nella-cronologia).
pub async fn messaggi_per_cronologia(
    db: &SqlitePool,
    conversazione_id: &str,
) -> Result<Vec<MessaggioStorico>, sqlx::Error> {
    let mut messaggi = sqlx::query_as::<_, MessaggioStorico>(
        "SELECT id, ruolo, contenuto, stato FROM messaggi WHERE conversazione_id = ? ORDER BY posizione",
    )
    .bind(conversazione_id)
    .fetch_all(db)
    .await?;

    for messaggio in messaggi.iter_mut() {
        // Le risposte in errore o in corso non vanno all'agente: inutile leggerle.
        if messaggio.ruolo != "assistente" || messaggio.stato != "completato" {
            continue;
        }
        messaggio.strumenti = sqlx::query_as::<_, StrumentoStorico>(
            "SELECT strumento_nome, argomenti_json, esito_json FROM passaggi
             WHERE messaggio_id = ? AND tipo = 'strumento' ORDER BY posizione",
        )
        .bind(&messaggio.id)
        .fetch_all(db)
        .await?;
    }
    Ok(messaggi)
}

pub async fn salva_passaggio(
    db: &SqlitePool,
    messaggio_id: &str,
    p: &PassaggioDaSalvare,
) -> Result<(), sqlx::Error> {
    sqlx::query(
        "INSERT INTO passaggi
            (id, messaggio_id, posizione, tipo, stato, inizio_ms, durata_ms, testo,
             strumento_nome, strumento_invocazione_id, argomenti_json, esito_json)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
    )
    .bind(&p.id)
    .bind(messaggio_id)
    .bind(p.posizione)
    .bind(&p.tipo)
    .bind(&p.stato)
    .bind(p.inizio_ms)
    .bind(p.durata_ms)
    .bind(&p.testo)
    .bind(&p.strumento_nome)
    .bind(&p.strumento_invocazione_id)
    .bind(&p.argomenti_json)
    .bind(&p.esito_json)
    .execute(db)
    .await?;
    Ok(())
}

/// Aggiunge le fonti dopo quelle già salvate: i numeri di citazione [1], [2]...
/// proseguono, anche se l'agente invia le fonti in più riprese.
pub async fn salva_fonti(
    db: &SqlitePool,
    messaggio_id: &str,
    fonti: &[FonteDati],
) -> Result<(), sqlx::Error> {
    let mut tx = db.begin().await?;
    let ultima: Option<i64> =
        sqlx::query_scalar("SELECT MAX(posizione) FROM fonti WHERE messaggio_id = ?")
            .bind(messaggio_id)
            .fetch_one(&mut *tx)
            .await?;
    let mut posizione = ultima.unwrap_or(0);
    for fonte in fonti {
        posizione += 1;
        sqlx::query(
            "INSERT INTO fonti (id, messaggio_id, posizione, documento, direttiva, sezione, pagina, url, chunk_id)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        )
        .bind(nuovo_id())
        .bind(messaggio_id)
        .bind(posizione)
        .bind(&fonte.documento)
        .bind(&fonte.direttiva)
        .bind(&fonte.sezione)
        .bind(fonte.pagina)
        .bind(&fonte.url)
        .bind(&fonte.chunk_id)
        .execute(&mut *tx)
        .await?;
    }
    tx.commit().await
}

/// Aggiorna il testo parziale durante lo streaming.
pub async fn aggiorna_contenuto(
    db: &SqlitePool,
    messaggio_id: &str,
    contenuto: &str,
) -> Result<(), sqlx::Error> {
    sqlx::query("UPDATE messaggi SET contenuto = ? WHERE id = ?")
        .bind(contenuto)
        .bind(messaggio_id)
        .execute(db)
        .await?;
    Ok(())
}

pub async fn salva_metriche(
    db: &SqlitePool,
    messaggio_id: &str,
    m: &MetricheDati,
) -> Result<(), sqlx::Error> {
    sqlx::query(
        "UPDATE messaggi SET ttft_ms = ?, token_al_secondo = ?, token_generati = ?, durata_ms = ?
         WHERE id = ?",
    )
    .bind(m.ttft_ms)
    .bind(m.token_al_secondo)
    .bind(m.token_generati)
    .bind(m.durata_ms)
    .bind(messaggio_id)
    .execute(db)
    .await?;
    Ok(())
}

/// Chiude il messaggio con lo stato finale (`completato` o `errore`).
/// `errore` = (codice, messaggio) da mostrare all'utente, se c'è stato un errore.
pub async fn concludi_messaggio(
    db: &SqlitePool,
    messaggio_id: &str,
    stato: &str,
    contenuto: &str,
    errore: Option<(&str, &str)>,
) -> Result<(), sqlx::Error> {
    let (codice, testo_errore) = match errore {
        Some((c, m)) => (Some(c), Some(m)),
        None => (None, None),
    };
    sqlx::query(
        "UPDATE messaggi SET stato = ?, contenuto = ?, errore_codice = ?, errore_messaggio = ?
         WHERE id = ?",
    )
    .bind(stato)
    .bind(contenuto)
    .bind(codice)
    .bind(testo_errore)
    .bind(messaggio_id)
    .execute(db)
    .await?;
    Ok(())
}

/// Errore subito (es. agente non raggiungibile): stato `errore`, nessun contenuto.
pub async fn segna_errore_immediato(
    db: &SqlitePool,
    messaggio_id: &str,
    codice: &str,
    messaggio: &str,
) -> Result<(), sqlx::Error> {
    concludi_messaggio(db, messaggio_id, "errore", "", Some((codice, messaggio))).await
}

/// All'avvio: ciò che era `in_corso` non lo sarà mai più (il processo che lo
/// stava scrivendo non esiste più). Lo segniamo come errore.
/// Restituisce quanti messaggi sono stati recuperati.
pub async fn recupera_interrotti(db: &SqlitePool) -> Result<u64, sqlx::Error> {
    let mut tx = db.begin().await?;
    sqlx::query("UPDATE passaggi SET stato = 'errore' WHERE stato = 'in_corso'")
        .execute(&mut *tx)
        .await?;
    let esito = sqlx::query(
        "UPDATE messaggi SET stato = 'errore', errore_codice = 'interrotto', errore_messaggio = ?
         WHERE stato = 'in_corso'",
    )
    .bind(TESTO_INTERROTTO)
    .execute(&mut *tx)
    .await?;
    tx.commit().await?;
    Ok(esito.rows_affected())
}
