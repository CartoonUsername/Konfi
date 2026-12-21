#!/usr/bin/env python3
"""Viele Viertel auf einmal: liest eine CSV (Spalten: ort, stil, format) und erzeugt Poster, Vorschau und Kennzahlen.
Ergebnis: katalog.json mit allem, was die Shop-Seiten brauchen (Titel, Kennzahlen, Straßengeschichten, Dateien).

  python3 batch.py ../orte.csv --out ../katalog
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import karte  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default="katalog")
    ap.add_argument("--layout", default="rahmen")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--geschichten", action="store_true", default=True)
    a = ap.parse_args()
    katalog = []
    with open(a.csv, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f)):
            if a.limit and i >= a.limit:
                break
            args = argparse.Namespace(ort=row["ort"], mitte=None, radius=None, stil=row.get("stil") or "papier",
                                      format=row.get("format") or "50x70", layout=a.layout, titel=None, untertitel=None,
                                      zeile=None, pin=[], ohne_strassennamen=False, geschichten=a.geschichten,
                                      ohne_grenze=False, out=a.out, vorschau_px_pro_mm=1.6, druck_dpi=None)
            try:
                out = karte.erstellen(args)
            except SystemExit as e:
                print("ÜBERSPRUNGEN:", row["ort"], e)
                continue
            meta = json.load(open(out["pdf"][:-4] + ".json"))
            meta["dateien"] = {k: os.path.basename(v) for k, v in out.items()}
            meta["abfrage"] = row["ort"]
            katalog.append(meta)
    with open(os.path.join(a.out, "katalog.json"), "w") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=1)
    print(f"{len(katalog)} Viertel fertig, katalog.json geschrieben")


if __name__ == "__main__":
    main()
