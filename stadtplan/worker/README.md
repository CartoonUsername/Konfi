# Mellivo-Worker

Stellt unter https://pins.mellivo.de/feed.xml jeden Tag 50 neue Bild-Pins (bis 29.12.2026 waren es 30) bereit.
Pinterest holt sie sich selbst ("Pins automatisch erstellen" per RSS-Feed).

## Einmalig einrichten
1. DNS: `mellivo.de` A-Eintrag auf `23.227.38.65`, `www` CNAME auf `shops.myshopify.com` (Shop),
   `pins` A-Eintrag auf die IP des VPS (Worker).
2. Im VPS-Terminal (Ubuntu mit Docker):

       git clone -b claude/polsia-anfrage-wbpscs https://github.com/CartoonUsername/Konfi.git && cd Konfi/stadtplan/worker && docker compose up -d

3. Pinterest (Business-Konto): Website `mellivo.de` bestätigen, dann den Feed unter
   Einstellungen > Massenerstellung > Automatisch veröffentlichen eintragen.

Neue Bilder holen: `git pull` im Ordner `Konfi` (oder als Cronjob).
Videos sind nicht im Feed, nur Bilder.

## Bestell-Worker (bestellungen.js)

Holt alle 5 Minuten bezahlte Adress-Poster-Bestellungen, zeichnet die Druckdatei und legt sie bei Gelato an.
Ohne `AUTO=1` nur als **Entwurf**, den du in Gelato bestätigst. Sperrt Shopify die Lieferadresse, steht im
Entwurf "ADRESSE AENDERN" und deine eigene Anschrift. Druckdateien werden nach 30 Tagen gelöscht.

1. Shopify: unter dev.shopify.com eine App anlegen, Scope `read_orders`, Zugriff auf geschützte Kundendaten
   (Name, Adresse) anfragen, im Shop installieren, Client-ID und Client-Secret kopieren.
2. Gelato: unter Developer > API Keys einen Schlüssel erzeugen.
3. Auf dem VPS in `Konfi/stadtplan/worker` die Datei `.env` anlegen (nie ins Repo, nie in einen Chat):

       SHOP=pwq8ar-q0.myshopify.com
       CLIENT_ID=
       CLIENT_SECRET=
       GELATO_KEY=
       EMAIL=
       ERSATZ_STRASSE=
       ERSATZ_PLZ=
       ERSATZ_ORT=
       AUTO=0

4. `docker compose up -d`, dann `docker compose logs -f bestellungen`. Dort steht "Shopify: ok" und "Gelato: ok".

Versandnummern gehen noch nicht automatisch an Shopify zurück.

## Neue Staedte (10 Viertel, 20 Produkte)

Diese Poster sind nicht in Gelato verknuepft. Ihre Druckdateien liegen verschluesselt in `druck/`
(neu erzeugen: `DRUCK_SCHLUESSEL=... python3 shop/druck_packen.py`). Der Schluessel steht nur in der
Server-Konfiguration als `DRUCK_SCHLUESSEL`, nie im Repo.
