#!/usr/bin/env python3
"""Zeigt ein Poster gerahmt an der Wand (Produktbild für den Shop und für Pinterest).
Beispiel: python3 mockup.py ../beispiele/plagwitz_leipzig_tinte_rahmen_50x70_vorschau.jpg --rahmen eiche --wand salbei"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WAENDE = {"warm": (236, 229, 218), "salbei": (214, 221, 205), "greige": (214, 208, 199), "dunkel": (58, 62, 70), "rosa": (233, 214, 205)}
RAHMEN = {"schwarz": (24, 24, 26), "eiche": (196, 158, 112), "weiss": (244, 242, 238), "nuss": (96, 66, 46)}


def mockup(src, out, rahmen="schwarz", wand="warm", breite=2000, hoehe=1500, passepartout=True):
    rng = np.random.default_rng(5)
    poster = Image.open(src).convert("RGB")
    wc = np.array(WAENDE[wand], np.float32)
    y = np.linspace(1.04, 0.94, hoehe, dtype=np.float32)[:, None, None]
    wall = np.clip(wc * y + rng.normal(0, 2.2, (hoehe, breite, 1)), 0, 255).astype(np.uint8)
    img = Image.fromarray(np.broadcast_to(wall, (hoehe, breite, 3)).copy()).convert("RGBA")
    # Rahmenmaße: Poster ca. 58 % der Bildhöhe
    ph = int(hoehe * 0.58)
    pw = int(ph * poster.width / poster.height)
    rb = max(int(pw * 0.028), 10)
    mat = int(pw * 0.09) if passepartout else 0
    fw, fh = pw + 2 * (rb + mat), ph + 2 * (rb + mat)
    fx, fy = (breite - fw) // 2, int(hoehe * 0.12)
    # Sideboard
    sb_y = int(hoehe * 0.80)
    d = ImageDraw.Draw(img)
    d.rectangle((0, sb_y, breite, hoehe), fill=(*[int(c * 0.86) for c in WAENDE[wand]], 255))
    d.rectangle((0, sb_y, breite, sb_y + 10), fill=(*[int(c * 0.72) for c in WAENDE[wand]], 255))
    # Schatten
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((fx + 10, fy + 22, fx + fw + 10, fy + fh + 22), fill=(0, 0, 0, 120))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    # Rahmen
    d = ImageDraw.Draw(img)
    rc = RAHMEN[rahmen]
    d.rectangle((fx, fy, fx + fw, fy + fh), fill=(*rc, 255))
    d.rectangle((fx + rb, fy + rb, fx + fw - rb, fy + fh - rb), fill=(250, 248, 244, 255))
    if mat:
        d.rectangle((fx + rb + mat - 3, fy + rb + mat - 3, fx + fw - rb - mat + 3, fy + fh - rb - mat + 3), fill=(226, 222, 214, 255))
    img.paste(poster.resize((pw, ph), Image.LANCZOS), (fx + rb + mat, fy + rb + mat))
    # leichter Glanz
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(fx + rb, fy + rb), (fx + rb + int(fw * 0.5), fy + rb), (fx + rb, fy + rb + int(fh * 0.38))], fill=(255, 255, 255, 14))
    img.alpha_composite(gl)
    # Pflanze (einfache Silhouette) und Bücher auf dem Sideboard
    d = ImageDraw.Draw(img)
    bx = int(breite * 0.14)
    for i, (w_, h_, c) in enumerate([(70, 120, (60, 70, 82)), (56, 98, (180, 120, 90)), (64, 140, (225, 218, 205))]):
        d.rectangle((bx + i * 72, sb_y - h_, bx + i * 72 + w_, sb_y), fill=(*c, 255))
    vx = int(breite * 0.84)
    d.polygon([(vx - 34, sb_y), (vx + 34, sb_y), (vx + 26, sb_y - 90), (vx - 26, sb_y - 90)], fill=(170, 150, 130, 255))
    for ang, ln in ((-35, 150), (-12, 190), (10, 170), (32, 140), (0, 210)):
        import math
        ex, ey = vx + math.sin(math.radians(ang)) * ln, sb_y - 90 - math.cos(math.radians(ang)) * ln
        d.line((vx, sb_y - 90, ex, ey), fill=(88, 112, 84, 255), width=7)
        d.ellipse((ex - 26, ey - 14, ex + 26, ey + 14), fill=(96, 124, 92, 255))
    img.convert("RGB").save(out, quality=90)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("vorschau")
    ap.add_argument("--rahmen", default="schwarz", choices=list(RAHMEN))
    ap.add_argument("--wand", default="warm", choices=list(WAENDE))
    ap.add_argument("--ohne-passepartout", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    out = a.out or os.path.splitext(a.vorschau)[0].replace("_vorschau", "") + "_mockup.jpg"
    print(mockup(a.vorschau, out, a.rahmen, a.wand, passepartout=not a.ohne_passepartout))
