"""Titelbild je Produkt: ganzes Poster gerade von vorn plus Lupe auf die Strassennamen."""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

HIER = Path(__file__).resolve().parent
KAT = HIER.parent / "katalog"
ZIEL = HIER / "titel"
B, H = 1600, 2000

def bild(name, lupe=(.46, .36)):
    pdf = KAT / f"{name}_rahmen_50x70.pdf"
    if not pdf.exists():
        pdf = KAT / "konzepte" / f"{name}_50x70.pdf"
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", str(pdf), f"{t}/s"], check=True)
        Image.MAX_IMAGE_PIXELS = None
        gross = Image.open(f"{t}/s.png").convert("RGB")
    grund = Image.new("RGB", (B, H), (201, 183, 160))
    ph = 1760
    pw = round(ph * gross.width / gross.height)
    x, y = (B - pw) // 2 - 60, 90
    schatten = Image.new("L", (B, H), 0)
    ImageDraw.Draw(schatten).rectangle((x + 14, y + 26, x + pw + 14, y + ph + 26), fill=120)
    grund.paste((70, 52, 38), mask=schatten.filter(ImageFilter.GaussianBlur(28)))
    grund.paste(gross.resize((pw, ph), Image.LANCZOS), (x, y))

    d_lupe = 680                       # Durchmesser im Titelbild
    aus = round(gross.width * (.30 if name.startswith("schrift") else .17))  # Ausschnitt fuer die Lupe
    cx, cy = int(gross.width * lupe[0]), int(gross.height * lupe[1])
    teil = gross.crop((cx - aus // 2, cy - aus // 2, cx + aus // 2, cy + aus // 2)).resize((d_lupe, d_lupe), Image.LANCZOS)
    maske = Image.new("L", (d_lupe * 3, d_lupe * 3), 0)
    ImageDraw.Draw(maske).ellipse((0, 0, d_lupe * 3 - 1, d_lupe * 3 - 1), fill=255)
    maske = maske.resize((d_lupe, d_lupe), Image.LANCZOS)
    lx, ly = B - d_lupe - 30, 500      # ueber der Karte, der Ortsname bleibt frei
    s = Image.new("L", (B, H), 0)
    ImageDraw.Draw(s).ellipse((lx + 6, ly + 22, lx + d_lupe + 6, ly + d_lupe + 22), fill=150)
    grund.paste((50, 36, 26), mask=s.filter(ImageFilter.GaussianBlur(26)))
    grund.paste(teil, (lx, ly), maske)
    ImageDraw.Draw(grund).ellipse((lx - 7, ly - 7, lx + d_lupe + 7, ly + d_lupe + 7), outline=(158, 74, 51), width=14)
    ZIEL.mkdir(exist_ok=True)
    grund.save(ZIEL / f"{name}_titel.jpg", quality=90)

for n in sys.argv[1:]:
    bild(n)
