"""Gemeinsames für die drei Konzept-Poster: Kartendaten, Zeichenfläche, Ausgabe.
Gezeichnet wird auf einer 500 Einheiten breiten Fläche; die Höhe folgt aus dem Format."""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import cairocffi as cairo  # noqa: E402
from PIL import Image  # noqa: E402

import daten as D  # noqa: E402
import lokal  # noqa: E402
import render as R  # noqa: E402

PBF = os.environ.get("OSM_PBF_DIR", os.path.join(HIER, "..", ".cache", "pbf"))
ZIEL = os.path.join(HIER, "..", "..", "katalog", "konzepte")
FORMATE = {"30x40": (300, 400), "50x70": (500, 700), "70x100": (700, 1000)}
MAJ = {"primary", "secondary", "trunk"}
MID = {"tertiary"}
MIN = {"residential", "living_street", "unclassified", "pedestrian"}


def farbe(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def laden(stadtdatei, punkte, radius):
    """punkte: {name: (lat, lon)}. Liefert {name: (daten, roh, projektion)} mit Metern um den Punkt."""
    boxen, proj = {}, {}
    for n, (lat, lon) in punkte.items():
        p = D.Proj(lat, lon)
        (lw, ls), (le, ln) = p.inv(-radius, -radius * 1.4), p.inv(radius, radius * 1.4)
        boxen[n], proj[n] = (ls, lw, ln, le), p
    roh = lokal.auszug(os.path.join(PBF, stadtdatei + ".osm.pbf"), boxen)
    return {n: (D.verarbeiten(roh[n], proj[n]), roh[n], proj[n]) for n in punkte}


def text(c, s, x, y, fam, size, col, bold=False, track=0.0, maxw=460):
    R.setfont(c, fam, size, bold)
    w = R.tw(c, s, track)
    if w > maxw:
        R.setfont(c, fam, size * maxw / w, bold)
        track *= maxw / w
    c.set_source_rgb(*col)
    R.put(c, s, x, y, track)


def ausgeben(zeichne, name, fmt, vorschau=True):
    """zeichne(ctx, hoehe) malt das Poster. Schreibt Druck-PDF und Vorschau-JPG."""
    os.makedirs(ZIEL, exist_ok=True)
    wmm, hmm = FORMATE[fmt]
    hv = 500 * hmm / wmm
    basis = os.path.join(ZIEL, f"{name}_{fmt}")
    pt = 72 / 25.4
    rand = R.BESCHNITT
    pdf = cairo.PDFSurface(basis + ".pdf", (wmm + 2 * rand) * pt, (hmm + 2 * rand) * pt)
    c = cairo.Context(pdf)
    c.translate(rand * pt, rand * pt)
    c.scale(wmm * pt / 500, wmm * pt / 500)
    zeichne(c, hv)
    pdf.finish()
    if vorschau:
        img = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1000, round(2 * hv))
        c = cairo.Context(img)
        c.scale(2, 2)
        zeichne(c, hv)
        img.write_to_png(basis + ".png")
        Image.open(basis + ".png").convert("RGB").save(basis + "_vorschau.jpg", quality=92)
        os.remove(basis + ".png")
    return basis
