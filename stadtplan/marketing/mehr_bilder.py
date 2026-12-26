#!/usr/bin/env python3
"""Weitere Pin-Bilder: Beispiel-Adressposter aus jedem Viertel (vier Farben, als Karte und in vier Szenen)
und je Produkt eine Karte pro Anlass. Schreibt shop/pins/mehr/ und pins_mehr.json."""
import json
import subprocess
import sys
import tempfile
from argparse import Namespace
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent
sys.path[:0] = [str(HIER), str(ROOT / "shop"), str(ROOT / "generator")]
import neu_bilder  # noqa: E402
import szenenfoto  # noqa: E402
import zuhause as Z  # noqa: E402
HOLEN = Z.karte.D.holen  # Original merken: konzepte/neu.py stellt auf oertliche Pakete um
from neu_pins import ANLAESSE  # noqa: E402

ZIEL = ROOT / "shop" / "pins" / "mehr"
NAMEN = ["Lena & Tim", "Familie Yilmaz", "Sara & Paul", "Mia, Ben & Noah", "Julia & Deniz"]
F = ROOT / "generator" / "fonts"
GROSS = ImageFont.truetype(str(F / "cormorant-garamond-600-normal.ttf"), 78)
KLEIN = ImageFont.truetype(str(F / "jost-400-normal.ttf"), 38)


