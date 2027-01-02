#!/bin/sh
# Einmal auf dem Server ausführen: fragt ID und Secret ab, speichert sie nur dort und testet die Verbindung.
set -e
DATEI=/root/duobande.env
URL=https://raw.githubusercontent.com/CartoonUsername/Konfi/claude/polsia-anfrage-wbpscs/zweisam/worker/pruefe.js

printf 'Client-ID einfügen und Enter: '
read -r ID
printf 'Client-Secret einfügen und Enter (bleibt unsichtbar): '
stty -echo
read -r SECRET
stty echo
echo

umask 077
printf 'SHOP=6t44-ahgax6-rt.myshopify.com\nCLIENT_ID=%s\nCLIENT_SECRET=%s\n' "$ID" "$SECRET" > "$DATEI"
echo "Gespeichert in $DATEI"

curl -fsSL "$URL" -o /root/duobande-pruefe.js
docker run --rm --env-file "$DATEI" -v /root/duobande-pruefe.js:/pruefe.js:ro node:22-alpine node /pruefe.js
