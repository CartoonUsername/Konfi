# Kiezkarte: Plan von A bis Z

Stand: Dezember 2026. Was ich geprüft habe und was nicht, steht jeweils dabei. Alles Rechtliche und Steuerliche sind Hinweise zum Prüfen, keine Beratung.

## 0. Kurzfassung

- **Produkt:** Viertel-Poster nach Maß, gedruckt auf Bestellung durch einen Druckpartner, ohne Lager.
- **Der besondere Touch:** nicht „irgendeine Stadtkarte“, sondern *dein Viertel*, jede Straße beim Namen, mit den Geschichten hinter den Straßennamen und deinen eigenen Orten.
- **Wie es Kunden findet:** eine eigene Seite pro Viertel (SEO, wie bei emscraft24), dazu Pinterest mit dem bestehenden Pin-Tool. Keine Kaltakquise.
- **Gebaut ist:** der komplette Kartengenerator (`generator/`), 6 Stile, 3 Layouts, Mockups, Stapelverarbeitung, Kennzahlen pro Viertel.
- **Fehlt noch:** Shop, Rechtstexte, Render-Server für die Live-Vorschau, Anbindung an den Druckpartner, die ersten Seiten.

## 1. Markt und Positionierung

**Konkurrenz (aus meiner Suche, Preise ab, können sich ändern):**

| Anbieter | Preis ab | Was sie bieten |
|---|---|---|
| Die Weltkarte | 19,95 € | personalisiertes Stadtposter |
| Gallerix | 19,53 € | 30×40, 50×70, 70×100 |
| vmaps | 15,99 bis 39,99 € | minimalistisch, 250 g/m², Gratis-Versand |
| Cartida | 29 € inkl. Versand | eigener Editor, Ort, Datum, Farbe, Text |
| Momenterie | 29,95 € | Kartenstile, markierte Lieblingsorte, Fine-Art 250 g |
| PRYND | 39 € | Stile, Masken, Größen |

**Was Kunden bei solchen Anbietern bemängeln (aus Bewertungen, Stichproben):** längere Lieferzeit als versprochen, gedruckte Qualität entspricht nicht der Vorschau, geknickte Poster beim Versand. Lob gibt es für Farben, Verpackung und Tempo.

**Was nicht stimmt, wenn man es behauptet:** „Wir sind die Einzigen mit Straßennamen / Viertelkarten.“ Das habe ich nicht für alle Anbieter geprüft. Vor dem Marketing 30 Minuten Konkurrenz-Check machen (Straßennamen auf der Karte? Viertelgrenze? Namensgeber?), erst dann mit „als Einzige“ werben.

**Unser Touch, fünf Gründe, bei uns zu bestellen:**

| # | Merkmal | Warum es zählt | Stand |
|---|---|---|---|
| 1 | **Jede Straße beim Namen**, entlang der Straße gesetzt | Man findet seine Straße, sein Haus, sein Café. Auf Karten ohne Namen ist das nur Muster. | gebaut |
| 2 | **Das Viertel im Mittelpunkt**: Grenze gestrichelt, Umgebung abgedunkelt | Das Poster zeigt „Ehrenfeld“, nicht einen willkürlichen Kreis um einen Punkt. | gebaut |
| 3 | **Straßengeschichten**: Namensgeber mit Lebensdaten | Gesprächsstoff und Geschenkwert. Nur belegte Fälle, sonst bleibt der Block weg. | gebaut, Abdeckung ungleich (siehe 1a) |
| 4 | **Eigene Orte** (nummerierte Pins + Legende) und persönliche Zeile | Aus einer Karte wird *unsere* Karte: erstes Date, erste Wohnung. | gebaut |
| 5 | **Vorschau = Druckdatei** (Vektor-PDF, gleiche Zeichnung) | Löst die Beschwerde „sieht gedruckt anders aus“. | gebaut |

