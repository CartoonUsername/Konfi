# Heimkarte-Worker

Stellt unter https://pins.heimkarte.de/feed.xml jeden Tag 3 neue Bild-Pins bereit.
Pinterest holt sie sich selbst ("Pins automatisch erstellen" per RSS-Feed).

## Einmalig einrichten
1. DNS: `heimkarte.de` A-Eintrag auf `23.227.38.65`, `www` CNAME auf `shops.myshopify.com` (Shop),
   `pins` A-Eintrag auf die IP des VPS (Worker).
2. Im VPS-Terminal (Ubuntu mit Docker):

       git clone -b claude/polsia-anfrage-wbpscs https://github.com/CartoonUsername/Konfi.git && cd Konfi/stadtplan/worker && docker compose up -d

3. Pinterest (Business-Konto): Website `heimkarte.de` bestätigen, dann den Feed unter
   Einstellungen > Massenerstellung > Automatisch veröffentlichen eintragen.

Neue Bilder holen: `git pull` im Ordner `Konfi` (oder als Cronjob).
Videos sind nicht im Feed, nur Bilder.
