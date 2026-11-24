use crate::agente::{self, ModelloAgente};
use crate::errori::ErroreApp;
use crate::stato::StatoApp;
use axum::extract::State;
use axum::Json;

/// GET /api/modelli: inoltra l'elenco dei modelli dell'agente (ADR-004).
/// Se l'agente è spento `elenco_modelli` restituisce già l'errore giusto
/// (502 `agente_non_raggiungibile`): qui basta propagarlo con `?`.
pub async fn elenca(State(stato): State<StatoApp>) -> Result<Json<Vec<ModelloAgente>>, ErroreApp> {
    Ok(Json(agente::elenco_modelli(&stato.http, &stato.config.agente_url).await?))
}
