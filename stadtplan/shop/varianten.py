"""Entwuerfe fuer ruhigere Farbwelten: Wand mit Fensterlicht, weicher Doppelschatten."""
import random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import subprocess, tempfile

KAT = Path(__file__).resolve().parent.parent / "katalog"
_cache = {}

def poster(name):
    if name not in _cache:
        pdf = KAT / f"{name}_rahmen_50x70.pdf"
        if not pdf.exists():
            pdf = KAT / "konzepte" / f"{name}_50x70.pdf"
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["pdftoppm", "-png", "-r", "200", "-singlefile", str(pdf), f"{t}/s"], check=True)
            _cache[name] = Image.open(f"{t}/s.png").convert("RGB")
    return _cache[name]

def wand(b, h, farbe):
    """Verlauf von oben links plus schraege Lichtbahnen wie vom Fenster, mit feinem Korn."""
    klein = Image.new("L", (100, 100))
    klein.putdata([int(150 - (x + y) * .55) for y in range(100) for x in range(100)])
    licht = klein.resize((b, h))
    bahn = Image.new("L", (b, h), 0)
    d = ImageDraw.Draw(bahn)
    for start in (.08, .46):
        d.polygon([(b * start, 0), (b * (start + .27), 0), (b * (start - .12), h), (b * (start - .39), h)], fill=34)
    licht = ImageChops.add(licht, bahn.filter(ImageFilter.GaussianBlur(b // 40)))
    g = Image.merge("RGB", [licht.point(lambda v, c=c: max(0, min(255, int(c + (v - 110) * .38)))) for c in farbe])
    random.seed(1)
    korn = Image.effect_noise((b, h), 5)
    return ImageChops.add(g, Image.merge("RGB", [korn] * 3), 1, -128)

def legen(grund, bild, x, y):
    for dx, dy, weich, stark in ((5, 9, 7, 70), (34, 60, 45, 95)):
        s = Image.new("L", grund.size, 0)
        ImageDraw.Draw(s).rectangle((x + dx, y + dy, x + bild.width + dx, y + bild.height + dy), fill=stark)
        grund.paste((10, 12, 12), mask=s.filter(ImageFilter.GaussianBlur(weich)))
    grund.paste(bild, (x, y))

def breit(name, w):
    p = poster(name)
    return p.resize((w, round(w * p.height / p.width)), Image.LANCZOS)

def titel(name, farbe):
    g = wand(1200, 1500, farbe)
    p = breit(name, 880)
    legen(g, p, 160, 130)
    return g

def start(farbe):
    g = wand(2000, 1800, farbe)
    legen(g, breit("haidhausen_munchen_terracotta", 720), 170, 420)
    legen(g, breit("winterhude_hamburg_blaupause", 720), 1110, 420)
    legen(g, breit("ehrenfeld_koln_papier", 880), 560, 250)
    return g
