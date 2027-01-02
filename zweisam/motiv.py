"""Gemeinsames Motiv: Brustdruck (Paar oder Pfote) und schematischer Hoodie."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parent.parent / "stadtplan" / "generator" / "fonts"
WEIN, DUNKEL, CREME = (122, 46, 58), (43, 35, 32), (247, 241, 232)


def schrift(art, gr):
    name = {"gross": "cormorant-garamond-600-normal.ttf", "klein": "jost-400-normal.ttf"}[art]
    return ImageFont.truetype(str(FONTS / name), max(1, int(gr)))


def _passend(d, text, art, gr, breite):
    while gr > 10 and d.textlength(text, font=schrift(art, gr)) > breite:
        gr -= 2
    return schrift(art, gr)


def druck(breite, farbe, datum=None, ort="", koord="", tier=None):
    """Transparentes Druckmotiv, Seitenverhältnis 5:6."""
    b = Image.new("RGBA", (breite, breite * 6 // 5))
    d = ImageDraw.Draw(b)
    m, e = breite / 2, breite / 100
    f = farbe + (255,)
    if tier:
        d.ellipse([m - 19 * e, 38 * e, m + 19 * e, 68 * e], fill=f)
        for x, y in ((-27, 27), (-10, 13), (10, 13), (27, 27)):
            d.ellipse([m + (x - 8) * e, (y - 9) * e, m + (x + 8) * e, (y + 9) * e], fill=f)
        d.text((m, 86 * e), tier, font=_passend(d, tier, "gross", 19 * e, 92 * e), fill=f, anchor="mm")
        return b
    d.text((m, 25 * e), datum, font=_passend(d, datum, "gross", 23 * e, 96 * e), fill=f, anchor="mm")
    d.line([(m - 20 * e, 43 * e), (m + 20 * e, 43 * e)], fill=f, width=max(2, int(.6 * e)))
    d.text((m, 55 * e), ort, font=_passend(d, ort, "klein", 10 * e, 96 * e), fill=f, anchor="mm")
    if koord:
        d.text((m, 69 * e), koord, font=_passend(d, koord, "klein", 7 * e, 96 * e), fill=f, anchor="mm")
    return b


def hoodie(breite, stoff, **motiv):
    k = breite * 2 / 200
    b = Image.new("RGBA", (breite * 2, int(230 * k)))
    d = ImageDraw.Draw(b)
    p = lambda pts: [(x * k, y * k) for x, y in pts]
    dunkel = tuple(int(c * .72) for c in stoff)
    d.polygon(p([(68, 30), (84, 16), (100, 12), (116, 16), (132, 30), (160, 42), (174, 52), (180, 70), (198, 160),
                 (170, 168), (154, 100), (154, 218), (100, 224), (46, 218), (46, 100), (30, 168), (2, 160), (20, 70),
                 (26, 52), (40, 42)]), fill=stoff)
    d.chord(p([(72, 2), (128, 60)]), 0, 180, fill=dunkel)
    d.polygon(p([(72, 31), (84, 22), (100, 18), (116, 22), (128, 31)]), fill=dunkel)
    for x in (88, 112):
        d.line(p([(x, 55), (x, 82)]), fill=CREME, width=int(1.4 * k))
    d.line(p([(66, 198), (76, 164), (124, 164), (134, 198), (66, 198)]), fill=dunkel, width=int(1.4 * k))
    m = druck(int(84 * k), CREME, **motiv)
    b.alpha_composite(m, (int(58 * k), int(80 * k)))
    return b.resize((breite, b.height // 2), Image.LANCZOS)