**1a. Abdeckung der Straßengeschichten (Stichproben in kleinen Ausschnitten):** Berlin-Kreuzberg 83 %, Leipzig-Plagwitz 56 %, München-Haidhausen 36 %, Köln-Ehrenfeld 15 bis 22 %, Hamburg-Eppendorf 0 %. Auf den fertigen Postern kamen für Berlin, Leipzig und Köln je 3 belegte Geschichten zusammen, für Hamburg entfiel der Block. Heißt: der Touch trägt in Berlin und Leipzig gut, in Köln und München teilweise, in Hamburg gar nicht. Darum ist er nur *einer von fünf* Gründen und nicht das ganze Versprechen.

**Zwei Versprechen, die kein Programm halten kann, sondern dein Druckpartner (vorab klären):**
- Versand **gerollt in der Röhre** statt gefaltet (gegen Knicke): bei deinen beiden Musterbestellungen angeschaut, wie die Poster ankamen?
- **Lieferzeit** ehrlich angeben (Produktion plus Versand, mit Puffer). Lieber 5 bis 7 Werktage versprechen und früher liefern.

## 2. Produkt

| Eigenschaft | Festlegung |
|---|---|
| Formate | 30×40, 50×70, 70×100 (später 21×30, 40×50) |
| Stile | Papier, Nacht, Salbei, Tinte, Terracotta, Blaupause (jeder in 3 Layouts) |
| Personalisierung | Viertel oder Adresse + Radius, persönliche Zeile, bis 6 Orte als Pins, Titel und Untertitel änderbar |
| Papier | wie bei deinen Mustern (vorab die besseren der beiden Partner wählen) |
| Rahmen | zuerst ohne Rahmen. Gerahmt später, wenn der Partner es sauber liefert (Rahmen sind die häufigste Reklamation) |
| Preise | Vorschlag in der Tabelle `Kiezkarte-Kalkulation.xlsx`, Druckkosten bitte aus deinen Musterrechnungen eintragen |

**Zwei Produktlinien:**
1. **Katalog-Viertel** (SEO-Seiten): „Ehrenfeld, Köln“ in 6 Stilen, Größe wählbar, optional persönliche Zeile.
2. **Meine Karte** (Konfigurator): beliebige Adresse, Pins, Text. Läuft über den Render-Server (Punkt 3).

## 3. Technik und Betrieb

```
Kunde ─► Shopify (Seite pro Viertel / Konfigurator)
            │  Bestellung bezahlt (Webhook)
            ▼
   Render-Server (dein Server, Python)  ── Generator, Cache, Warteschlange
            │  Druck-PDF in Speicher legen (öffentlicher Link)
            ▼
   Druckpartner (API oder manuell)  ──► druckt, rollt, verschickt
            │  Sendungsnummer
            ▼
   Shopify (Versandmail an Kunde)
```

| Baustein | Stand | Aufwand | Anmerkung |
|---|---|---|---|
| Kartengenerator | fertig | – | `generator/` |
| Katalog der Viertel (Stapel) | fertig | – | `batch.py`, `orte.csv` |
| Produktbilder / Mockups | fertig | – | `mockup.py` |
| Shopify-Shop, Produkte, Rechtstexte | offen | 1 bis 2 Tage | siehe Punkt 5 |
| Render-Server mit Live-Vorschau | offen | 2 bis 4 Tage | kleine Web-API um den Generator; Vorschau in 3 bis 10 Sekunden, Ergebnisse zwischengespeichert |
| Konfigurator im Shop | offen | 3 bis 5 Tage | Muster im Repo: Plissee-Konfigurator (`sections/`) |
| Bestellablauf zum Druckpartner | offen | 2 bis 4 Tage | **die ersten 20 bis 30 Bestellungen von Hand** (PDF herunterladen, beim Partner hochladen), erst danach automatisieren |
| Beschnitt (Bleed) | offen | 0,5 Tag | nur nötig, wenn der Partner Beschnitt verlangt (vor allem für „vollflaeche“) |

