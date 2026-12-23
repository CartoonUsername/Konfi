"""Zusatzbilder je Produkt ohne KI: Nahaufnahme aus der Druck-PDF und Größenvergleich."""
import glob, subprocess, tempfile, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).parent
KAT = HIER.parent / "katalog"
ZIEL = HIER / "bilder"
FONT = next(iter(glob.glob(str(HIER.parent / "**" / "Montserrat*.ttf"), recursive=True)), "DejaVuSans.ttf")

def pdfs():
    return sorted(KAT.glob("*_50x70.pdf")) + sorted((KAT / "konzepte").glob("*_50x70.pdf"))

def nah(pdf, ziel):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", str(pdf), f"{t}/s"], check=True)
        im = Image.open(f"{t}/s.png").convert("RGB")
        b = int(im.width * .46); h = int(b * 4 / 3)
        x = (im.width - b) // 2; y = max(0, int(im.height * .40) - h // 2)
        im.crop((x, y, x + b, y + h)).resize((1200, 1600), Image.LANCZOS).save(ziel, quality=86)

def groessen(vorschau, ziel):
    v = Image.open(vorschau).convert("RGB")
    im = Image.new("RGB", (1200, 1600), (232, 230, 226)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 34); g = ImageFont.truetype(FONT, 46)
    d.text((600, 190), "Drei Größen im Vergleich", font=g, fill=(35, 35, 35), anchor="mm")
    cm = 6.6; x = (1200 - int(150 * cm) - 80) // 2; unten = 1150
    for b, h in ((30, 40), (50, 70), (70, 100)):
        w, hh = int(b * cm), int(h * cm)
        d.rectangle([x + 8, unten - hh + 10, x + w + 8, unten + 10], fill=(208, 205, 200))
        im.paste(v.resize((w, hh), Image.LANCZOS), (x, unten - hh))
        d.text((x + w // 2, unten + 70), f"{b} × {h} cm", font=f, fill=(35, 35, 35), anchor="mm")
        x += w + 40
    d.text((600, 1420), "Maßstabsgetreu · Lieferung ohne Rahmen", font=f, fill=(110, 110, 110), anchor="mm")
    im.save(ziel, quality=88)

for p in pdfs():
    name = p.stem.replace("_rahmen", "").replace("_50x70", "")
    nah(p, ZIEL / f"{name}_nah.jpg")
    groessen(p.with_name(p.stem + "_vorschau.jpg"), ZIEL / f"{name}_groessen.jpg")
print(len(list(ZIEL.glob("*.jpg"))))
