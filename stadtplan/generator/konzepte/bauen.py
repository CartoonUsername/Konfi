#!/usr/bin/env python3
"""Baut alle Konzept-Poster.
  python3 bauen.py                     Schriftkarten aller Viertel und je ein Muster für 3D und Weg
  python3 bauen.py bestellung.json     ein persönliches Poster nach Kundenangaben (3d oder weg)

bestellung.json für 3D:  {"art":"3d","stadt":"Köln","adresse":"Körnerstraße 10, Köln","titel":"Familie Becker","zeile":"EHRENFELD · KÖLN"}
für den Weg:             {"art":"weg","stadt":"Köln","namen":"Lena & Jonas","zeile":"Unser Weg",
                          "orte":[{"adresse":"...","text":"Erstes Date","jahr":"2019"}, ...]}
"""
import json
import sys

import basis
import haus3d
import schrift
import weg

D = basis.D
STADTDATEI = {"Köln": "Koeln", "Berlin": "Berlin", "Hamburg": "Hamburg", "Leipzig": "Leipzig", "München": "Muenchen"}
VIERTEL = [("Ehrenfeld, Köln", "papier"), ("Nippes, Nippes, Köln", "salbei"), ("Kreuzberg, Berlin", "nacht"),
           ("Prenzlauer Berg, Berlin", "tinte"), ("Eppendorf, Hamburg", "salbei"), ("Winterhude, Hamburg", "blaupause"),
           ("Haidhausen, München", "terracotta"), ("Schwabing, München", "papier"), ("Plagwitz, Leipzig", "tinte"),
           ("Südvorstadt, Leipzig", "terracotta")]


def punkt(adresse):
    g = D.geocode(adresse, umriss=False)
    return g["lat"], g["lon"]


def bestellung(b):
    datei = STADTDATEI[b["stadt"]]
    if b["art"] == "3d":
        daten, roh, proj = basis.laden(datei, {"x": punkt(b["adresse"])}, 400)["x"]
        z = haus3d.zeichner(daten, roh, proj, b["titel"], b["zeile"], b.get("marke", "HIER WOHNEN WIR"))
        print(f"Gebäudehöhen aus OpenStreetMap: {z.echt:.0%}, Rest geschätzt")
    else:
        orte = [dict(o, **dict(zip(("lat", "lon"), punkt(o["adresse"])))) if "adresse" in o else o for o in b["orte"]]
        mitte = (sum(o["lat"] for o in orte) / len(orte), sum(o["lon"] for o in orte) / len(orte))
        p = D.Proj(*mitte)
        radius = max(max(abs(v) for v in p.fwd(o["lon"], o["lat"])) for o in orte) * 1.6 + 500
        daten, roh, proj = basis.laden(datei, {"x": mitte}, radius)["x"]
        z = weg.zeichner(daten, proj, b["namen"], b["zeile"], orte)
    for fmt in basis.FORMATE:
        print(basis.ausgeben(z, f"{b['art']}_{b.get('id', 'muster')}", fmt, fmt == "50x70") + ".pdf", flush=True)


def schriftkarten():
    for stadt, datei in STADTDATEI.items():
        orte = [(o, s) for o, s in VIERTEL if o.endswith(stadt)]
        geo = {o: D.geocode(o) for o, _ in orte}
        punkte = {o: ((g["bbox"][0] + g["bbox"][1]) / 2, (g["bbox"][2] + g["bbox"][3]) / 2) for o, g in geo.items()}
        alle = basis.laden(datei, punkte, 750)
        for o, stil in orte:
            name = o.split(",")[0]
            z = schrift.zeichner(alle[o][0], name, stadt, stil)
            for fmt in basis.FORMATE:
                basis.ausgeben(z, f"schrift_{slug(name)}", fmt, fmt == "50x70")
            print("fertig", name, flush=True)


def slug(s):
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), (" ", "-")):
        s = s.lower().replace(a, b)
    return s


if __name__ == "__main__":
    if len(sys.argv) > 1:
        bestellung(json.load(open(sys.argv[1])))
    else:
        schriftkarten()
        bestellung({"art": "3d", "stadt": "Köln", "adresse": "Körnerstraße, Ehrenfeld, Köln", "titel": "Familie Becker",
                    "zeile": "EHRENFELD · KÖLN"})
        bestellung({"art": "weg", "stadt": "Köln", "namen": "Lena & Jonas", "zeile": "Unser Weg durch Ehrenfeld", "orte": [
            {"lat": 50.9472, "lon": 6.9105, "text": "Erstes Date", "jahr": "2019"},
            {"lat": 50.9512, "lon": 6.9165, "text": "Erste gemeinsame Wohnung", "jahr": "2021"},
            {"lat": 50.9495, "lon": 6.9232, "text": "Der Antrag", "jahr": "2024"},
            {"lat": 50.9540, "lon": 6.9262, "text": "Ja-Wort", "jahr": "2026"}]})
