#!/usr/bin/env python3
"""20 Hochformat-Videos (1080x1920, 10 s, leise Musik): Poster im Raum als Einstieg, Strassen leuchten auf,
Viertelname mit Herz, Poster im Raum mit Preis. Aufruf: python3 marketing/videos.py ZIELORDNER [nummer ...]"""
import subprocess
import sys
import tempfile
import wave
from argparse import Namespace
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent
sys.path[:0] = [str(HIER), str(ROOT / "generator"), str(ROOT / "shop")]
import mehr_bilder as M  # noqa: E402
Z, R = M.Z, M.Z.render

B, H, FPS, DAUER = 1080, 1920, 30, 10.0
HAKEN = ["Erkennst du das Viertel?", "Hier wohnst du? Dann schau hin", "Findest du deine Straße?",
         "Welches Viertel ist das?", "Rate mit: welche Stadt?"]
NACHT, CREME, GOLD, ROT = (.055, .075, .11), (.96, .94, .89), (.93, .72, .42), (.90, .22, .24)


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


def foto_zeigen(c, foto, mitte, hoehe, alpha=1.0):
    """Ausschnitt (Hoehe in Fotopixeln, um mitte) bildfuellend; bleibt immer innerhalb des Fotos."""
    fw, fh = foto.get_width(), foto.get_height()
    hoehe = min(hoehe, fh, fw * H / B)
    breite = hoehe * B / H
    x = min(max(mitte[0] - breite / 2, 0), fw - breite)
    y = min(max(mitte[1] - hoehe / 2, 0), fh - hoehe)
    c.save()
    c.scale(H / hoehe, H / hoehe)
    c.set_source_surface(foto, -x, -y)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint_with_alpha(alpha)
    c.restore()


