#!/usr/bin/env python3
"""20 Kurzvideos (1080x1920, ohne Ton, ohne Gesicht): Strassen wachsen aus der Mitte, Viertelname, Poster im Raum.
Aufruf: python3 marketing/videos.py ZIELORDNER [anzahl]"""
import subprocess
import sys
from pathlib import Path

import cairocffi as cairo

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent
sys.path[:0] = [str(HIER), str(ROOT / "generator")]
import mehr_bilder as M  # noqa: E402
Z, R = M.Z, M.Z.render

B, H, FPS = 1080, 1920, 30
HAKEN = ["Erkennst du das Viertel?", "Wer hier wohnt, sieht es sofort", "Findest du deine Straße?",
         "Welches Viertel ist das?", "Rate mit: welche Stadt?"]


def neu():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
    return s, cairo.Context(s)


def text(c, t, y, size, farbe, font="Cormorant Garamond", fett=True, alpha=1.0):
    R.setfont(c, font, size, fett)
    while R.tw(c, t, 0) > B - 140:
        size *= .95
        R.setfont(c, font, size, fett)
    c.set_source_rgba(*farbe[:3], alpha)
    R.put(c, t, B / 2, y, 0)


def video(i, v, stadt, farbe, ziel):
    t = Z.karte.D._nominatim(f"{v}, {stadt}")[0]
    d, _, _ = Z.daten_holen(float(t["lat"]), float(t["lon"]), 450)
    bg, strasse, wasser, gruen, geb, schrift, rot = (None if h is None else R.col(h) for h in Z.STILE[farbe])
    s = 960 / 900

    def xy(p):
        return B / 2 + p[0] * s, 960 - p[1] * s

    def fenster(c):
        c.rectangle(60, 420, 960, 1080)
        c.clip()

    def wege(c, liste):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(*strasse)
        for r in liste:
            c.set_line_width(Z.BREITE.get(r["hw"], .6) * 2.2)
            pts = [xy(q) for q in r["line"].coords]
            c.move_to(*pts[0])
            for q in pts[1:]:
                c.line_to(*q)
            c.stroke()

    def flaechen(c, liste, f):
        if f is None:
            return
        c.set_source_rgba(*f)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for g in liste:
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

    roads = sorted(d.roads, key=lambda r: r["line"].distance(Z.Point(0, 0)))
    netz, cn = neu()
    cn.set_source_rgba(*bg)
    cn.paint()
    voll, cv = neu()
    cv.set_source_rgba(*bg)
    cv.paint()
    cv.save()
    fenster(cv)
    flaechen(cv, d.green, gruen)
    flaechen(cv, d.water, wasser)
    flaechen(cv, d.buildings, geb)
    wege(cv, roads)
    cv.restore()
    fenster(cn)

    foto = cairo.ImageSurface.create_from_png(str(ziel) + ".png")
    ende, ce = neu()
    ce.set_source_rgba(*R.col("#E9E7E2"))
    ce.paint()
    ce.set_source_surface(foto, 0, 330)
    ce.paint()
    dunkel = R.col("#161616")
    text(ce, "Mit deiner Adresse", 180, 92, dunkel)
    text(ce, "und deinen Namen", 265, 50, dunkel, "Jost", False)
    text(ce, "ab 34 € · mellivo.de", 1780, 60, dunkel, "Jost", False)

    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{B}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(ziel)], stdin=subprocess.PIPE)
    bild, c = neu()
    n, bau, gezeichnet = len(roads), int(4.5 * FPS), 0
    for f in range(int(9 * FPS)):
        if f < bau:
            bis = int(n * (.04 + .96 * (f / (bau - 1)) ** 1.4))
            wege(cn, roads[gezeichnet:bis])
            gezeichnet = max(gezeichnet, bis)
            netz.flush()
            c.set_source_surface(netz)
            c.paint()
            text(c, HAKEN[i % len(HAKEN)], 300, 72, schrift)
        elif f < 6 * FPS:
            a = min(1.0, (f - bau) / (.5 * FPS))
            c.set_source_surface(netz)
            c.paint()
            c.set_source_surface(voll)
            c.paint_with_alpha(a)
            r = 30 * a * (1 + .25 * max(0, 1 - abs(f - bau - 15) / 8))
            if r > 1:
                Z.herz(c, B / 2, 940, r)
                c.set_source_rgba(*rot)
                c.fill()
            text(c, v, 1640, 118, schrift, alpha=a)
            text(c, stadt, 1730, 52, schrift, "Jost", False, alpha=a)
            text(c, HAKEN[i % len(HAKEN)], 300, 72, schrift)
        else:
            c.set_source_surface(ende)
            c.paint()
        bild.flush()
        ff.stdin.write(bytes(bild.get_data()))
    ff.stdin.close()
    assert ff.wait() == 0


if __name__ == "__main__":
    from PIL import Image
    aus = Path(sys.argv[1])
    aus.mkdir(parents=True, exist_ok=True)
    alle = list(M.viertel())
    Z.karte.D.holen = M.HOLEN
    farben = list(Z.STILE)
    szenen = M.szenenfoto.NAMEN
    for i, (v, stadt, _) in enumerate(alle[:int(sys.argv[2]) if len(sys.argv) > 2 else 20]):
        farbe = farben[i % 4]
        ziel = aus / f"video-{i + 1:02d}-{M.neu_bilder.handle(v)}.mp4"
        Image.open(M.ZIEL / f"z-{i:02d}-{farbe}_{szenen[(i // 4) % 4]}.jpg").resize((1080, 1350)).save(str(ziel) + ".png")
        video(i, v, stadt, farbe, ziel)
        Path(str(ziel) + ".png").unlink()
        print(ziel.name, flush=True)
