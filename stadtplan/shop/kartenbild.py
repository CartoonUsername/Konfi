"""Titelbilder je Produkt und Startbild: die Druckdatei pur auf ruhigem Grau, ohne Effekte."""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

HIER = Path(__file__).resolve().parent
KAT = HIER.parent / "katalog"
ZIEL = HIER / "titel"
GRAU = (233, 231, 226)

def poster(name, breite):
    pdf = KAT / f"{name}_rahmen_50x70.pdf"
    if not pdf.exists():
        pdf = KAT / "konzepte" / f"{name}_50x70.pdf"
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", str(pdf), f"{t}/s"], check=True)
        p = Image.open(f"{t}/s.png").convert("RGB")
    return p.resize((breite, round(breite * p.height / p.width)), Image.LANCZOS)

def lege(grund, p, x, y):
    s = Image.new("L", grund.size, 0)
    ImageDraw.Draw(s).rectangle((x, y + 8, x + p.width, y + p.height + 8), fill=46)
    grund.paste((0, 0, 0), mask=s.filter(ImageFilter.GaussianBlur(16)))
    grund.paste(p, (x, y))

def titel(name):
    g = Image.new("RGB", (2000, 2500), GRAU)
    p = poster(name, 1500)
    lege(g, p, 250, (2500 - p.height) // 2)
    g.save(ZIEL / f"{name}_titel.jpg", quality=92, subsampling=0)

def start():
    g = Image.new("RGB", (2400, 1100), GRAU)
    for i, n in enumerate(("ehrenfeld_koln_papier", "schrift_eppendorf", "kreuzberg_berlin_nacht")):
        p = poster(n, 640)
        lege(g, p, 130 + i * 750, (1100 - p.height) // 2)
    g.save(ZIEL / "mellivo-start.jpg", quality=92, subsampling=0)

if __name__ == "__main__":
    for n in sys.argv[1:]:
        titel(n)
    start()
