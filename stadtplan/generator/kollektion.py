#!/usr/bin/env python3
"""Erste Kollektion: je Viertel ein Stil in 30x40, 50x70 und 70x100 (Druck-PDF, Vorschau, Kennzahlen).
Bereits fertige Dateien werden übersprungen, darum kann man das Skript nach Fehlern einfach neu starten."""
import argparse
import json
import os
import subprocess
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import karte  # noqa: E402
import lokal  # noqa: E402

ZIEL = os.path.join(HIER, "..", "katalog")
VIERTEL = [("Ehrenfeld, Köln", "papier"), ("Nippes, Nippes, Köln", "salbei"), ("Kreuzberg, Berlin", "nacht"),
           ("Prenzlauer Berg, Berlin", "tinte"), ("Eppendorf, Hamburg", "salbei"), ("Winterhude, Hamburg", "blaupause"),
           ("Haidhausen, München", "terracotta"), ("Schwabing, München", "papier"), ("Plagwitz, Leipzig", "tinte"),
           ("Südvorstadt, Leipzig", "terracotta")]
FORMATE = ["50x70", "30x40", "70x100"]


PAKETE = os.environ.get("OSM_PBF_DIR", os.path.join(HIER, ".cache", "pbf"))
STADT = {"Köln": "Koeln", "Berlin": "Berlin", "Hamburg": "Hamburg", "Leipzig": "Leipzig", "München": "Muenchen"}
_daten = {}  # Ort -> (bbox, rohdaten)


def laden():
    """Je Stadt einmal das Kartenpaket lesen und die Ausschnitte aller Viertel herausholen."""
    os.makedirs(PAKETE, exist_ok=True)
    for stadt, datei in STADT.items():
        orte = [o for o, _ in VIERTEL if o.endswith(stadt)]
        if not orte:
            continue
        pbf = os.path.join(PAKETE, datei + ".osm.pbf")
        if not os.path.exists(pbf):
            url = f"https://download.bbbike.org/osm/bbbike/{datei}/{datei}.osm.pbf"
            print("lade", url, flush=True)
            subprocess.run(["curl", "-sSf", "-A", karte.D.UA, "-o", pbf + ".teil", url], check=True)
            os.replace(pbf + ".teil", pbf)
        boxen = {}
        for ort in orte:
            g = karte.D.geocode(ort)
            s, n, w, e = g["bbox"]
            p = karte.D.Proj((s + n) / 2, (w + e) / 2)
            (x0, y0), (x1, y1) = p.fwd(w, s), p.fwd(e, n)
            r = max(x1 - x0, y1 - y0, 800) * 1.15  # großzügig, damit alle Formate hineinpassen
            (lw, ls), (le, ln) = p.inv(-r, -r), p.inv(r, r)
            boxen[ort] = (ls, lw, ln, le)
        print("lese", datei, flush=True)
        for ort, raw in lokal.auszug(pbf, boxen).items():
            _daten[ort] = (boxen[ort], raw)
            print(" ", ort, len(raw["elements"]), "Elemente", flush=True)


def holen_lokal(bbox, detail):
    s, w, n, e = bbox
    passend = [(b, raw) for b, raw in _daten.values() if b[0] <= s and b[1] <= w and b[2] >= n and b[3] >= e]
    if not passend:
        raise RuntimeError(f"Ausschnitt nicht in den Paketen: {bbox}")
    raw = min(passend, key=lambda br: (br[0][2] - br[0][0]) * (br[0][3] - br[0][1]))[1]
    if detail == "voll":
        return raw
    weg = {"footway", "path", "track", "steps", "cycleway", "service"}
    return {"elements": [el for el in raw["elements"]
                         if "building" not in el["tags"] and el["tags"].get("highway", "").replace("_link", "") not in weg]}


karte.D.holen = holen_lokal


def main():
    katalog = {}
    pfad = os.path.join(ZIEL, "katalog.json")
    if os.path.exists(pfad):
        katalog = json.load(open(pfad))
    laden()
    for ort, stil in VIERTEL:
        for fmt in FORMATE:
            key = f"{ort}|{fmt}"
            if key in katalog:
                continue
            args = argparse.Namespace(ort=ort, mitte=None, radius=None, stil=stil, format=fmt, layout="rahmen",
                                      titel=None, untertitel=None, zeile=None, pin=[], ohne_strassennamen=False,
                                      geschichten=True, ohne_grenze=False, out=ZIEL, vorschau_px_pro_mm=2.0, druck_dpi=None)
            for versuch in range(3):
                try:
                    out = karte.erstellen(args)
                    break
                except (Exception, SystemExit) as e:  # noqa: BLE001
                    print(f"FEHLER {key} (Versuch {versuch + 1}): {e}", flush=True)
                    time.sleep(30)
            else:
                continue
            meta = json.load(open(out["pdf"][:-4] + ".json"))
            meta["dateien"] = {k: os.path.basename(v) for k, v in out.items()}
            katalog[key] = meta
            with open(pfad, "w") as f:
                json.dump(katalog, f, ensure_ascii=False, indent=1)
            print("FERTIG", key, flush=True)
    print("ENDE", len(katalog), "von", len(VIERTEL) * len(FORMATE))


if __name__ == "__main__":
    main()
