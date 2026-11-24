---
tags: [studio, database, sqlite, rust, umani]
stato: bozza
aggiornato: 2026-11-24
---

# Studio: il database delle conversazioni (tappa 2)

Questa pagina spiega il codice della tappa 2: lo schema SQLite, le funzioni che lo usano (`app/backend/src/db.rs`), il calcolo del titolo (`titolo.rs`) e il recupero all'avvio. Lo schema completo e le sue ragioni sono nel [[2026-11-24-applicazione-design]] (§6); per la parte Rust generale vedi [[studio-rust-backend]]; i termini nuovi sono nel [[glossario]].

## 1. SQLite: un database che è un file

SQLite non è un server a parte: è una libreria che legge e scrive un **file** (`conversazioni.db`). Per noi vuol dire: niente container del database, un solo file da conservare. In Docker quel file sta su un **volume**, una cartella che sopravvive quando il container viene distrutto: se il file stesse dentro il container, ogni `docker compose up` ripartirebbe da zero.

Il percorso arriva da `DATABASE_URL` (default `sqlite:///data/conversazioni.db`). `db::connetti` apre il file, **lo crea se manca** (`create_if_missing`) e usa il journal **WAL** (*write-ahead log*): le scritture vanno prima in un file di registro, e così lettori e scrittore si ostacolano meno.

> **Alla lavagna:** "SQLite è un file; in Docker lo teniamo su un volume così le conversazioni non spariscono quando il container viene ricreato."

## 2. Migrazioni: lo schema è versionato

Lo schema sta in `app/backend/migrations/0001_schema_iniziale.sql`. Una **migrazione** è un file SQL numerato che sqlx esegue **una sola volta** e ricorda di averlo fatto (in una tabella interna). Se domani serve una colonna in più non si modifica il file vecchio: si aggiunge `0002_...sql`. Così ogni database, quello nuovo e quello già in uso, arriva allo stesso schema.

```rust
sqlx::migrate!("./migrations").run(&pool).await?;
```

`migrate!` è una macro che **incorpora i file `.sql` nel programma** al momento della compilazione: non serve un database acceso per compilare e nell'immagine Docker non bisogna copiare la cartella.

Lo schema si difende da solo con vincoli: `CHECK (ruolo IN ('utente', 'assistente'))` impedisce di salvare valori inventati; `UNIQUE (conversazione_id, posizione)` impedisce due messaggi nella stessa posizione. Se un bug del codice provasse a violarli, il database rifiuterebbe la scrittura invece di tenere dati sbagliati.

> **Alla lavagna:** "Le migrazioni sono file SQL numerati eseguiti una volta sola; i vincoli CHECK e UNIQUE fanno controllare i dati al database, non solo al codice."

## 3. Chiavi esterne e cancellazione a cascata

Ogni messaggio punta alla sua conversazione (`REFERENCES conversazioni (id) ON DELETE CASCADE`), ogni passaggio e ogni fonte al suo messaggio. `ON DELETE CASCADE` significa: cancellando la conversazione, il database cancella da solo i messaggi, e di conseguenza passaggi e fonti. Il codice ha una sola riga:

```rust
sqlx::query("DELETE FROM conversazioni WHERE id = ?")
```

**Trappola di SQLite:** `foreign_keys` è un'impostazione *di ogni connessione* ed è **spenta di default**. Senza accenderla la cascata non fa nulla e restano righe orfane. Per questo la attiviamo nelle opzioni di connessione, che valgono per tutte le connessioni del pool:

```rust
SqliteConnectOptions::from_str(url)?
    .create_if_missing(true)
    .foreign_keys(true)
    .journal_mode(SqliteJournalMode::Wal);
```

Il test `eliminazione_a_cascata` lo verifica contando le righe rimaste (devono essere 0 in `messaggi`, `passaggi` e `fonti`).

> **Alla lavagna:** "La cascata funziona solo se `foreign_keys = ON` su ogni connessione: in SQLite è spenta di default, quindi la impostiamo in `connetti`."

## 4. Transazioni: `inizia_turno`

