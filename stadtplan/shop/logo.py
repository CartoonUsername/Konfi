"""Zeichnet das Mellivo-Logo: eine Strassenkachel, deren Hauptstrasse ein M bildet."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
ROT, CREME, TINTE = (35, 70, 200, 255), (255, 255, 255, 255), (17, 20, 24, 255)
S = 4  # vierfach zeichnen und verkleinern, damit die Kanten glatt werden

def kachel(n):
    g = n * S
    im = Image.new("RGBA", (g, g), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, g - 1, g - 1), radius=g * .2, fill=ROT)
    def p(*punkte):
        return [(x * g / 100, y * g / 100) for x, y in punkte]
    for linie in (((-5, 40), (105, 26)), ((-5, 91), (105, 68))):   # Nebenstrassen
        d.line(p(*linie), fill=CREME[:3] + (255,), width=int(g * .025))
    m = p((22, 80), (27, 23), (50, 56), (73, 19), (80, 76))
    d.line(m, fill=CREME, width=int(g * .095), joint="curve")
    for x, y in (m[0], m[-1]):
        r = g * .0475
        d.ellipse((x - r, y - r, x + r, y + r), fill=CREME)
    maske = Image.new("L", (g, g), 0)
    ImageDraw.Draw(maske).rounded_rectangle((0, 0, g - 1, g - 1), radius=g * .2, fill=255)
    im.putalpha(maske)
    return im.resize((n, n), Image.LANCZOS)

def schriftzug(farbe):
    f = ImageFont.truetype(str(Path.home() / ".fonts/cormorant-garamond-600-normal.ttf"), 190)
    links, oben, rechts, unten = f.getbbox("Mellivo")
    im = Image.new("RGBA", (170 + 44 + rechts - links + 4, 170), (0, 0, 0, 0))
    im.alpha_composite(kachel(170), (0, 0))
    ImageDraw.Draw(im).text((214 - links, (170 - (unten - oben)) / 2 - oben), "Mellivo", font=f, fill=farbe)
    return im

if __name__ == "__main__":
    schriftzug(TINTE).save(HIER / "mellivo-logo-blau.png")
    schriftzug(CREME).save(HIER / "mellivo-logo-weiss.png")
    kachel(512).save(HIER / "mellivo-favicon-blau.png")
