#!/usr/bin/env python3
"""Schlichtes Logo im Aufbau wie Mellivo: Kachel mit Buchstabe, daneben der Name. python3 logo.py ZIELORDNER"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

F = Path(__file__).resolve().parents[1] / "stadtplan/generator/fonts/cormorant-garamond-600-normal.ttf"
WEIN, TINTE, CREME = (122, 46, 58), (43, 35, 32), (247, 241, 232)


def kachel(n):
    g = n * 4
    im = Image.new("RGBA", (g, g))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, g - 1, g - 1), radius=g * .2, fill=WEIN)
    d.text((g / 2, g / 2), "D", font=ImageFont.truetype(str(F), int(g * .86)), fill=CREME, anchor="mm")
    return im.resize((n, n), Image.LANCZOS)


def logo(name="Duobande"):
    f = ImageFont.truetype(str(F), 190)
    links, oben, rechts, unten = f.getbbox(name)
    im = Image.new("RGBA", (214 + rechts - links + 4, 170))
    im.alpha_composite(kachel(170))
    ImageDraw.Draw(im).text((214 - links, (170 - (unten - oben)) / 2 - oben), name, font=f, fill=TINTE)
    return im


if __name__ == "__main__":
    ziel = Path(sys.argv[1])
    logo().save(ziel / "duobande-logo.png")
    kachel(512).save(ziel / "duobande-profilbild.png")
