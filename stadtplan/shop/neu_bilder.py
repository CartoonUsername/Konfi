#!/usr/bin/env python3
"""Acht Produktbilder je neuem Poster nach shop/neu/<handle>_<art>.jpg."""
import json
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
KAT = HIER.parent / "katalog" / "neu"
ZIEL = HIER / "neu"
sys.path[:0] = [str(HIER), str(HIER.parent / "generator")]
import kartenbild  # noqa: E402
import szenenfoto  # noqa: E402

# bilder.py führt beim Import seine Stapelschleife aus, darum nur die Funktionen übernehmen
_quelle = (HIER / "bilder.py").read_text().split("\nfor p in pdfs():")[0]
B = {"__file__": str(HIER / "bilder.py")}
exec(_quelle, B)


def handle(s):
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), (" ", "-")):
        s = s.lower().replace(a, b)
    return re.sub(r"[^a-z0-9-]", "", s)


def posten():
    """(handle, art, viertel, stadt, vorschau, pdf) je neuem Produkt."""
    sys.path.insert(0, str(HIER.parent / "generator" / "konzepte"))
    import neu  # noqa: E402
    for ort, stil in neu.K.VIERTEL:
        viertel, stadt = ort.split(", ")
        m = json.load(open(KAT / "katalog.json"))[f"{ort}|50x70"]
        v = KAT / m["dateien"]["vorschau"]
        h = f"{handle(viertel)}-{handle(stadt)}"
        yield "stadtplan-poster-" + h, "stadtplan", viertel, stadt, v, Path(str(v).replace("_vorschau.jpg", ".pdf"))
        s = neu.bauen.slug(viertel)
        yield "schriftkarte-" + h, "schrift", viertel, stadt, KAT / f"schrift_{s}_50x70_vorschau.jpg", KAT / f"schrift_{s}_50x70.pdf"


if __name__ == "__main__":
    ZIEL.mkdir(exist_ok=True)
    kartenbild.ZIEL = ZIEL
    for h, art, viertel, stadt, v, pdf in posten():
        for i, name in enumerate(szenenfoto.NAMEN):
            szenenfoto.setze(str(v), i).save(ZIEL / f"{h}_{name}.jpg", quality=86)
        kartenbild.poster = lambda n, breite, pdf=pdf: _poster(pdf, breite)

        def _poster(p, breite):
            import subprocess
            import tempfile
            from PIL import Image
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", str(p), f"{t}/s"], check=True)
                im = Image.open(f"{t}/s.png").convert("RGB")
            return im.resize((breite, round(breite * im.height / im.width)), Image.LANCZOS)

        kartenbild.titel(h)
        B["nah"](pdf, ZIEL / f"{h}_nah.jpg")
        B["groessen"](v, ZIEL / f"{h}_groessen.jpg")
        print(h, flush=True)
