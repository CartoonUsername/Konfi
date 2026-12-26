#!/usr/bin/env python3
"""Hochformat-Videos (1080x1920, 9 s, Musik mit Takt): Karte zoomt zur Strasse, dann zwei echte Raumclips
(medien/live/, leerer Rahmen) mit dem Poster darauf. Aufruf: python3 marketing/videos.py ZIELORDNER [nummer ...]"""
import subprocess
import sys
import tempfile
import time
import wave
from argparse import Namespace
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image
from shapely.geometry import Point

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent
sys.path[:0] = [str(HIER), str(ROOT / "generator"), str(ROOT / "shop")]
import mehr_bilder as M  # noqa: E402
Z, R = M.Z, M.Z.render

B, H, FPS, DAUER = 1080, 1920, 30, 9.0
HAKEN = ["Findest du deine Straße?", "Kennst du diese Straße?", "Ist das deine Straße?",
         "Welche Straße ist das?", "Rate mit: welche Stadt?"]
# Leere Flaeche im Rahmen je Clip (links, oben, rechts, unten) in Clip-Pixeln
CLIP_HOEHE = 1664  # Hoehe, auf die sich die Rahmen-Koordinaten beziehen
CLIPS = {"wand": (365, 349, 882, 1040), "einzug": (357, 326, 880, 1047)}
MEHR = [("Lindenthal", "Köln"), ("Sülz", "Köln"), ("Deutz", "Köln"), ("Friedrichshain", "Berlin"),
        ("Neukölln", "Berlin"), ("Charlottenburg", "Berlin"), ("Schöneberg", "Berlin"), ("Altona-Altstadt", "Hamburg"),
        ("Ottensen", "Hamburg"), ("Sternschanze", "Hamburg"), ("Maxvorstadt", "München"), ("Sendling", "München"),
        ("Giesing", "München"), ("Connewitz", "Leipzig"), ("Gohlis", "Leipzig"), ("Nordend", "Frankfurt am Main"),
        ("Bockenheim", "Frankfurt am Main"), ("Heslach", "Stuttgart"), ("Bilk", "Düsseldorf"), ("Oberkassel", "Düsseldorf"),
        ("Loschwitz", "Dresden"), ("Südstadt", "Hannover"), ("Kreuzviertel", "Münster"), ("Südstadt", "Bonn"),
        ("Neustadt", "Mainz"), ("Weststadt", "Heidelberg"), ("Wiehre", "Freiburg"), ("Gostenhof", "Nürnberg"),
        ("Ostertor", "Bremen"), ("Rüttenscheid", "Essen"), ("Kreuzviertel", "Dortmund"), ("Südstadt", "Karlsruhe"),
        ("Jungbusch", "Mannheim"), ("Paulusviertel", "Halle (Saale)"), ("Südviertel", "Jena"),
        ("Andreasvorstadt", "Erfurt"), ("Kröpeliner-Tor-Vorstadt", "Rostock"), ("Pontviertel", "Aachen"),
        ("Gaarden", "Kiel"), ("Lehel", "München")]
NACHT, CREME, GOLD, ROT = (.055, .075, .11), (.96, .94, .89), (.93, .72, .42), (.90, .22, .24)


# fast verlustfreie Vorlage in den Farben von HD-Video (BT.709); die Endfassung macht cover.py
MASTER = ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "12",
          "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
          "-c:a", "aac", "-b:a", "256k"]


