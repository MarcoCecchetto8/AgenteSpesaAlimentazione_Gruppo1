#!/usr/bin/env bash
# =============================================================================
# Avvio dell'Assistente culinario (Linux e macOS): ./avvia.sh
# Fa le stesse cose di `docker compose up -d --build` (COM-08, CONS-06a), più
# qualche controllo e l'apertura del browser. Versione Windows: avvia.bat.
# Per fermare tutto: docker compose down (le conversazioni restano salvate).
# =============================================================================
set -u
# Lavora sempre nella cartella di questo file, da dovunque lo si lanci.
cd "$(dirname "$0")"

URL_APP="http://localhost:8080"
URL_LMSTUDIO="http://localhost:1234/v1/models"

echo
echo " === Assistente culinario: avvio ==="
echo

# 1. Docker
if ! docker info >/dev/null 2>&1; then
    echo " [ERRORE] Docker non risponde: avvia Docker (o Docker Desktop) e rilancia."
    exit 1
fi
echo " [ok] Docker acceso."

# 2. LM Studio (solo un avviso)
if curl -s -m 3 -o /dev/null "$URL_LMSTUDIO"; then
    echo " [ok] LM Studio raggiungibile."
else
    echo " [attenzione] LM Studio non risponde sulla porta 1234: l'app parte lo stesso,"
    echo "              ma per le risposte serve LM Studio acceso (vedi README, Prerequisiti)."
fi

# 3. Avvio dei servizi
echo
echo " Costruisco le immagini e avvio i servizi (la prima volta servono diversi minuti)..."
echo
if ! docker compose up -d --build; then
    echo " [ERRORE] docker compose non è riuscito ad avviare i servizi: leggi i messaggi qui sopra."
    exit 1
fi

# 4. Attesa dell'app (fino a 2 minuti) e apertura del browser
echo
echo " Aspetto che l'app risponda..."
for _ in $(seq 1 60); do
    if curl -s -f -m 3 -o /dev/null "$URL_APP/api/salute"; then
        echo " [ok] App pronta: $URL_APP"
        if command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL_APP" >/dev/null 2>&1 &
        elif command -v open >/dev/null 2>&1; then open "$URL_APP"
        fi
        echo
        docker compose ps
        echo
        echo " ingest-linee-guida indicizza le linee guida e poi termina: \"Exited (0)\" è normale."
        exit 0
    fi
    sleep 2
done
echo " [ERRORE] L'app non risponde dopo 2 minuti. Log: docker compose logs app"
exit 1