**Deine gemieteten Server bekommen damit eine Aufgabe:** Der Render-Server braucht keine Grafikkarte, 4 GB Arbeitsspeicher reichen für einen Poster-Lauf (ein Lauf dauerte hier 3 bis 10 Sekunden). Also nicht kündigen, falls du einen übrig hast.

**Daten und Grenzen (wichtig):**
- Das **öffentliche Nominatim** (Ortssuche) erlaubt höchstens 1 Anfrage pro Sekunde und ist nicht für Dauerbetrieb gedacht. Für die Live-Adresssuche im Shop später einen bezahlten Dienst oder eine eigene Instanz nutzen. Der Katalog (einmalig erzeugt, dann zwischengespeichert) ist unkritisch.
- Der **öffentliche Overpass-Spiegel** ist für gelegentliche Abfragen gedacht. Für viele Live-Vorschauen: Daten selbst vorhalten (Geofabrik-Auszug, nur die Städte, die du verkaufst) oder bezahlte Overpass-Instanz.
- In dieser Umgebung war `overpass-api.de` gesperrt, der Spiegel `overpass.openstreetmap.fr` lief. Auf deinem Server kann das anders sein (`OVERPASS_URL` einstellbar).

## 4. Rechtliches und Pflichten (zum Prüfen)

| Thema | Was zu klären ist |
|---|---|
| Gewerbe / Umsatzsteuer | Du betreibst mit emscraft24 vermutlich schon ein Gewerbe. Der neue Shop ist dann eine zusätzliche Tätigkeit im selben Gewerbe (beim Gewerbeamt die Tätigkeit ergänzen lassen). **Die Kleinunternehmerregelung zählt die Umsätze beider Shops zusammen**; bei knapp 24.000 € Jahresumsatz mit emscraft24 bist du nah an der Grenze. Mit Steuerberater klären. |
| Impressum, Datenschutz, AGB, Widerruf | Pflicht. Rechtstexte über einen Dienst erzeugen lassen (z. B. IT-Recht Kanzlei oder Händlerbund, gegen Monatsgebühr), nicht selbst schreiben. |
| Widerruf bei Personalisierung | Waren nach Kundenspezifikation (eigener Text, eigene Orte) sind vom Widerruf ausgenommen. Bei reinen Katalog-Postern ohne Änderung ist das **unklar**, darum im Zweifel 14 Tage Widerruf anbieten oder rechtlich klären lassen. |
| OpenStreetMap | „© OpenStreetMap-Mitwirkende“ auf dem Poster (ist drin) **und** im Shop sichtbar. |
| Wikidata | CC0, ohne Pflicht. Es werden nur Name, Lebensdaten und Kurzbeschreibung genutzt. |
| Produktsicherheit (GPSR) und Verpackung (VerpackG / LUCID) | Prüfen, ob Hersteller- und Kontaktangaben auf der Produktseite nötig sind und wer beim Dropshipping die Verpackungslizenz trägt (Shop oder Druckpartner). |
| Marke und Name | Vor der Namenswahl DPMA/EUIPO und Domain prüfen. Arbeitsname: **Kiezkarte**. Ideen: Heimatkiez, Straßenglück, Mein Viertel Poster. Nicht auf Verfügbarkeit geprüft. |
| Datenschutz bei Konfigurator | Eingegebene Adressen und Texte sind personenbezogene Daten: Hinweis, Speicherdauer, Löschung. |

## 5. Shop aufsetzen (Shopify)

