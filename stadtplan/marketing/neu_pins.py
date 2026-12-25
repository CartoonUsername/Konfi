#!/usr/bin/env python3
"""Baut die Pin-Bilder und pins_extra.json: Adress-Poster nach Anlässen und jedes Viertel in sechs Ansichten."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent
sys.path[:0] = [str(ROOT / "shop"), str(ROOT / "generator")]
import neu_bilder  # noqa: E402
import szenenfoto  # noqa: E402

PINS = ROOT / "shop" / "pins"
FARBEN = ("weiss", "salbei", "schwarz", "haeuser")
ANLAESSE = [("einzug", "Geschenk zum Einzug", "Eure neue Adresse als Poster"),
            ("hochzeit", "Geschenk zur Hochzeit", "Der Ort, an dem alles anfing"),
            ("valentin", "Zum Valentinstag", "Mit Herz auf eurem Haus"),
            ("jahrestag", "Zum Jahrestag", "Euer Ort, eure Namen, euer Datum")]


def zuhause():
    """Vier Farben mal vier Anlässe, je ein eigenes Bild mit Überschrift."""
    f = ROOT / "generator" / "fonts"
    h = ImageFont.truetype(str(f / "cormorant-garamond-600-normal.ttf"), 82)
    k = ImageFont.truetype(str(f / "jost-400-normal.ttf"), 40)
    aus = []
    for farbe in FARBEN:
        for kurz, kopf, unter in ANLAESSE:
            g = Image.new("RGB", (1000, 1500), (233, 231, 226))
            d = ImageDraw.Draw(g)
            p = Image.open(ROOT / f"shop/zuhause/zuhause-poster-{farbe}.jpg").convert("RGB")
            s = min(820 / p.width, 1100 / p.height)
            p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
            g.paste(p, ((1000 - p.width) // 2, 260 + (1100 - p.height) // 2))
            d.text((500, 110), kopf, font=h, fill=(30, 26, 24), anchor="mm")
            d.text((500, 200), unter, font=k, fill=(80, 72, 66), anchor="mm")
            d.text((500, 1430), "ab 34 € · mellivo.de", font=k, fill=(30, 26, 24), anchor="mm")
            ziel = PINS / f"zuhause-{farbe}-{kurz}.jpg"
            g.save(ziel, quality=86)
            aus.append({"datei": str(ziel.relative_to(ROOT)), "ort": "mit deiner Adresse", "handle": "zuhause-poster",
                        "titel": f"{kopf}: {unter}",
                        "text": f"{kopf}: Poster mit eurer Adresse, euren Namen und Datum. Ab 34 €, versandkostenfrei in Deutschland."})
    return aus


def alte():
    """(handle, art, viertel, stadt, {ansicht: Bild}) der ersten fünf Städte; Szenenfotos werden hier erzeugt."""
    kat = json.load(open(ROOT / "katalog" / "katalog.json"))
    for key, m in kat.items():
        ort, fmt = key.split("|")
        if fmt != "50x70":
            continue
        stadt = ort.split(", ")[-1]
        viertel = m["titel"]
        v = m["dateien"]["vorschau"]
        stamm = v.split("_rahmen")[0]                       # ehrenfeld_koln_papier
        slug, ascii_stadt = v.split("_")[0], v.split("_")[1]
        sslug = slug.replace("sudvorstadt", "suedvorstadt")
        for art, pre, quelle, name in (("stadtplan", "stadtplan-poster-", ROOT / "katalog" / v, stamm),
                                       ("schrift", "schriftkarte-",
                                        ROOT / "katalog" / "konzepte" / f"schrift_{sslug}_50x70_vorschau.jpg", f"schrift_{sslug}")):
            h = f"{pre}{slug}-{ascii_stadt}"
            bilder = {}
            for i, ansicht in enumerate(szenenfoto.NAMEN):
                ziel = PINS / f"{h}_{ansicht}.jpg"
                szenenfoto.setze(str(quelle), i).resize((1000, 1250), Image.LANCZOS).save(ziel, quality=84)
                bilder[ansicht] = ziel
            bilder["titel"] = ROOT / "shop" / "titel" / f"{name}_titel.jpg"
            bilder["nah"] = ROOT / "shop" / "bilder" / f"{name}_nah.jpg"
            yield h, art, viertel, stadt, bilder


def liste():
    viertel = list(alte())
    for h, art, v, stadt, *_ in neu_bilder.posten():
        viertel.append((h, art, v, stadt, {a: ROOT / "shop" / "neu" / f"{h}_{a}.jpg"
                                             for a in (*szenenfoto.NAMEN, "titel", "nah")}))
    titel = {"wand": "Für alle, die {v} lieben", "titel": "Dein Viertel als Poster: {v}",
             "haende": "Geschenkidee für Leute aus {v}", "einzug": "Neu in {v}? Das passt an die Wand",
             "nah": "{v}: jede Straße beim Namen", "tisch": "Ein Stück {s} für dein Zuhause"}
    aus = []
    for ansicht in ("wand", "titel", "haende", "einzug", "nah", "tisch"):
        for h, art, v, stadt, bilder in viertel:
            if not bilder[ansicht].exists():
                print("fehlt:", bilder[ansicht].name)
                continue
            was = "Stadtplan-Poster" if art == "stadtplan" else "Schriftkarte"
            kopf = titel[ansicht].format(v=v, s=stadt)
            if ansicht == "nah" and art != "stadtplan":
                kopf = f"{v}: nur aus Straßennamen"
            aus.append({"datei": str(bilder[ansicht].relative_to(ROOT)), "ort": f"{v}, {stadt}", "handle": h, "titel": kopf,
                        "text": f"{was} {v} in {stadt}: eine Geschenkidee zum Einzug, Abschied oder Geburtstag. Poster ohne Rahmen."})
    z = zuhause()
    for i, pin in enumerate(z):       # alle zehn Pins einmal das Adress-Poster
        aus.insert(i * 10, pin)
    return aus


if __name__ == "__main__":
    PINS.mkdir(exist_ok=True)
    daten = liste()
    (HIER / "pins_extra.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1))
    print(len(daten), "Pins")
