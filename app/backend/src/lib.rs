// Radice della libreria `app`: elenca i moduli e riesporta `router`,
// così i test (e main.rs) possono scrivere `app::router(...)`.
pub mod api;
pub mod app;
pub mod config;
pub mod errori;
pub mod stato;

pub use app::router;
