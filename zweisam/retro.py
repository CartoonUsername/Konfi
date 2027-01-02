#!/usr/bin/env python3
"""Rückendruck "Retro-College" als SVG, gerendert mit Chromium (transparent, 3000 x 3600).
  python3 retro.py Lea 14 Juni 2021 ZIEL.png"""
import base64
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = Path(__file__).resolve().parent / "schriften"
CREME, ROT, TIEF, GOLD = "#f1e6cf", "#c4343f", "#6e1620", "#d9a441"


def schriften():
    aus = ""
    for fam, datei in (("G", "Graduate-Regular.ttf"), ("A", "Anton-Regular.ttf"), ("P", "Pacifico-Regular.ttf")):
        b = base64.b64encode((S / datei).read_bytes()).decode()
        aus += f"@font-face{{font-family:{fam};src:url(data:font/ttf;base64,{b})}}"
    return aus


def stern(x, y, r, farbe):
    import math
    p = []
    for i in range(10):
        w = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * .42
        p.append(f"{x + rr * math.cos(w):.1f},{y + rr * math.sin(w):.1f}")
    return f'<polygon points="{" ".join(p)}" fill="{farbe}"/>'


def svg(name, zahl, monat, jahr):
    n = name.upper()
    ng = min(430, int(2300 / max(len(n), 1) * 1.25))

    def lagen(text_attr, inhalt, schichten):
        return "".join(f'<text {text_attr} fill="{fill}" stroke="{st}" stroke-width="{w}" stroke-linejoin="round" '
                       f'transform="translate({dx},{dy})">{inhalt}</text>' for fill, st, w, dx, dy in schichten)

    name_l = lagen(f'font-family="G" font-size="{ng}" letter-spacing="14" text-anchor="middle"',
                   f'<textPath href="#oben" startOffset="50%">{n}</textPath>',
                   [(TIEF, TIEF, 46, 22, 26), (ROT, ROT, 44, 0, 0), (CREME, CREME, 4, 0, 0)])
    zahl_l = lagen('x="1500" y="2470" font-family="G" font-size="1780" text-anchor="middle"', zahl,
                   [(TIEF, TIEF, 150, 48, 56), (CREME, CREME, 150, 0, 0), ("#14151a", "#14151a", 84, 0, 0), (ROT, ROT, 6, 0, 0)])
    wort_l = lagen('x="1500" y="2420" font-family="P" font-size="520" text-anchor="middle"', "zu zweit",
                   [("#14151a", "#14151a", 110, 0, 0), (TIEF, TIEF, 20, 16, 20), (CREME, CREME, 6, 0, 0)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="3000" height="3600" viewBox="0 0 3000 3600">
<style>{schriften()}</style>
<defs><path id="oben" d="M330 960 Q1500 330 2670 960"/><path id="unten" d="M420 3010 Q1500 3420 2580 3010"/></defs>
{name_l}
{stern(360, 1180, 95, GOLD)}{stern(2640, 1180, 95, GOLD)}
{zahl_l}
<g transform="rotate(-7 1500 2250)">{wort_l}
<path d="M900 2560 C1300 2500 1750 2500 2130 2470" fill="none" stroke="{GOLD}" stroke-width="34" stroke-linecap="round"/></g>
<text font-family="A" font-size="250" letter-spacing="26" fill="{CREME}" text-anchor="middle"><textPath href="#unten" startOffset="50%">SEIT {monat.upper()} {jahr}</textPath></text>
{stern(270, 2900, 70, ROT)}{stern(2730, 2900, 70, ROT)}
</svg>'''


def abnutzen(bild, saat=7):
    """Feine Risse und Sprenkel wie bei einem getragenen Vintage-Druck."""
    r = random.Random(saat)
    w, h = bild.size
    m = Image.new("L", (w, h), 255)
    z = ImageDraw.Draw(m)
    for _ in range(9000):
        x, y, s = r.randrange(w), r.randrange(h), r.choice([2, 3, 3, 4, 5, 7])
        z.ellipse([x, y, x + s, y + s * r.choice([1, 1, 2])], fill=0)
    for _ in range(240):
        x, y = r.randrange(w), r.randrange(h)
        z.line([(x, y), (x + r.randint(-90, 90), y + r.randint(-18, 18))], fill=0, width=r.choice([2, 3]))
    bild.putalpha(ImageChops.multiply(bild.getchannel("A"), m.filter(ImageFilter.GaussianBlur(.8))))
    return bild


def druck(name, zahl, monat, jahr, ziel):
    tmp = Path(tempfile.mkdtemp())
    (tmp / "d.html").write_text('<meta charset="utf-8"><body style="margin:0">' + svg(name, zahl, monat, jahr))
    subprocess.run(["node", "-e", "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
                    "const p=await b.newPage({viewport:{width:3000,height:3600}});await p.goto('file://%s');"
                    "await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:'%s',omitBackground:true});await b.close()})()"
                    % (tmp / "d.html", ziel)], check=True)
    abnutzen(Image.open(ziel).convert("RGBA")).save(ziel, dpi=(300, 300))


def auf_stoff(drucke, ziel):
    """Vorschau: die Drucke groß auf dunklem Sweatstoff nebeneinander."""
    b, h = 1200 * len(drucke), 1500
    stoff = Image.effect_noise((b, h), 16).filter(ImageFilter.GaussianBlur(.7))
    bild = Image.merge("RGB", [stoff.point(lambda v, g=g: g + (v - 128) // 3) for g in (28, 29, 33)]).convert("RGBA")
    for i, p in enumerate(drucke):
        bild.alpha_composite(Image.open(p).resize((1080, 1296), Image.LANCZOS), (1200 * i + 60, 90))
    bild.convert("RGB").save(ziel, quality=92)


if __name__ == "__main__":
    name, zahl, monat, jahr, ziel = sys.argv[1:]
    druck(name, zahl, monat, jahr, str(Path(ziel).resolve()))