Quando l'utente invia un messaggio dobbiamo fare più scritture: salvare il messaggio dell'utente, creare il messaggio vuoto dell'assistente, aggiornare titolo e data. Se si fermasse tutto a metà (errore, spegnimento) avremmo un messaggio senza risposta o un titolo sbagliato. Una **transazione** raggruppa le scritture: o vanno a buon fine **tutte** (`commit`) o **nessuna**.

```rust
let mut tx = db.begin().await?;
// ... INSERT utente, INSERT assistente, UPDATE conversazione, sempre su &mut *tx ...
tx.commit().await?;
```

Se una `?` esce dalla funzione prima del `commit`, `tx` viene distrutta e sqlx fa il *rollback* da solo. Il titolo si calcola solo se è il primo messaggio (`MAX(posizione)` è `NULL`) e la conversazione non è stata rinominata a mano (`titolo_manuale`).

> **Alla lavagna:** "Una transazione rende `inizia_turno` tutto-o-niente: o ci sono i due messaggi e il titolo aggiornato, o non è cambiato nulla."

## 5. Perché niente macro `query!`

sqlx offre `query!`, che controlla l'SQL **mentre compila** collegandosi a un database vero. È comodo, ma la build Docker non ha un database (decisione C6 del design). Usiamo quindi `sqlx::query` e `sqlx::query_as` con `#[derive(sqlx::FromRow)]` sulle struct:

```rust
sqlx::query_as::<_, Conversazione>("SELECT * FROM conversazioni WHERE id = ?")
    .bind(id)
    .fetch_optional(db)
```

Il prezzo: un errore di battitura nell'SQL si scopre quando la query gira, non quando compila. Lo compensano i test, che eseguono ogni funzione di `db.rs` su un database vero. Nota anche `.bind(...)`: i valori **non** si incollano mai nel testo SQL (rischio di *SQL injection*), si passano separati. Tutto l'SQL sta solo in `db.rs`, così c'è un unico posto da leggere.

`Messaggio` ha due campi `#[sqlx(skip)]` (`passaggi`, `fonti`): non sono colonne, sqlx li lascia vuoti e `leggi_conversazione` li riempie con altre due query.

> **Alla lavagna:** "Niente `query!` perché in Docker non c'è un DB a compile-time; i test sostituiscono quel controllo e `.bind` evita la SQL injection."

## 6. Il titolo e il caso multi-byte

`deriva_titolo` (in `titolo.rs`) trasforma il primo messaggio in titolo: spazi normalizzati, al massimo 50 caratteri, taglio all'ultimo spazio per non spezzare le parole, poi `…`.

Il punto delicato è che **un carattere non è un byte**. In UTF-8 una `a` occupa 1 byte, una `à` ne occupa 2, l'emoji `🍪` 4. In Rust una `&str` si può tagliare solo ai confini tra caratteri: scrivere `&testo[..50]` va in **panic** se il byte 50 cade in mezzo a una `à`. La soluzione è lavorare per caratteri:

```rust
let caratteri: Vec<char> = normalizzato.chars().collect();
let finestra = &caratteri[..MASSIMO + 1];
let fine = match finestra.iter().rposition(|c| *c == ' ') { ... };
```

Si guardano 51 caratteri (non 50) per un motivo: se il 51° è uno spazio, i primi 50 sono parole intere e non vanno accorciati. Il test `titolo_multibyte_non_va_in_panic` ripete `àèìòù🍪` 20 volte e controlla che il titolo abbia 51 caratteri (50 + `…`).

> **Alla lavagna:** "Un carattere non è un byte: tagliare una stringa per byte può andare in panic, quindi converto in `Vec<char>` e taglio per caratteri."

## 7. Il recupero all'avvio

Se il backend si ferma mentre l'assistente sta rispondendo, nel database resta un messaggio `in_corso` che nessuno completerà mai. All'avvio `main` chiama `db::recupera_interrotti`: passaggi e messaggi ancora `in_corso` diventano `errore`, con codice `interrotto` e testo `Risposta interrotta dal riavvio del sistema`. Il numero di messaggi recuperati finisce nei log. L'utente vedrà un messaggio d'errore chiaro invece di un indicatore di caricamento eterno.

> **Alla lavagna:** "All'avvio chiudo come errore ogni risposta rimasta `in_corso`: il processo che la stava scrivendo non esiste più."
