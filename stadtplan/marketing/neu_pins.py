#!/usr/bin/env python3
"""Schreibt pins_extra.json: Adress-Poster (nach Anlässen) und die Viertel aus katalog/neu."""
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parent / "shop"), str(HIER.parent / "generator")]
import neu_bilder  # noqa: E402

ZUHAUSE = [
    ("weiss", "Geschenk zum Einzug: eure neue Adresse als Poster",
     "Eine Karte rund um die neue Wohnung, mit Herz auf dem Haus, Namen und Datum. Ab 34 €."),
    ("salbei", "Hochzeitsgeschenk: der Ort, an dem alles anfing",
     "Euer Ort als Poster in Herzform, mit Namen und Datum. Ab 34 €, versandkostenfrei in Deutschland."),
    ("schwarz", "Geschenk zum Valentinstag: euer Zuhause als Herz",
     "Adresse eingeben, Vorschau ansehen, bestellen. Am besten bis Anfang Februar."),
    ("haeuser", "Unser Zuhause als Poster",
     "Dein Haus markiert, die Straßen drumherum, darunter eure Namen. Ab 34 €."),
]


def liste():
    aus = [{"datei": f"shop/zuhause/zuhause-poster-{farbe}.jpg", "ort": "mit deiner Adresse",
            "handle": "zuhause-poster", "titel": titel, "text": text} for farbe, titel, text in ZUHAUSE]
    for h, art, viertel, stadt, *_ in neu_bilder.posten():
        was = "Stadtplan-Poster" if art == "stadtplan" else "Schriftkarte"
        for bild, titel in (("wand", f"Für alle, die {viertel} lieben"), ("titel", f"Dein Viertel als Poster: {viertel}")):
            aus.append({"datei": f"shop/neu/{h}_{bild}.jpg", "ort": f"{viertel}, {stadt}", "handle": h, "titel": titel,
                        "text": f"{was} {viertel} in {stadt}: eine Geschenkidee zum Einzug, Abschied oder Geburtstag. Poster ohne Rahmen."})
    return aus


if __name__ == "__main__":
    daten = liste()
    for d in daten:
        assert (HIER.parent / d["datei"]).exists(), d["datei"]
    (HIER / "pins_extra.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1))
    print(len(daten), "Pins")