1. **Name, Domain, Logo** festlegen (Punkt 4). Shop-Name nicht „Mein Shop 4“.
2. **Seitentypen:** Startseite, Städteseiten („Stadtplan Poster Köln“), Viertel-Produktseiten, „Meine Karte“ (Konfigurator), Über uns, Versand und Lieferzeit, Rechtstexte.
3. **Viertel-Produkt:** 1 Produkt pro Viertel. Varianten: Größe (3) × Stil (6) = 18. Zeilen-Eigenschaft „Persönliche Zeile“ (Textfeld). Bild 1 = echte Vorschau, Bild 2 = Mockup an der Wand, Bild 3 = Detailausschnitt, Bild 4 = Straßengeschichten.
4. **Produkttext aus den Kennzahlen** (einmalig pro Seite): „Plagwitz: 1,75 km², 42 Straßen, 20 km Straße, 11,5 % Grün. Längste Straße: Zschochersche Straße. 25 Straßen mit bekanntem Namensgeber.“ Dazu die Straßengeschichten, wenn vorhanden. Kein Text mit nur ausgetauschtem Ortsnamen.
5. **Versand:** Lieferzeit realistisch angeben, Versandkosten aus den Partnerpreisen ableiten.
6. **Zahlung, Rechnung, Bestellmails:** Standard, Mailtexte auf Deutsch, Hinweis „Poster wird auf Bestellung für dich gedruckt“.
7. **Testbestellung** mit echter Zahlung (kleiner Betrag) und Prüfung der Rechnung.

## 6. SEO (wie bei emscraft24)

**Prinzip:** Jede Seite ist ein echtes, bestellbares Produkt mit einer **eigenen Karte** (Bild ist pro Viertel verschieden), **eigenen Zahlen** und, wo belegt, **eigenen Geschichten**. So ist der Inhalt einzigartig und nicht „Text mit ausgetauschtem Ort“, wovor Google Seiten abwertet.

| Schritt | Inhalt |
|---|---|
| Städte-Hub | „Stadtplan Poster Köln“ verlinkt alle Viertel der Stadt |
| Viertel-Seite | H1 „Stadtplan-Poster Köln-Ehrenfeld“, Produkt, Kennzahlen, Geschichten, FAQ, Links zu Nachbarvierteln |
| Reihenfolge | zuerst die 20 größten Städte × Top-Viertel (ca. 200 Seiten), dann messen, dann ausbauen |
| Qualitätsgrenze | nur Viertel mit Mindestzahl Straßen und gültiger Grenze veröffentlichen |
| Technik | Sitemap, `Product`-Daten, saubere URLs, Bilder mit Alt-Text |
| Messung | Search Console: Anzeigen, Klicks, Seiten ohne Aufrufe nach 8 Wochen überarbeiten |

Zeitrahmen realistisch: **erste Suchergebnisse nach 4 bis 12 Wochen**, nicht nach Tagen. Suchvolumen für die Zielbegriffe habe ich noch nicht gemessen (Keyword-Planer über Supermetrics möglich, falls dein Konto es erlaubt).

## 7. Kunden finden ohne Kaltakquise

- **Pinterest:** Das Pin-Tool aus `etsy-shop/pinterest/` funktioniert auch hier. Jede Viertel-Vorschau ist schon ein Pin-Motiv. Pro Viertel 3 bis 5 Pins, täglich 3 bis 5 veröffentlichen.
- **Instagram/TikTok-Reels:** „Zeitraffer: Deine Karte entsteht“ (Straßen zeichnen sich nach und nach), ohne Gesicht.
- **Geschenkanlässe:** Einzug, Hochzeit, Jahrestag, Geburt, Abschied. Eigene Seiten dafür („Geschenk zum Einzug“).
- **Bewertungen** nach der Lieferung per Mail anfragen (Bild der angekommenen Karte).
- **Vorschau teilen:** Der Konfigurator kann ein Teilen-Bild erzeugen (Karte mit Wasserzeichen), das Kunden gern posten.

## 8. Zeitplan

| Wann | Was |
|---|---|
| Jetzt bis Mitte Januar | Name, Domain, Shopify, Rechtstexte, Druckpartner festlegen (Musterkosten eintragen), 10 Pilotviertel (deine Wohnorte) als Seiten |
| Mitte bis Ende Januar | die ersten Bestellungen **von Hand** abwickeln (Freunde, Familie, eigener Shop-Link), echte Ankunftszeit und Qualität prüfen |
| Februar | Pinterest starten, 50 bis 100 Viertel-Seiten, **Valentinstag (14.2.)** als erste Saison nutzen (Seiten müssen früh indexiert sein, daher so schnell wie möglich online) |
| März bis Mai | Render-Server und Konfigurator, Städte ausbauen, Hochzeits- und Einzugs-Seiten, Muttertag (Mai) |
| ab Juni | Messen, was verkauft, Gewinner-Stile ausbauen, Österreich und Schweiz |
| ab September | Weihnachtsgeschäft vorbereiten: Seiten und Pins **ab September**, Bestellschluss früh setzen |

