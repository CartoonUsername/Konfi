"""Baut Videos (1080x1920), Bild-Pins (1000x1500) und die Pinterest-CSV.

Aufruf aus stadtplan/:  python3 marketing/pins.py --start 2026-12-28 --domain https://shop.example
Die CSV wird bei jedem Lauf neu geschrieben, Medien nur, wenn sie fehlen.
"""
import argparse, csv, datetime as dt, json, subprocess, tempfile, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

HIER = Path(__file__).resolve().parent
SP = HIER.parent
MEDIEN = HIER / "medien"
FOTOS = HIER / ".fotos"
FONTS = Path.home() / ".fonts"
CDN = "https://cdn.shopify.com/s/files/1/1036/8486/6377/files/"
PAPIER, TINTE, GOLD = (244, 239, 230), (30, 34, 40), (166, 128, 60)

def font(name, groesse):
    return ImageFont.truetype(str(FONTS / name), groesse)

def foto(name):
    ziel = FOTOS / name
    if not ziel.exists():
        FOTOS.mkdir(exist_ok=True)
        urllib.request.urlretrieve(CDN + name, ziel)
    return Image.open(ziel).convert("RGB")

def text(d, b, y, s, f, farbe=TINTE):
    """Zentrierter Text mit Umbruch, gibt die neue y-Position zurueck."""
    zeilen, z = [], ""
    for wort in s.split():
        probe = (z + " " + wort).strip()
        if d.textlength(probe, font=f) > b - 120 and z:
            zeilen.append(z); z = wort
        else:
            z = probe
    for z in zeilen + [z]:
        d.text((b / 2, y), z, font=f, fill=farbe, anchor="ma")
        y += f.size * 1.18
    return y

def karte(gross, bild, kopf, fuss, klein, fuellend):
    """Eine Tafel: Ueberschrift oben, Bild in der Mitte, Zeile unten."""
    b, h = gross
    c = Image.new("RGB", gross, PAPIER)
    d = ImageDraw.Draw(c)
    rand = 190 if h > 1600 else 40   # oben Platz fuer die Bedienleiste der Video-Apps
    y = text(d, b, rand, kopf, font("cormorant-garamond-600-normal.ttf", 82))
    unten = h - (400 if h > 1600 else 180)
    platz = (b - 100, int(unten - y - 40))
    im = ImageOps.fit(bild, platz, Image.LANCZOS) if fuellend else ImageOps.contain(bild, platz, Image.LANCZOS)
    c.paste(im, ((b - im.width) // 2, int(y + 20 + (platz[1] - im.height) // 2)))
    y = text(d, b, unten + 10, fuss, font("montserrat-700-normal.ttf", 34), GOLD)
    text(d, b, y + 6, klein, font("montserrat-400-normal.ttf", 24))
    return c

def video(ziel, tafeln, dauer=2.6):
    if ziel.exists():
        return
    with tempfile.TemporaryDirectory() as t:
        ein, filt = [], []
        n = int(dauer * 30)
        for i, c in enumerate(tafeln):
            p = Path(t) / f"{i}.png"; c.save(p)
            ein += ["-i", str(p)]
            # langsamer Zoom; vorher vergroessern, sonst zittert zoompan
            filt.append(f"[{i}]scale=2160:3840,zoompan=z='1+0.04*on/{n}':x='iw/2-(iw/zoom/2)':"
                        f"y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=30,setsar=1[v{i}]")
        filt.append("".join(f"[v{i}]" for i in range(len(tafeln))) + f"concat=n={len(tafeln)}:v=1[out]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ein, "-filter_complex", ";".join(filt),
                        "-map", "[out]", "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", str(ziel)], check=True)

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--start", default="2026-12-28")
    a.add_argument("--domain", default="https://mellivo.de")
    a.add_argument("--ref", default="claude/polsia-anfrage-wbpscs", help="Git-Stand, aus dem Pinterest die Dateien laedt")
    o = a.parse_args()
    basis = f"https://raw.githubusercontent.com/CartoonUsername/Konfi/{o.ref}/stadtplan/marketing/medien/"
    produkte = [p for p in json.loads((HIER / "produkte.json").read_text()) if not p["name"].endswith("_muster")]
    MEDIEN.mkdir(exist_ok=True)
    zeilen = []
    for tag, p in enumerate(produkte):
        k, ort = p["name"], p["ort"]
        flach = Image.open(SP / p["vorschau"]).convert("RGB")
        nah = Image.open(SP / "shop/bilder" / f"{k}_nah.jpg").convert("RGB")
        raum1, raum2 = foto(p["foto1"]), foto(p["foto2"])
        ki = "KI-generiertes Raumbild · Rahmen nicht enthalten"
        muster = "Abbildung der Druckdatei · Lieferung ohne Rahmen"
        hoch = (1080, 1920)
        v = MEDIEN / f"{k}_video.mp4"
        video(v, [karte(hoch, nah, p["frage"], ort, "Ausschnitt aus der Druckdatei", True),
                  karte(hoch, flach, p["idee"], ort, muster, False),
                  karte(hoch, raum1, "So sieht es an der Wand aus", ort, ki, True),
                  karte(hoch, flach, "Jetzt bei Mellivo", "Link am Pin", muster, False)])
        pin1 = MEDIEN / f"{k}_raum.jpg"
        pin2 = MEDIEN / f"{k}_druck.jpg"
        if not pin1.exists():
            karte((1000, 1500), raum2, p["kopf"], ort, ki, True).save(pin1, quality=88)
        if not pin2.exists():
            karte((1000, 1500), flach, p["idee"], ort, muster, False).save(pin2, quality=90)
        datum = dt.date.fromisoformat(o.start) + dt.timedelta(days=tag)
        link = f"{o.domain}/products/{p['handle']}"
        # Uhrzeiten in UTC, entspricht 12:10, 18:10 und 20:40 Uhr im deutschen Winter
        for datei, zeit, titel in ((v, "11:10:00", p["frage"]), (pin1, "17:10:00", p["kopf"]), (pin2, "19:40:00", p["idee"])):
            zeilen.append({"Title": f"{titel} | {ort}"[:100], "Media URL": basis + datei.name,
                           "Pinterest board": "Mellivo", "Thumbnail": "0:01" if datei == v else "",
                           "Description": p["text"][:500], "Link": link,
                           "Publish date": f"{datum}T{zeit}", "Keywords": p["keywords"]})
    with open(HIER / "pinterest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0])); w.writeheader(); w.writerows(zeilen)
    print(len(zeilen), "Zeilen,", len(produkte), "Videos")

if __name__ == "__main__":
    main()
