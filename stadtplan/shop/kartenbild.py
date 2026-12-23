"""Titelbild je Produkt: ganzes Poster gerade von vorn plus Lupe auf die Strassennamen."""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

HIER = Path(__file__).resolve().parent
KAT = HIER.parent / "katalog"
ZIEL = HIER / "titel"
B, H = 1600, 2000      # Entwurfsmasse
F = 1.25               # Ausgabe 2000 x 2500

KRAEFTIG = [(35, 70, 200), (14, 110, 80), (217, 72, 43)]   # Kobalt, Gruen, Tomate
LEUCHTEND = [(255, 190, 40), (232, 76, 48)]                  # Gelb, Rot fuer dunkle Poster

def hintergrund(name, poster):
    hell = sum(poster.getpixel((20, 20))) > 384
    farben = KRAEFTIG if hell else LEUCHTEND
    return farben[sum(map(ord, name)) % len(farben)]

def vollste_stelle(poster):
    """Sucht in der Karte den Ausschnitt mit den meisten Kanten, damit die Lupe nie ins Leere zeigt."""
    k = poster.convert("L").resize((400, 560)).filter(ImageFilter.FIND_EDGES)
    r = 34
    def dichte(p):
        return sum(k.crop((p[0] - r, p[1] - r, p[0] + r, p[1] + r)).histogram()[40:])
    x, y = max(((x, y) for x in range(100, 301, 10) for y in range(100, 281, 10)), key=dichte)
    return x / 400, y / 560

def p(v):
    return round(v * F)

def bild(name):
    pdf = KAT / f"{name}_rahmen_50x70.pdf"
    if not pdf.exists():
        pdf = KAT / "konzepte" / f"{name}_50x70.pdf"
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile", str(pdf), f"{t}/s"], check=True)
        Image.MAX_IMAGE_PIXELS = None
        gross = Image.open(f"{t}/s.png").convert("RGB")
    grund = Image.new("RGB", (p(B), p(H)), hintergrund(name, gross))
    ph = p(1760)
    pw = round(ph * gross.width / gross.height)
    x, y = (p(B) - pw) // 2 - p(60), p(90)
    schatten = Image.new("L", (p(B), p(H)), 0)
    ImageDraw.Draw(schatten).rectangle((x + p(14), y + p(26), x + pw + p(14), y + ph + p(26)), fill=120)
    grund.paste((12, 12, 20), mask=schatten.filter(ImageFilter.GaussianBlur(28)))
    grund.paste(gross.resize((pw, ph), Image.LANCZOS), (x, y))

    lupe = vollste_stelle(gross) if name.startswith("schrift") else (.46, .36)
    d_lupe = p(680)                       # Durchmesser im Titelbild
    aus = round(gross.width * (.30 if name.startswith("schrift") else .17))  # Ausschnitt fuer die Lupe
    cx, cy = int(gross.width * lupe[0]), int(gross.height * lupe[1])
    teil = gross.crop((cx - aus // 2, cy - aus // 2, cx + aus // 2, cy + aus // 2)).resize((d_lupe, d_lupe), Image.LANCZOS)
    maske = Image.new("L", (d_lupe * 3, d_lupe * 3), 0)
    ImageDraw.Draw(maske).ellipse((0, 0, d_lupe * 3 - 1, d_lupe * 3 - 1), fill=255)
    maske = maske.resize((d_lupe, d_lupe), Image.LANCZOS)
    lx, ly = p(B) - d_lupe - p(30), p(500)      # ueber der Karte, der Ortsname bleibt frei
    s = Image.new("L", (p(B), p(H)), 0)
    ImageDraw.Draw(s).ellipse((lx + p(6), ly + p(22), lx + d_lupe + p(6), ly + d_lupe + p(22)), fill=150)
    grund.paste((12, 12, 20), mask=s.filter(ImageFilter.GaussianBlur(26)))
    grund.paste(teil, (lx, ly), maske)
    ImageDraw.Draw(grund).ellipse((lx - p(7), ly - p(7), lx + d_lupe + p(7), ly + d_lupe + p(7)), outline=(255, 255, 255), width=p(18))
    ZIEL.mkdir(exist_ok=True)
    grund.save(ZIEL / f"{name}_titel.jpg", quality=92, subsampling=0)

for n in sys.argv[1:]:
    bild(n)