def weich(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def flaeche(pil):
    a = np.array(pil.convert("RGBA"))[:, :, [2, 1, 0, 3]].copy()
    s = cairo.ImageSurface.create_for_data(memoryview(a).cast("B"), cairo.FORMAT_ARGB32, pil.width, pil.height)
    s._halten = a
    return s


def text(c, t, y, size, farbe, font="Cormorant Garamond", fett=True, alpha=1.0, feld=None):
    """Zentrierte Zeile; feld=Farbe legt eine abgerundete Flaeche dahinter."""
    R.setfont(c, font, size, fett)
    while R.tw(c, t, 0) > B - 150:
        size *= .95
        R.setfont(c, font, size, fett)
    if feld:
        w, h = R.tw(c, t, 0) + 70, size * 1.5
        x, o, r = (B - w) / 2, y - size * 1.05, h / 2
        c.new_sub_path()
        c.arc(x + w - r, o + r, r, -np.pi / 2, np.pi / 2)
        c.arc(x + r, o + r, r, np.pi / 2, 3 * np.pi / 2)
        c.close_path()
        c.set_source_rgba(*feld, .94 * alpha)
        c.fill()
    c.set_source_rgba(*farbe, alpha)
    R.put(c, t, B / 2, y, 0)


def dichte_mitte(lat, lon):
    """Verschiebt den Kartenmittelpunkt dorthin, wo im Umkreis die meisten Strassen liegen (kein Park, kein Gleisfeld)."""
    d, _, _ = Z.daten_holen(lat, lon, 900)
    linien = [r["line"] for r in d.roads if r["name"]]
    punkte = [Point(x, y) for x in range(-450, 451, 150) for y in range(-450, 451, 150)]
    best = max(punkte, key=lambda p: sum(l.intersection(p.buffer(300)).length for l in linien) - .5 * p.distance(Point(0, 0)))
    return lat + best.y / 111320, lon + best.x / (111320 * np.cos(np.radians(lat)))


def strasse_waehlen(roads):
    """Die am besten sichtbare benannte Strasse nahe der Mitte und ihr Punkt, der der Mitte am naechsten ist."""
    mitte = Point(0, 0)
    umkreis = mitte.buffer(220)
    laenge, teile = {}, {}
    for r in roads:
        if r["name"] and r["hw"] not in ("footway", "path", "service", "cycleway", "steps"):
            laenge[r["name"]] = laenge.get(r["name"], 0) + r["line"].intersection(umkreis).length
            teile.setdefault(r["name"], []).append(r["line"])
    name = max(laenge, key=laenge.get)
    linie = min(teile[name], key=lambda l: l.distance(mitte))
    return name, teile[name], linie.interpolate(linie.project(mitte))


def karte(c, d, teile, punkt, zoom, hervor):
    """Nachtkarte, zentriert auf punkt; hervor (0..1) laesst die gewaehlte Strasse rot aufleuchten."""
    c.set_source_rgb(*NACHT)
    c.paint()
    s = 2.35 * zoom

    def xy(p):
        return B / 2 + (p[0] - punkt.x) * s, H / 2 - (p[1] - punkt.y) * s

    def linie(pts):
        c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)

    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for flaechen, farbe in ((d.green, (.09, .16, .15)), (d.water, (.10, .25, .38))):
        c.set_source_rgb(*farbe)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for g in flaechen:
            for p in getattr(g, "geoms", [g]):
                if p.geom_type != "Polygon":
                    continue
                for ring in [p.exterior, *p.interiors]:
                    linie([xy(q) for q in ring.coords])
                    c.close_path()
                c.fill()
    for r in d.roads:
        gross = Z.BREITE.get(r["hw"], .6) >= 1.4
        breit = Z.BREITE.get(r["hw"], .6) * 2.6 * min(zoom, 1.7)
        pts = [xy(q) for q in r["line"].coords]
        for w, al in (((breit * 4, .16),) if gross else ()) + ((breit, 1.0),):
            c.set_source_rgba(*(GOLD if gross else CREME), al)
            c.set_line_width(w)
            linie(pts)
            c.stroke()
    if hervor > 0:
        for breite, al in ((60, .18), (30, .35), (14, 1.0)):
            c.set_source_rgba(*ROT, al * hervor)
            c.set_line_width(breite)
            for l in teile:
                linie([xy(q) for q in l.coords])
            c.stroke()


