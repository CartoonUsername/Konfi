# Kiezkarte: Kartengenerator

Erzeugt aus OpenStreetMap-Daten Viertel-Poster als **Druck-PDF (Vektor, beliebig scharf)** und Vorschau. Die Vorschau ist
dieselbe Zeichnung wie die Druckdatei, es gibt keinen Unterschied zwischen dem, was Kunden sehen, und dem, was gedruckt wird.

## Starten

```bash
./setup.sh                       # einmal: Pakete und Schriften einrichten
cd generator
python3 karte.py --ort "Ehrenfeld, Köln" --stil papier --format 50x70 --geschichten
```

Ergebnis liegt in `beispiele/`: `*.pdf` (Druckdatei), `*_vorschau.jpg`, `*.json` (Kennzahlen, Straßengeschichten, Parameter).

## Wichtige Optionen

| Option | Bedeutung |
|---|---|
| `--ort "Viertel, Stadt"` | Viertel; die Grenze wird gefunden, hervorgehoben und der Ausschnitt passt sich an |
| `--mitte "Adresse"` + `--radius 500` | Karte um eine Adresse (halbe Kartenbreite in Metern), z. B. fürs eigene Zuhause |
| `--stil` | `papier`, `nacht`, `salbei`, `tinte`, `terracotta`, `blaupause` |
| `--layout` | `rahmen` (Karte oben, Text unten), `kreis`, `vollflaeche` (Text auf Karte) |
| `--format` | `21x30`, `30x40`, `40x50`, `50x70`, `60x90`, `70x100`, `A3`, `A2` |
| `--zeile "Hier fing alles an · 14.06.2019"` | persönliche Zeile |
| `--pin "Adresse\|Titel"` (mehrfach) | nummerierte Orte mit Legende |
| `--geschichten` | Woher die Straßen ihre Namen haben (nur wenn belegt, sonst entfällt der Block) |
| `--ohne-strassennamen`, `--ohne-grenze` | Merkmale abschalten |
| `--druck-dpi 300` | zusätzlich eine PNG-Druckdatei |

Stapel: `python3 batch.py ../orte.csv --out ../katalog` erzeugt viele Viertel und eine `katalog.json` mit allem, was Shop-Seiten brauchen.
Produktbild an der Wand: `python3 mockup.py ../beispiele/<datei>_vorschau.jpg --rahmen eiche --wand salbei`.

## Was dieses Poster von anderen unterscheidet

1. **Jede Straße beim Namen**: Namen laufen entlang der Straße (Platz wird automatisch gesucht, nichts überlappt).
2. **Das Viertel steht im Mittelpunkt**: Grenze gestrichelt, alles außerhalb abgedunkelt, Straßen im Viertel zuerst beschriftet.
3. **Straßengeschichten**: Namensgeber mit Lebensdaten aus OpenStreetMap + Wikidata. Nur belegte Fälle, mindestens 3, sonst entfällt der Block.
4. **Eigene Orte** als nummerierte Pins mit Legende und persönliche Zeile.
5. **Echte Kennzahlen pro Viertel** (Fläche, Straßen, Kilometer, Grünanteil, längste Straße) in der JSON, als einzigartiger Text für Shop-Seiten.

## Datenquellen und Regeln

- Karte: © OpenStreetMap-Mitwirkende (ODbL). Der Hinweis steht auf jedem Poster und muss auch im Shop stehen.
- Straßengeschichten: Wikidata (CC0), Verknüpfung über das OSM-Tag `name:etymology:wikidata`. Die Abdeckung ist je Stadt sehr verschieden.
- Ortssuche: öffentliches Nominatim (max. 1 Anfrage pro Sekunde, kein Dauerbetrieb). Kartendaten: öffentlicher Overpass-Spiegel.
  Beides ist für Tests und das einmalige Erzeugen von Katalogseiten gedacht. Für den Shop-Betrieb mit Live-Vorschau eigenen Dienst oder bezahlten Anbieter nutzen.
- Umgebungsvariablen: `KARTE_UA` (Programmname, bei Dauerbetrieb mit echter Kontaktangabe setzen), `OVERPASS_URL`, `NOMINATIM_URL`, `KARTE_CACHE`.

## Bekannte Grenzen

- **Kein Beschnitt (Bleed)**: Für `vollflaeche` muss vor dem Druck 3–5 mm Beschnitt ergänzt werden, falls der Druckpartner das verlangt.
- Beschriftung nutzt gerade Straßenstücke; sehr kurze oder stark gekrümmte Straßen bleiben unbeschriftet.
- Straßengeschichten: Abdeckung gemessen an Stichproben, Berlin hoch, Leipzig mittel, München und Köln lückenhaft, Hamburg fast keine.