## 9. Zahlen

Details und Rechner in `Kiezkarte-Kalkulation.xlsx` (Preise, Marge, Ziel-Rechner, Fahrplan). **Alle Druck- und Versandkosten dort sind Platzhalter**, bitte mit deinen Musterrechnungen überschreiben. Die Konkurrenz liegt bei etwa 16 bis 40 € für den Einstieg; ein Aufschlag lässt sich nur mit dem Touch (Viertel, Namen, Geschichten, Vorschau = Druck) begründen.

Faustregel für den Start: Wer dich nicht per Suche findet, kauft nicht. Darum zuerst Seiten und Pins, kein Werbebudget, bis 2 bis 3 Bestellungen von selbst gekommen sind.

## 10. Risiken

| Risiko | Gegenmaßnahme |
|---|---|
| Google bewertet viele Seiten als zu ähnlich | pro Seite eigene Karte, Zahlen, Geschichten; Qualitätsgrenze; langsam ausbauen |
| Druckqualität schwankt | Musterbestellung je Format und Stil, bevor es verkauft wird; zweiten Partner als Ersatz |
| Lieferzeit länger als versprochen | Puffer in der Angabe, Versandmail mit Sendungsnummer |
| Geknickte Poster | Rollenversand beim Partner prüfen, sonst Partner wechseln |
| Falsche oder fehlende Straßennamen in OSM | Hinweis „Kartendaten © OSM“, Vorschau vor dem Kauf, Reklamation großzügig behandeln |
| Straßengeschichte falsch | nur Wikidata-belegte Fälle; Stichprobe vor Veröffentlichung; Meldeweg („Fehler melden“) |
| Datenquellen sperren oder drosseln | Zwischenspeicher, eigene Datenhaltung ab Live-Betrieb |
| Umsatzsteuergrenze überschritten | früh mit Steuerberatung klären (Punkt 4) |
| Konkurrenz kopiert | Vorsprung über Viertel-Tiefe, Geschichten und Seitenmenge, nicht über die Technik |

## 11. Offene Fragen an dich

1. Welcher Druckpartner war besser (Qualität, Papier, Ankunft gerollt oder gefaltet), und was hat dich ein Poster 50×70 inklusive Versand gekostet?
2. Läuft emscraft24 mit Umsatzsteuer, und wie ist die Steuerlage (Kleinunternehmer ja/nein)?
3. Neuer Shopify-Shop oder der vorhandene Testshop „Mein Shop 4“ (der Test läuft dort noch)?
4. Name: Kiezkarte oder ein anderer?
5. Gelato und Prodigi haben je eine API: Soll die Bestellung später automatisch laufen, oder reicht dir Handarbeit bis zur 30. Bestellung?

## 12. Nächste Schritte (Reihenfolge)

1. Du: Antworten auf Punkt 11, Musterkosten in die Tabelle.
2. Ich: Shop-Texte, Produktseiten-Vorlage und Katalog der ersten 50 Viertel erzeugen.
3. Du: Name, Domain, Shopify, Rechtstexte-Dienst.
4. Ich: Render-Server und Konfigurator.
5. Zusammen: Testbestellung, Start im Freundeskreis, dann Pinterest.

## Quellen (Wettbewerb, Stand der Recherche)

momenterie.com, cartida.de, vmaps.eu, prynd.de, gallerix.de, dieweltkarte.de (Produktseiten, Preise ab). Kritikpunkte aus Kundenbewertungen auf europosters.de, famprints.de, manoprints.de, wandbilder.de, artower.de (Stichproben).
