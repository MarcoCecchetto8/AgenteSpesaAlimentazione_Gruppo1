@echo off
rem ===========================================================================
rem  Ferma l'Assistente culinario (Windows): `docker compose down`.
rem  Conversazioni (volume app-data) e indice delle linee guida (volume
rem  chroma-data) restano salvati. Per cancellarli: docker compose down -v
rem ===========================================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo  === Assistente culinario: arresto ===
echo.
docker compose down
if errorlevel 1 (
    echo.
    echo  [ERRORE] Arresto non riuscito: Docker e' acceso?
) else (
    echo.
    echo  [ok] Servizi fermati. Conversazioni e indice restano salvati.
)
echo.
pause
