"""Titelbild der Startseite: drei Poster nebeneinander, direkt aus den Druckdaten."""
import subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

HIER = Path(__file__).resolve().parent
KAT = HIER.parent / "katalog"
B, H = 2000, 1800

def poster(name):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", str(KAT / f"{name}_rahmen_50x70.pdf"), f"{t}/s"], check=True)
        return Image.open(f"{t}/s.png").convert("RGB")

grund = Image.new("RGB", (B, H), (35, 70, 200))
for name, breite, x, y in (("haidhausen_munchen_terracotta", 760, 90, 330), ("winterhude_hamburg_blaupause", 760, 1150, 330),
                           ("ehrenfeld_koln_papier", 920, 540, 190)):
    p = poster(name)
    p = p.resize((breite, round(breite * p.height / p.width)), Image.LANCZOS)
    s = Image.new("L", (B, H), 0)
    ImageDraw.Draw(s).rectangle((x + 16, y + 30, x + breite + 16, y + p.height + 30), fill=150)
    grund.paste((8, 10, 30), mask=s.filter(ImageFilter.GaussianBlur(34)))
    grund.paste(p, (x, y))
grund.save(HIER / "titel" / "mellivo-start.jpg", quality=92, subsampling=0)
