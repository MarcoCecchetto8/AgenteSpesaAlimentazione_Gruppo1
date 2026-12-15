@echo off
rem ===========================================================================
rem  Avvio dell'Assistente culinario con un doppio clic (Windows).
rem  Fa le stesse cose di `docker compose up -d --build` (COM-08, CONS-06a),
rem  piu' qualche controllo e l'apertura del browser:
rem    1. controlla che Docker sia acceso (se no prova ad aprire Docker Desktop);
rem    2. avvisa se LM Studio non risponde sulla porta 1234 (l'avvio continua);
rem    3. costruisce le immagini e avvia i servizi in background;
rem    4. aspetta che l'app risponda e apre http://localhost:8080.
rem  Per fermare tutto: ferma.bat (le conversazioni restano salvate).
rem ===========================================================================
setlocal
chcp 65001 >nul
rem Lavora sempre nella cartella di questo file, da dovunque lo si lanci.
cd /d "%~dp0"

set "URL_APP=http://localhost:8080"
set "URL_LMSTUDIO=http://localhost:1234/v1/models"

echo.
echo  === Assistente culinario: avvio ===
echo.

rem --- 1. Docker ---------------------------------------------------------------
docker info >nul 2>&1
if not errorlevel 1 goto docker_pronto

echo  Docker non risponde: provo ad aprire Docker Desktop...
set "DOCKER_DESKTOP="
if exist "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe" set "DOCKER_DESKTOP=%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"
if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" set "DOCKER_DESKTOP=%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
if not defined DOCKER_DESKTOP (
    echo  [ERRORE] Docker Desktop non trovato. Installalo o avvialo a mano, poi rilancia questo file.
    goto fine_errore
)
start "" "%DOCKER_DESKTOP%"

rem Aspetta fino a 3 minuti (90 tentativi da 2 secondi).
set /a TENTATIVI=0
:attendi_docker
timeout /t 2 /nobreak >nul
docker info >nul 2>&1
if not errorlevel 1 goto docker_pronto
set /a TENTATIVI+=1
if %TENTATIVI% lss 90 goto attendi_docker
echo  [ERRORE] Docker non e' partito entro 3 minuti. Aprilo a mano e rilancia questo file.
goto fine_errore

:docker_pronto
echo  [ok] Docker acceso.

rem --- 2. LM Studio (solo un avviso) -------------------------------------------
curl -s -m 3 -o nul "%URL_LMSTUDIO%"
if errorlevel 1 (
    echo  [attenzione] LM Studio non risponde sulla porta 1234.
    echo               L'app parte lo stesso, ma per le risposte serve LM Studio
    echo               acceso con il server attivo, un modello di chat e
    echo               text-embedding-bge-m3 ^(vedi README, Prerequisiti^).
) else (
    echo  [ok] LM Studio raggiungibile.
)

rem --- 3. Avvio dei servizi ----------------------------------------------------
echo.
echo  Costruisco le immagini e avvio i servizi (la prima volta servono diversi minuti)...
echo.
docker compose up -d --build
if errorlevel 1 (
    echo.
    echo  [ERRORE] docker compose non e' riuscito ad avviare i servizi: leggi i messaggi qui sopra.
    goto fine_errore
)

rem --- 4. Attesa dell'app e apertura del browser -------------------------------
echo.
echo  Aspetto che l'app risponda...
set /a TENTATIVI=0
:attendi_app
curl -s -f -m 3 -o nul "%URL_APP%/api/salute"
if not errorlevel 1 goto app_pronta
set /a TENTATIVI+=1
if %TENTATIVI% geq 60 (
    echo  [ERRORE] L'app non risponde dopo 2 minuti. Log: docker compose logs app
    goto fine_errore
)
timeout /t 2 /nobreak >nul
goto attendi_app

:app_pronta
echo  [ok] App pronta: apro %URL_APP%
start "" "%URL_APP%"
echo.
docker compose ps
echo.
echo  Note:
echo   - ingest-linee-guida indicizza le linee guida e poi termina: "Exited (0)" e' normale.
echo     La prima volta servono 4-11 minuti con text-embedding-bge-m3 caricato in LM Studio.
echo   - Per fermare tutto: ferma.bat
echo.
pause
exit /b 0

:fine_errore
echo.
pause
exit /b 1