def clip_bilder(name, poster, tmp):
    """Alle Einzelbilder eines Raumclips, das Poster mit dem Licht des Clips in den Rahmen gesetzt, 9:16."""
    ziel = Path(tmp) / name
    ziel.mkdir()
    # gleich auf Endgroesse bringen, damit das Poster nur einmal skaliert wird und scharf bleibt
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(HIER / "medien" / "live" / f"{name}.mp4"),
                    "-vf", f"scale=-2:{H}:flags=lanczos", f"{ziel}/%03d.png"], check=True)
    l, o, r, u = (round(x * H / CLIP_HOEHE) for x in CLIPS[name])
    w, h = r - l, u - o
    blatt = Image.open(poster).convert("RGB")
    grund = blatt.getpixel((4, 4))
    f = min(w / blatt.width, h / blatt.height)
    klein = blatt.resize((round(blatt.width * f), round(blatt.height * f)), Image.LANCZOS)
    blatt = Image.new("RGB", (w, h), grund)
    blatt.paste(klein, ((w - klein.width) // 2, (h - klein.height) // 2))
    blatt = np.array(blatt).astype(np.float32)
    ref, bilder = None, []
    for datei in sorted(ziel.glob("*.png")):
        a = np.array(Image.open(datei).convert("RGB")).astype(np.float32)
        feld = a[o:u, l:r]
        if ref is None:
            ref = np.percentile(feld.reshape(-1, 3), 90, axis=0)
        a[o:u, l:r] = blatt * np.clip(feld / ref, 0, 1.0)
        breite = round(a.shape[0] * B / H)
        x = min(max((l + r) // 2 - breite // 2, 0), a.shape[1] - breite)
        bilder.append(flaeche(Image.fromarray(a[:, x:x + breite].astype(np.uint8))))
    return bilder


def clip_zeigen(c, bilder, t, zoom):
    c.save()
    c.translate(B / 2, H * .43)
    c.scale(zoom, zoom)
    c.translate(-B / 2, -H * .43)
    c.set_source_surface(bilder[min(max(0, int(t * FPS)), len(bilder) - 1)], 0, 0)
    c.get_source().set_filter(cairo.FILTER_BEST)
    c.paint()
    c.restore()


def verlauf(c, y0, y1, alpha):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, *NACHT, alpha)
    g.add_color_stop_rgba(1, *NACHT, 0)
    c.set_source(g)
    c.rectangle(0, min(y0, y1), B, abs(y1 - y0))
    c.fill()


def musik(ziel, nummer):
    """Selbst erzeugte, ruhige Zupfklaenge (keine fremden Rechte)."""
    sr = 44100
    ton = np.zeros(int(sr * DAUER))
    akkorde = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 67]]
    versatz = [0, 2, -2, 3, -4][nummer % 5]
    takt = .3125
    for k in range(int(DAUER / takt)):
        akk = akkorde[(k // 8) % 4]
        noten = [akk[[0, 1, 2, 3, 2, 1, 3, 2][k % 8]] + 12] + ([akk[0] - 12] if k % 8 == 0 else [])
        for note in noten:
            f = 440 * 2 ** ((note + versatz - 69) / 12)
            t = np.arange(int(sr * 1.4)) / sr
            welle = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.6 + h * 1.7)) / h ** 1.6 for h in (1, 2, 3, 4))
            welle *= np.minimum(1, t / .006)
            a = int(k * takt * sr)
            b = min(len(ton), a + len(welle))
            ton[a:b] += welle[:b - a]
    for k in range(int(DAUER / .5)):  # Takt: Bass-Schlag je Zaehlzeit, leises Klicken dazwischen
        t = np.arange(int(sr * .22)) / sr
        schlag = np.sin(2 * np.pi * (48 * t + 3 * (1 - np.exp(-t * 30)))) * np.exp(-t * 18) * 2.2
        kurz = int(sr * .05)
        zisch = np.random.default_rng(k).standard_normal(kurz) * np.exp(-np.arange(kurz) / sr * 90) * .25
        for start, welle in ((k * .5, schlag), (k * .5 + .25, zisch)):
            a = int(start * sr)
            b = min(len(ton), a + len(welle))
            ton[a:b] += welle[:b - a]
    ton *= np.minimum(1, np.linspace(0, DAUER, len(ton)) / .4) * np.minimum(1, np.linspace(DAUER, 0, len(ton)) / 1.0)
    ton = (ton / np.abs(ton).max() * .5 * 32767).astype(np.int16)
    with wave.open(ziel, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(ton.tobytes())


def video(i, v, stadt, farbe, ziel, tmp):
    t = Z.karte.D._nominatim(f"{v}, {stadt}")[0]
    a = Namespace(lat=float(t["lat"]), lon=float(t["lon"]), radius=450, titel="Zuhause",
                  namen=M.NAMEN[i % len(M.NAMEN)], zeile=stadt)
    a.lat, a.lon = dichte_mitte(a.lat, a.lon)
    d, _, _ = Z.daten_holen(a.lat, a.lon, a.radius)
    strasse, teile, punkt = strasse_waehlen(d.roads)
    a.zeile = f"{strasse}  ·  {stadt}"
    Z.poster(d, a, farbe, f"{tmp}/p.pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile", f"{tmp}/p.pdf", f"{tmp}/p"], check=True)
    wand, einzug = (clip_bilder(n, f"{tmp}/p.png", tmp) for n in ("wand", "einzug"))

    musik(f"{tmp}/m.wav", i)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{B}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", f"{tmp}/m.wav", *MASTER, "-shortest",
                           "-movflags", "+faststart", str(ziel)], stdin=subprocess.PIPE)
    bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
    c = cairo.Context(bild)
    haken = HAKEN[i % len(HAKEN)]
    dunkel = (.08, .08, .09)

    def suche(s):
        zoom = .95 + 1.1 * (1 - min(1.0, s / 2.2)) ** 2.2 + .05 * s
        hervor = weich((s - 1.2) / .35)
        karte(c, d, teile, punkt, zoom, hervor)
        verlauf(c, 0, 620, .95)
        verlauf(c, H, 1150, .96)
        text(c, haken, 330, 88, CREME)
        if hervor > 0:
            y = H / 2 - 420 * (1 - weich((s - 1.2) / .4))
            puls = 1 + .3 * max(0, 1 - abs(s - 1.65) / .2)
            for groesse, ton in ((56, CREME), (43, ROT)):
                Z.herz(c, B / 2, y, groesse * puls)
                c.set_source_rgb(*ton)
                c.fill()
            text(c, strasse, 1370 + 40 * (1 - hervor), 118, CREME, alpha=hervor)
            text(c, stadt.upper(), 1475 + 40 * (1 - hervor), 52, GOLD, "Jost", False, alpha=hervor)

    def an_der_wand(s):
        t = s - 3.0
        clip_zeigen(c, wand, t, 1.11 - .1 * weich(t / 2.0) + .008 * t)
        text(c, "Deine Straße an der Wand", 270, 76, dunkel, feld=(1, 1, 1))

    def angebot(s):
        t = s - 6.0
        clip_zeigen(c, einzug, t + .6, 1.0 + .015 * t)
        text(c, "Dein Zuhause als Poster", 170, 80, dunkel, feld=(1, 1, 1))
        text(c, "mit deiner Straße und deinem Namen", 265, 40, dunkel, "Jost", False, feld=(1, 1, 1))
        text(c, "ab 24 €  ·  mellivo.de", 1580, 62, CREME, "Jost", False, feld=dunkel)
        text(c, "Beispielbild · Rahmen nicht enthalten", 1668, 28, dunkel, "Jost", False, feld=(1, 1, 1))

    for f in range(int(DAUER * FPS)):
        s = f / FPS
        (suche if s < 3.0 else an_der_wand if s < 6.0 else angebot)(s)
        blitz = max(0.0, 1 - (s % 3.0) / .18) if s >= 3.0 else 0.0  # kurzer Lichtblitz beim Schnitt
        if blitz:
            c.set_source_rgba(1, 1, 1, .7 * blitz)
            c.paint()
        bild.flush()
        ff.stdin.write(bytes(bild.get_data()))
    ff.stdin.close()
    assert ff.wait() == 0
    return strasse


if __name__ == "__main__":
    aus = Path(sys.argv[1])
    aus.mkdir(parents=True, exist_ok=True)
    alle = [(v, stadt) for v, stadt, _ in M.viertel()] + MEHR
    Z.karte.D.holen = M.HOLEN
    farben = ["weiss", "schwarz", "salbei", "weiss"]  # "haeuser" wirkt im Video zu blass
    for nummer in [int(x) for x in sys.argv[2:]] or range(1, len(alle) + 1):
        i = nummer - 1
        v, stadt = alle[i]
        ziel = aus / f"video-{nummer:02d}-{M.neu_bilder.handle(v)}.mp4"
        for versuch in range(4):  # der Kartendienst bremst bei vielen Anfragen
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    strasse = video(i, v, stadt, farben[i % 4], ziel, tmp)
                break
            except (Exception, SystemExit) as e:  # ein Ort ohne Daten soll die anderen nicht aufhalten
                fehler = e
                time.sleep(60 * (versuch + 1))
        else:
            print("FEHLER", nummer, v, stadt, repr(fehler), flush=True)
            continue
        print(f"OK|{nummer}|{ziel.name}|{strasse}|{stadt}", flush=True)