def karte(bild, kopf, unter, ziel):
    g = Image.new("RGB", (1000, 1500), (233, 231, 226))
    d = ImageDraw.Draw(g)
    p = Image.open(bild).convert("RGB")
    s = min(820 / p.width, 1100 / p.height)
    p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
    g.paste(p, ((1000 - p.width) // 2, 260 + (1100 - p.height) // 2))
    d.text((500, 110), kopf, font=GROSS, fill=(30, 26, 24), anchor="mm")
    d.text((500, 200), unter, font=KLEIN, fill=(80, 72, 66), anchor="mm")
    d.text((500, 1430), "ab 34 € · mellivo.de", font=KLEIN, fill=(30, 26, 24), anchor="mm")
    g.save(ziel, quality=80)


def stempel(datei):
    """Logo aufs Bild: auf Karten (1000x1500) unten links, auf Szenenfotos oben links auf hellem Feld."""
    im = Image.open(datei).convert("RGB")
    logo = Image.open(ROOT / "shop" / "mellivo-logo-blau.png").convert("RGBA")
    logo = logo.resize((190, round(190 * logo.height / logo.width)), Image.LANCZOS)
    if im.height == 1500:
        ImageDraw.Draw(im).rectangle((28, 1406, 224, 1454), fill=(233, 231, 226))
        im.paste(logo, (30, 1430 - logo.height // 2), logo)
    else:
        ImageDraw.Draw(im, "RGBA").rounded_rectangle((28, 28, 252, 52 + logo.height), radius=16, fill=(255, 255, 255, 230))
        im.paste(logo, (45, 40), logo)
    im.save(datei, quality=80)


def viertel():
    kat = json.load(open(ROOT / "katalog" / "katalog.json"))
    alte = [(m["titel"], k.split("|")[0].split(", ")[-1], ROOT / "katalog" / m["dateien"]["vorschau"],
             m["dateien"]["vorschau"].split("_")) for k, m in kat.items() if k.endswith("|50x70")]
    for v, stadt, bild, teile in alte:
        slug, st = teile[0], teile[1]
        sslug = slug.replace("sudvorstadt", "suedvorstadt")
        yield v, stadt, [(f"stadtplan-poster-{slug}-{st}", "Stadtplan-Poster", bild),
                         (f"schriftkarte-{slug}-{st}", "Schriftkarte", ROOT / "katalog" / "konzepte" / f"schrift_{sslug}_50x70_vorschau.jpg")]
    je = {}
    for h, art, v, stadt, bild, _ in neu_bilder.posten():
        je.setdefault((v, stadt), []).append((h, "Stadtplan-Poster" if art == "stadtplan" else "Schriftkarte", bild))
    for (v, stadt), produkte in je.items():
        yield v, stadt, produkte


def adressposter(v, stadt, i, farbe, tmp):
    """Beispielposter um die Mitte des Viertels, mit erfundenen Namen."""
    t = Z.karte.D._nominatim(f"{v}, {stadt}")[0]
    a = Namespace(lat=float(t["lat"]), lon=float(t["lon"]), radius=450, titel="Zuhause",
                  namen=NAMEN[i % len(NAMEN)], zeile=f"{v}  ·  {stadt}")
    d, _, _ = Z.daten_holen(a.lat, a.lon, a.radius)
    pdf = f"{tmp}/{i}_{farbe}.pdf"
    Z.poster(d, a, farbe, pdf)
    subprocess.run(["pdftoppm", "-jpeg", "-r", "70", "-singlefile", pdf, pdf[:-4]], check=True)
    return pdf[:-4] + ".jpg"


if __name__ == "__main__":
    ZIEL.mkdir(parents=True, exist_ok=True)
    zuhause, produkte = [], []
    alle = list(viertel())
    Z.karte.D.holen = HOLEN

    def pin(liste, datei, ort, handle, titel, text):
        liste.append({"datei": str(datei.relative_to(ROOT)), "ort": ort, "handle": handle, "titel": titel, "text": text})

    with tempfile.TemporaryDirectory() as tmp:
        for i, (v, stadt, _) in enumerate(alle):
            for farbe in Z.STILE:
                try:
                    bild = adressposter(v, stadt, i, farbe, tmp)
                except Exception as e:  # ein Ort ohne Daten soll die anderen nicht aufhalten
                    print("ausgelassen:", v, farbe, e)
                    continue
                stamm = f"z-{i:02d}-{farbe}"
                text = "Beispiel für das Adress-Poster: deine Adresse, deine Namen, dein Datum. Ab 34 €, versandkostenfrei in Deutschland."
                kopf, unter = ANLAESSE[(i + len(zuhause)) % 4][1:]
                karte(bild, kopf, unter, ZIEL / f"{stamm}.jpg")
                pin(zuhause, ZIEL / f"{stamm}.jpg", "mit deiner Adresse", "zuhause-poster", f"{kopf}: deine Adresse als Poster, Beispiel {v}", text)
                for n, szene in enumerate(szenenfoto.NAMEN):
                    z = ZIEL / f"{stamm}_{szene}.jpg"
                    szenenfoto.setze(bild, n).resize((1000, 1250), Image.LANCZOS).save(z, quality=78)
                    pin(zuhause, z, "mit deiner Adresse", "zuhause-poster", f"Dein Zuhause als Poster, Beispiel {v}", text)
            print("fertig:", v, flush=True)
    for v, stadt, liste in alle:
        for h, was, bild in liste:
            for kurz, kopf, _ in ANLAESSE:
                z = ZIEL / f"{h}_{kurz}.jpg"
                unter = f"{was} {v}, {stadt}"
                karte(bild, kopf, unter, z)
                pin(produkte, z, f"{v}, {stadt}", h, f"{kopf}: {v}", f"{unter}: {kopf}. Poster ohne Rahmen, ab 34 €.")
    # Motive mischen, damit nicht fuenfmal dasselbe Poster hintereinander kommt
    zuhause.sort(key=lambda p: (p["datei"].count("_"), p["datei"].rsplit("_", 1)[-1], p["datei"]))
    aus = []
    while zuhause or produkte:
        aus += zuhause[:5] + produkte[:2]
        zuhause, produkte = zuhause[5:], produkte[2:]
    for pin_ in aus:
        stempel(ROOT / pin_["datei"])
    (HIER / "pins_mehr.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1))
    print(len(aus), "weitere Pins")
