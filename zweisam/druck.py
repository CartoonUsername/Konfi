#!/usr/bin/env python3
"""Druckdatei für Gelato (transparentes PNG, 3000 x 3600 px).
  python3 druck.py --datum 14.06.2021 --ort "Köln, Rheinufer" [--koord "50.9413° N · 6.9583° O"] [--suche] ZIEL.png
  python3 druck.py --tier Balu ZIEL.png
--suche holt die Koordinaten zum Ort bei OpenStreetMap; Ergebnis vor dem Druck prüfen."""
import argparse
import json
import urllib.parse
import urllib.request

import motiv


def suche(ort):
    url = "https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + urllib.parse.quote(ort)
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "zweisam-druck"}), timeout=30))
    if not r:
        raise SystemExit(f"Ort nicht gefunden: {ort}")
    print("Gefunden:", r[0]["display_name"])
    lat, lon = float(r[0]["lat"]), float(r[0]["lon"])
    return f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'} · {abs(lon):.4f}° {'O' if lon >= 0 else 'W'}"


p = argparse.ArgumentParser()
p.add_argument("ziel")
p.add_argument("--datum")
p.add_argument("--ort", default="")
p.add_argument("--koord", default="")
p.add_argument("--suche", action="store_true")
p.add_argument("--tier")
p.add_argument("--dunkel", action="store_true", help="dunkle Schrift für helle Hoodies")
a = p.parse_args()
if not a.tier and not (a.datum and a.ort):
    p.error("entweder --tier oder --datum und --ort")
koord = a.koord or (suche(a.ort) if a.suche and not a.tier else "")
bild = motiv.druck(3000, motiv.DUNKEL if a.dunkel else motiv.CREME, datum=a.datum, ort=a.ort, koord=koord, tier=a.tier)
bild.save(a.ziel, dpi=(300, 300))
print("Gespeichert:", a.ziel)
