#!/usr/bin/env python3
"""Rückendrucke im College-Stil. Entwürfe: trikot, zurueck, roemisch. Vorschau: python3 trikot.py ZIELORDNER"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import motiv

S = Path(__file__).resolve().parent / "schriften"
CREME, ROT = motiv.CREME + (255,), (178, 52, 66, 255)
W, H = 3000, 3600


def font(name, gr):
    return ImageFont.truetype(str(S / name), int(gr))


def zeile(z, y, text, name, gr, farbe=CREME, breite=2800, rand=0, randfarbe=None):
    while z.textlength(text, font=font(name, gr)) + 2 * rand > breite:
        gr -= 8
    z.text((W / 2, y), text, font=font(name, gr), fill=farbe, anchor="ms", stroke_width=rand, stroke_fill=randfarbe)


def bogen(bild, text, y, gr, radius=2600):
    """Text auf einem Kreisbogen, wie bei College-Jacken."""
    f = font("Graduate-Regular.ttf", gr)
    z = ImageDraw.Draw(bild)
    abst = 20
    breiten = [z.textlength(c, font=f) + abst for c in text]
    x = -sum(breiten) / 2
    for c, b in zip(text, breiten):
        w = (x + b / 2) / radius
        feld = Image.new("RGBA", (int(gr * 2), int(gr * 2)))
        ImageDraw.Draw(feld).text((gr, gr), c, font=f, fill=CREME, anchor="mm")
        feld = feld.rotate(-math.degrees(w), resample=Image.BICUBIC)
        bild.alpha_composite(feld, (int(W / 2 + radius * math.sin(w) - gr), int(y + radius * (1 - math.cos(w)) - gr)))
        x += b


def trikot(name, zahl, unten):
    b = Image.new("RGBA", (W, H))
    bogen(b, name.upper(), 520, 660)
    z = ImageDraw.Draw(b)
    zeile(z, 2750, zahl, "Graduate-Regular.ttf", 2100, farbe=ROT, rand=55, randfarbe=CREME)
    z.line([(450, 3000), (2550, 3000)], fill=CREME, width=28)
    zeile(z, 3380, unten, "Graduate-Regular.ttf", 290)
    return b


def zurueck(oben, mitte, name):
    b = Image.new("RGBA", (W, H))
    z = ImageDraw.Draw(b)
    zeile(z, 800, oben, "Anton-Regular.ttf", 560)
    zeile(z, 1420, mitte, "Anton-Regular.ttf", 560)
    zeile(z, 2900, name.upper(), "Anton-Regular.ttf", 1500, farbe=ROT, rand=40, randfarbe=CREME)
    return b


def roemisch(teile, name):
    b = Image.new("RGBA", (W, H))
    z = ImageDraw.Draw(b)
    for i, t in enumerate(teile):
        zeile(z, 1000 + i * 960, t, "Anton-Regular.ttf", 1000, farbe=ROT if i == 1 else CREME)
    zeile(z, 3450, name.upper(), "Graduate-Regular.ttf", 230)
    return b


ENTWUERFE = {
    "1-trikot": (trikot("Lea", "14", "SEIT 2021"), trikot("Tim", "06", "SEIT 2021")),
    "2-zurueck": (zurueck("FALLS VERLOREN,", "ZURÜCK AN", "Tim"), zurueck("ICH BIN", "ÜBRIGENS", "Tim")),
    "3-roemisch": (roemisch(["XIV", "VI", "XXI"], "Lea & Tim"), roemisch(["XIV", "VI", "XXI"], "Tim & Lea")),
}

RUECKEN = ("M222 118 C250 104 268 96 290 92 L390 92 C412 96 430 104 458 118 C505 135 535 148 548 180 "
           "C575 265 600 400 622 520 L548 540 C530 465 512 395 494 330 C492 430 494 540 498 640 "
           "C430 662 250 662 182 640 C186 540 188 430 186 330 C168 395 150 465 132 540 L58 520 "
           "C80 400 105 265 132 180 C145 148 175 135 222 118 Z")


def hoodie(farbe, bild):
    """SVG eines Hoodies von hinten (Kapuze liegt am Nacken)."""
    return f'''<svg viewBox="40 60 600 610" width="640" xmlns="http://www.w3.org/2000/svg">
<path d="{RUECKEN}" fill="{farbe}"/>
<path d="M262 96 C290 80 390 80 418 96 C412 150 385 182 340 192 C295 182 268 150 262 96Z" fill="{farbe}" stroke="#000" stroke-opacity=".35" stroke-width="3"/>
<path d="M183 612 C260 630 420 630 497 612 L498 640 C430 662 250 662 182 640Z" fill="#000" opacity=".18"/>
<path d="M62 497 L136 517 L132 540 L58 520ZM618 497 L544 517 L548 540 L622 520Z" fill="#000" opacity=".2"/>
<image href="file://{bild}" x="228" y="210" width="224" height="268.8"/></svg>'''


if __name__ == "__main__":
    ziel = Path(sys.argv[1]).resolve()
    for name, paar in ENTWUERFE.items():
        svgs = ""
        for nr, (bild, farbe) in enumerate(zip(paar, ("#1e1f20", "#1e1f20")), 1):
            p = ziel / f"{name}-{nr}.png"
            bild.save(p, dpi=(300, 300))
            svgs += hoodie(farbe, p)
        (ziel / f"{name}.html").write_text('<meta charset="utf-8"><style>body{margin:0;width:1300px;height:690px;display:flex;'
                                          'justify-content:center;align-items:center;background:#e9e1d4}</style>' + svgs)
        subprocess.run(["node", "-e", "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
                        "const p=await b.newPage({viewport:{width:1300,height:690}});await p.goto('file://%s');"
                        "await p.screenshot({path:'%s'});await b.close()})()" % (ziel / f"{name}.html", ziel / f"{name}.jpg")], check=True)
    alle = Image.new("RGB", (1300, 2090), "white")
    for i, name in enumerate(ENTWUERFE):
        alle.paste(Image.open(ziel / f"{name}.jpg"), (0, i * 700))
    alle.save(ziel / "entwuerfe.jpg", quality=90)
