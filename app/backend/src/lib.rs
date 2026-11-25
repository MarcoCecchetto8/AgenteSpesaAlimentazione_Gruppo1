// Radice della libreria `app`: elenca i moduli e riesporta `router`,
// così i test (e main.rs) possono scrivere `app::router(...)`.
pub mod agente;
pub mod api;
pub mod app;
pub mod config;
pub mod cronologia;
pub mod db;
pub mod errori;
pub mod eventi;
pub mod generazione;
pub mod mock;
pub mod modelli_dati;
pub mod ponte; // TEMPORANEO: agente ponte verso LM Studio, da cancellare
pub mod stato;
pub mod titolo;

pub use app::router;
