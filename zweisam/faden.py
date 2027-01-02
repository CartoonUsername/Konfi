#!/usr/bin/env python3
"""Druckmotiv "Ein Herz zu zweit": jeder Hoodie trägt eine Herzhälfte und die Hälfte des Datums.
  python3 faden.py 14.06.2021 Lea Tim ZIELORDNER"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import motiv


def _haelfte(seite):
    """Punkte einer Herzhälfte, Mittelachse bei x = 0. seite -1 = links, 1 = rechts."""
    kurven = [((0, -8), (3, -17), (17, -18), (17, -4)), ((17, -4), (17, 7), (7, 12), (0, 19))]
    pts = []
    for p0, p1, p2, p3 in kurven:
        for i in range(121):
            t = i / 120
            x, y = ((1 - t) ** 3 * p0[j] + 3 * (1 - t) ** 2 * t * p1[j] + 3 * (1 - t) * t ** 2 * p2[j] + t ** 3 * p3[j]
                    for j in (0, 1))
            pts.append((seite * x, y))
    return pts


def druck(nr, datum, name, farbe=motiv.CREME, breite=3000):
    """nr 1 steht links (Herzhälfte am rechten Rand), nr 2 rechts."""
    s = 2  # doppelt zeichnen, dann verkleinern: glatte Kanten
    W, H = 3000 * s, 3600 * s
    b = Image.new("RGBA", (W, H))
    z = ImageDraw.Draw(b)
    f = farbe + (255,)
    seite = -1 if nr == 1 else 1
    achse = (2860 if nr == 1 else 140) * s
    k = 86 * s
    pts = [(achse + x * k, 1300 * s + y * k) for x, y in _haelfte(seite)]
    z.polygon(pts, fill=f)  # Punkte laufen von der Kerbe zur Spitze, die Achse schließt die Hälfte
    tag, monat, jahr = datum.split(".")
    teil = f"{tag}.{monat}." if nr == 1 else jahr
    anker, x = ("rs", 2860) if nr == 1 else ("ls", 140)
    z.text((x * s, 3170 * s), teil, font=motiv._passend(z, teil, "gross", 640 * s, 2400 * s), fill=f, anchor=anker)
    z.text((x * s, 3500 * s), name.upper(), font=motiv._passend(z, name.upper(), "klein", 240 * s, 2400 * s), fill=f, anchor=anker)
    return b.resize((breite, breite * 6 // 5), Image.LANCZOS)


if __name__ == "__main__":
    datum, a, c, ordner = sys.argv[1:]
    for nr, name in ((1, a), (2, c)):
        ziel = Path(ordner) / f"zweisam-herz-{nr}.png"
        druck(nr, datum, name).save(ziel, dpi=(300, 300))
        print("Gespeichert:", ziel)
