#!/usr/bin/env python3
"""Druckmotiv "Herzkarte": die echten Straßen eures Ortes in Herzform, darunter Datum und Ort.
  python3 herz.py 50.9375 6.9632 14.06.2021 "Köln, Rheinufer" ZIEL.png"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "stadtplan" / "generator"))
import daten as D  # noqa: E402
import motiv  # noqa: E402

ROT = (168, 58, 72)
BREIT = {"motorway": 30, "trunk": 30, "primary": 28, "secondary": 24, "tertiary": 20}


def herzform(cx, cy, b):
    pts = []
    for i in range(400):
        t = i / 400 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * b / 32, cy - (y + 2.5) * b / 32))
    return pts


def herzkarte(lat, lon, datum, ort, radius=650):
    proj = D.Proj(lat, lon)
    hx, hy = radius * 1.1, radius * 1.1
    lo, hi = proj.inv(-hx, -hy), proj.inv(hx, hy)
    d = D.verarbeiten(D.holen((lo[1], lo[0], hi[1], hi[0]), "mittel"), proj)
    W, H, cx, cy, hb = 3000, 3600, 1500, 1330, 2700
    k = hb / (2 * radius)
    px = lambda line: [(cx + x * k, cy - y * k) for x, y in line.coords]
    karte = Image.new("L", (W, H))
    z = ImageDraw.Draw(karte)
    for r in d.roads:
        z.line(px(r["line"]), fill=255, width=BREIT.get(r["hw"], 13), joint="curve")
    for g in d.water:
        for p in getattr(g, "geoms", [g]):
            z.polygon(px(p.exterior), fill=0)
            z.line(px(p.exterior), fill=255, width=16)
            # Wellenschraffur, damit der Fluss als Wasser lesbar ist
            m = Image.new("L", (W, H))
            ImageDraw.Draw(m).polygon(px(p.exterior), fill=255)
            w = Image.new("L", (W, H))
            wz = ImageDraw.Draw(w)
            for y0 in range(0, H, 80):
                wz.line([(x, y0 + 9 * math.sin(x / 38)) for x in range(0, W + 20, 20)], fill=255, width=9)
            karte = ImageChops.lighter(karte, ImageChops.multiply(m, w))
            z = ImageDraw.Draw(karte)
    form = Image.new("L", (W, H))
    ImageDraw.Draw(form).polygon(herzform(cx, cy, hb), fill=255)
    karte = ImageChops.multiply(karte, form)
    bild = Image.new("RGBA", (W, H))
    bild.paste(motiv.CREME + (255,), (0, 0), karte)
    z = ImageDraw.Draw(bild)
    rand = herzform(cx, cy, hb)
    z.line(rand + rand[:2], fill=motiv.CREME + (255,), width=20, joint="curve")
    z.polygon(herzform(cx, cy, 340), fill=(0, 0, 0, 0))
    z.polygon(herzform(cx, cy, 260), fill=ROT + (255,))
    f = motiv.CREME + (255,)
    z.text((1500, 2920), datum, font=motiv._passend(z, datum, "gross", 390, 2700), fill=f, anchor="mm")
    z.text((1500, 3250), ort.upper(), font=motiv._passend(z, ort.upper(), "klein", 150, 2600), fill=f, anchor="mm")
    return bild


if __name__ == "__main__":
    lat, lon, datum, ort, ziel = sys.argv[1:]
    herzkarte(float(lat), float(lon), datum, ort).save(ziel, dpi=(300, 300))
    print("Gespeichert:", ziel)