def karte(c, d, roads, anteil, zoom):
    """anteil: wie weit sich die Karte von der Mitte aus schon ausgebreitet hat (0..1)."""
    c.set_source_rgb(*NACHT)
    c.paint()
    s = 2.35 * zoom

    def xy(p):
        return B / 2 + p[0] * s, H / 2 - p[1] * s

    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for farbe, gs in ((d.green, (.09, .16, .15)), (d.water, (.10, .25, .38))):
        c.set_source_rgb(*gs)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for g in farbe:
            for p in getattr(g, "geoms", [g]):
                if p.geom_type != "Polygon":
                    continue
                for ring in [p.exterior, *p.interiors]:
                    pts = [xy(q) for q in ring.coords]
                    c.move_to(*pts[0])
                    for q in pts[1:]:
                        c.line_to(*q)
                    c.close_path()
                c.fill()
    weite = 1150 * anteil

    def strassen(farbe_fest=None, extra=1.0):
        for r in roads:
            gross = Z.BREITE.get(r["hw"], .6) >= 1.4
            breit = Z.BREITE.get(r["hw"], .6) * 2.6 * zoom * extra
            pts = [xy(q) for q in r["line"].coords]
            for w, al in (((breit * 4, .16),) if gross or farbe_fest else ()) + ((breit, 1.0),):
                c.set_source_rgba(*(farbe_fest or (GOLD if gross else CREME)), al)
                c.set_line_width(w)
                c.move_to(*pts[0])
                for q in pts[1:]:
                    c.line_to(*q)
                c.stroke()

    c.save()
    c.arc(B / 2, H / 2, weite, 0, 2 * np.pi)
    c.clip()
    strassen()
    c.restore()
    if anteil < 1:  # leuchtender Rand der Ausbreitung
        c.save()
        c.arc(B / 2, H / 2, weite, 0, 2 * np.pi)
        c.arc_negative(B / 2, H / 2, max(0, weite - 90), 2 * np.pi, 0)
        c.clip()
        strassen((1.0, .86, .55), 1.5)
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
    ton *= np.minimum(1, np.linspace(0, DAUER, len(ton)) / .4) * np.minimum(1, np.linspace(DAUER, 0, len(ton)) / 1.0)
    ton = (ton / np.abs(ton).max() * .5 * 32767).astype(np.int16)
    with wave.open(ziel, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(ton.tobytes())


def video(i, v, stadt, farbe, szene, ziel, tmp):
    t = Z.karte.D._nominatim(f"{v}, {stadt}")[0]
    a = Namespace(lat=float(t["lat"]), lon=float(t["lon"]), radius=450, titel="Zuhause",
                  namen=M.NAMEN[i % len(M.NAMEN)], zeile=f"{v}  ·  {stadt}")
    d, _, _ = Z.daten_holen(a.lat, a.lon, a.radius)
    Z.poster(d, a, farbe, f"{tmp}/p.pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", f"{tmp}/p.pdf", f"{tmp}/p"], check=True)
    nr = M.szenenfoto.NAMEN.index(szene)
    foto = flaeche(M.szenenfoto.setze(f"{tmp}/p.png", nr, hinweis=False))
    l, o, r, u = M.szenenfoto.FELDER[nr]
    poster = ((l + r) / 2, (o + u) / 2)
    voll = foto.get_height()

    roads = d.roads
    musik(f"{tmp}/m.wav", i)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{B}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", f"{tmp}/m.wav", "-c:v", "libx264", "-preset", "slow",
                           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                           "-movflags", "+faststart", str(ziel)], stdin=subprocess.PIPE)
    bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
    c = cairo.Context(bild)
    haken = HAKEN[i % len(HAKEN)]
    dunkel = (.08, .08, .09)

    def anfang(s):
        k = weich(s / 1.9)
        nah = (u - o) * 1.05
        foto_zeigen(c, foto, (poster[0], poster[1] - (u - o) * .08 * (1 - k)), nah + (voll * .9 - nah) * k)
        text(c, haken, 330, 82, dunkel, feld=(1, 1, 1))

    def mitte(s):
        anteil = .08 + .92 * min(1.0, max(0.0, (s - 1.6) / 4.0)) ** .9
        karte(c, d, roads, anteil, 1.55 - .5 * weich((s - 1.6) / 4.8) + .04 * max(0, s - 6.4))
        verlauf(c, 0, 560, .92)
        verlauf(c, H, 1180, .95)
        text(c, haken, 330, 80, CREME)
        k = weich((s - 5.9) / .35)
        if k > 0:
            puls = 1 + .35 * max(0, 1 - abs(s - 6.35) / .25)
            c.set_source_rgba(*NACHT, .55 * k)
            c.arc(B / 2, H / 2, 85 * puls, 0, 2 * np.pi)
            c.fill()
            Z.herz(c, B / 2, H / 2, 48 * k * puls)
            c.set_source_rgb(*ROT)
            c.fill()
            text(c, v, 1390 + 40 * (1 - k), 150, CREME, alpha=k)
            text(c, stadt.upper(), 1480 + 40 * (1 - k), 52, GOLD, "Jost", False, alpha=k)

    def ende(s):
        k = weich((s - 7.6) / 2.4)
        foto_zeigen(c, foto, (poster[0], poster[1] + (u - o) * .03), voll * (1.0 - .09 * k))
        text(c, "Dein Zuhause als Poster", 270, 80, dunkel, feld=(1, 1, 1))
        text(c, "mit deiner Adresse und deinem Namen", 370, 40, dunkel, "Jost", False, feld=(1, 1, 1))
        text(c, "ab 24 €  ·  mellivo.de", 1575, 58, CREME, "Jost", False, feld=dunkel)
        text(c, "Beispielbild · Rahmen nicht enthalten", 1665, 28, dunkel, "Jost", False, feld=(1, 1, 1))

    for f in range(int(DAUER * FPS)):
        s = f / FPS
        c.set_operator(cairo.OPERATOR_OVER)
        for start, ende_, zeichne in ((0, 1.9, anfang), (1.6, 7.9, mitte), (7.6, DAUER + 1, ende)):
            if start <= s < ende_:
                alpha = weich((s - start) / .3) if start else 1.0
                if alpha < 1:
                    c.push_group()
                    zeichne(s)
                    c.pop_group_to_source()
                    c.paint_with_alpha(alpha)
                else:
                    zeichne(s)
        bild.flush()
        ff.stdin.write(bytes(bild.get_data()))
    ff.stdin.close()
    assert ff.wait() == 0


if __name__ == "__main__":
    aus = Path(sys.argv[1])
    aus.mkdir(parents=True, exist_ok=True)
    alle = list(M.viertel())
    Z.karte.D.holen = M.HOLEN
    farben = list(Z.STILE)
    szenen = M.szenenfoto.NAMEN
    nummern = [int(x) for x in sys.argv[2:]] or range(1, 21)
    for nummer in nummern:
        i = nummer - 1
        v, stadt, _ = alle[i]
        ziel = aus / f"video-{nummer:02d}-{M.neu_bilder.handle(v)}.mp4"
        with tempfile.TemporaryDirectory() as tmp:
            video(i, v, stadt, farben[i % 4], szenen[(i // 4) % 4], ziel, tmp)
        print(ziel.name, flush=True)
