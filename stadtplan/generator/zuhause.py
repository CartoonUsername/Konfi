#!/usr/bin/env python3
"""Personalisierte Varianten um eine Adresse: "Zuhause"-Poster (PDF), 3D-Stadtkarte (STL) und Holzkarte (SVG).
Holt Adresse (Nominatim) und Kartendaten (Overpass) fuer jeden Ort. Kundendaten nur per Argument, nie im Repo speichern."""
import argparse, math, os, re, struct, subprocess, sys
from xml.sax.saxutils import escape

import cairocffi as cairo
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import karte  # noqa: E402
import render  # noqa: E402

PT = 72 / 25.4
BREITE = {"motorway": 4.2, "trunk": 4.0, "primary": 3.6, "secondary": 3.0, "tertiary": 2.5, "residential": 1.7,
          "unclassified": 1.7, "living_street": 1.5, "pedestrian": 1.3, "service": .8, "footway": .35, "path": .35,
          "cycleway": .35, "steps": .35, "track": .5}
STILE = {  # Grund, Strassen, Wasser, Gruen, Gebaeude (None = ohne), Schrift, Herz
    "weiss": ("#FFFFFF", "#161616", "#C9D9E0", None, None, "#161616", "#C8102E"),
    "schwarz": ("#141414", "#F2EFE8", "#2C3A42", None, None, "#F2EFE8", "#E0313F"),
    "salbei": ("#EEF0E8", "#24362A", "#7FA3AE", "#C3D3AC", None, "#24362A", "#B0492A"),
    "haeuser": ("#F5F1E8", "#FFFFFF", "#A9C3CB", "#D7DEC4", "#D9CDB8", "#2A2420", "#C8102E"),
}


def adresse_suchen(adresse):
    """Nur ein exakter Haustreffer zaehlt, sonst wuerde das Herz auf dem falschen Haus landen.
    An den Ortsdienst geht nur die Adresse, nie Namen oder Datum."""
    m = re.match(r"\s*(.+?)\s+(\d+\s*[a-zA-Z]?)\s*,\s*(\d{5})\s+(.+?)\s*$", adresse)
    if not m:
        raise SystemExit('Adresse bitte so angeben: "Strasse 12a, 12345 Ort"')
    _, nr, plz, ort = m.groups()
    norm = lambda x: x.replace(" ", "").lower()
    for t in karte.D._nominatim(adresse):
        ad = t.get("address", {})
        if ad.get("postcode") == plz and norm(nr) in [norm(x) for x in re.split("[,;]", ad.get("house_number", ""))]:
            return float(t["lat"]), float(t["lon"]), ort
    raise SystemExit(f"Kein exakter Treffer fuer Hausnummer und PLZ: {adresse}. Bitte beim Kunden nachfragen.")


def daten_holen(lat, lon, radius):
    proj = karte.D.Proj(lat, lon)
    halb = radius * 1.4  # das Kartenfenster ist hoeher als breit
    (w, s), (e, n) = proj.inv(-halb, -halb), proj.inv(halb, halb)
    raw = karte.D.holen((s, w, n, e), "voll")
    d = karte.D.verarbeiten(raw, proj)
    if not d.roads or not d.buildings:
        raise SystemExit("Zu wenig Kartendaten an dieser Adresse (keine Strassen oder Gebaeude).")
    return d, raw, proj


def haus_finden(d):
    """Das Gebaeude an der Adresse (Ursprung), sonst das naechste."""
    return min(d.buildings, key=lambda g: g.distance(Point(0, 0)))


def herz(c, x, y, r):
    c.new_path()
    c.move_to(x, y + r)
    c.curve_to(x - r * 1.9, y - r * .25, x - r * .75, y - r * 1.45, x, y - r * .45)
    c.curve_to(x + r * .75, y - r * 1.45, x + r * 1.9, y - r * .25, x, y + r)
    c.close_path()


FORMATE = {"30x40": (300, 400), "50x70": (500, 700), "70x100": (700, 1000)}  # mm


def poster(d, a, stil, ziel, format="50x70"):
    bg, strasse, wasser, gruen, geb, schrift, rot = (None if h is None else render.col(h) for h in STILE[stil])
    bmm, hmm = FORMATE[format]
    W, H = 500, 500 * hmm / bmm  # gezeichnet wird immer 500 breit, das PDF skaliert aufs Format
    fx, fy, fw, fh = 38, 38, 424, H - 200
    s = fw / (2 * a.radius)

    def xy(p):
        return fx + fw / 2 + p[0] * s, fy + fh / 2 - p[1] * s

    pdf = cairo.PDFSurface(ziel, bmm * PT, hmm * PT)
    c = cairo.Context(pdf)
    c.scale(PT * bmm / W, PT * bmm / W)
    c.set_source_rgba(*bg)
    c.paint()
    c.save()
    c.rectangle(fx, fy, fw, fh)
    c.clip()

    def flaechen(liste, farbe):
        if farbe is None:
            return
        c.set_source_rgba(*farbe)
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

    flaechen(d.green, gruen)
    flaechen(d.water, wasser)
    flaechen(d.buildings, geb)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgba(*strasse)
    for r in d.roads:
        w = BREITE.get(r["hw"], .6)
        c.set_line_width(w)
        pts = [xy(q) for q in r["line"].coords]
        c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        c.stroke()
    haus = haus_finden(d)
    flaechen([haus], rot)
    hx, hy = xy((haus.centroid.x, haus.centroid.y))
    herz(c, hx, hy - 9, 11)
    c.set_source_rgba(*bg)
    c.set_line_width(3.5)
    c.stroke_preserve()
    c.set_source_rgba(*rot)
    c.fill()
    c.restore()

    def zeile(text, y, font, size, farbe, fett=False, sperr=0.0):
        render.setfont(c, font, size, fett)
        while render.tw(c, text, sperr * size) > fw and size > 6:
            size *= .95
            render.setfont(c, font, size, fett)
        c.set_source_rgba(*farbe)
        render.put(c, text, W / 2, y, sperr * size)

    zeile(a.titel.upper(), H - 98, "Montserrat", 46, schrift, False, .28)
    zeile(a.namen, H - 66, "Cormorant Garamond", 27, schrift, True)
    zeile(a.zeile.upper(), H - 44, "Montserrat", 9.5, schrift, False, .22)
    zeile(f"{a.lat:.4f}° N  ·  {a.lon:.4f}° E", H - 28, "Montserrat", 8, schrift, False, .2)
    zeile("Kartendaten © OpenStreetMap-Mitwirkende", H - 10, "Montserrat", 5, schrift)
    pdf.finish()


# ---------- 3D ----------
def herzform(x, y, r, hoch=1):
    """Herz als Polygon; hoch=1 fuer y nach oben (3D), -1 fuer y nach unten (SVG)."""
    t = [2 * math.pi * i / 80 for i in range(80)]
    k = r / 16
    return Polygon([(x + 16 * math.sin(a) ** 3 * k,
                     y + hoch * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * k)
                    for a in t])


def prismen(dreiecke, geom, z0, z1):
    """Flaeche (mit Loechern) von z0 bis z1 als geschlossene Dreiecke anhaengen."""
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon" or p.area < .15:
            continue
        p = shapely.geometry.polygon.orient(p, 1.0)
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            q = list(shapely.geometry.polygon.orient(t, 1.0).exterior.coords)[:3]
            dreiecke.append([(x, y, z1) for x, y in q])
            dreiecke.append([(x, y, z0) for x, y in q[::-1]])
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                dreiecke.append([(x1, y1, z0), (x2, y2, z0), (x2, y2, z1)])
                dreiecke.append([(x1, y1, z0), (x2, y2, z1), (x1, y1, z1)])


def stl(pfad, dreiecke):
    with open(pfad, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(dreiecke)))
        for t in dreiecke:
            f.write(struct.pack("<12fH", 0, 0, 0, *[v for p in t for v in p], 0))


def modell(d, raw, proj, a, ziel, kante=200.0):
    """Quadrat mit kante mm: Grundplatte, Blockflaechen (Strassen und Wasser vertieft), Haeuser, Haus separat."""
    r = a.radius_3d
    s = kante / (2 * r)
    rahmen = box(0, 0, kante, kante)

    def mm(g):
        return shapely.affinity.translate(shapely.affinity.scale(g, s, s, origin=(0, 0)), kante / 2, kante / 2)

    wege = [mm(x["line"]).buffer(max(BREITE.get(x["hw"], .6) * .55, .45), quad_segs=2)
            for x in d.roads if x["hw"] not in ("footway", "path", "steps", "cycleway", "service", "track")]
    wasser = [mm(g) for g in d.water] + [mm(l).buffer(1.2) for l, _ in d.waterlines]
    bloecke = rahmen.difference(unary_union(wege + wasser)).simplify(.12)
    haus = haus_finden(d)
    hoehen = {}
    for el in raw["elements"]:
        t = el.get("tags", {})
        if "building" in t and el.get("geometry"):
            p = el["geometry"][0]
            try:
                m = float(t.get("height") or float(t["building:levels"]) * 3.2)
            except (KeyError, ValueError):
                m = 12.0
            hoehen[tuple(round(v, 1) for v in proj.fwd(p["lon"], p["lat"]))] = m
    platte, haeuser, mein = [], [], []
    prismen(platte, rahmen, 0, 2.0)
    prismen(platte, bloecke, 2.0, 2.8)
    for g in d.buildings:
        key = tuple(round(v, 1) for v in g.exterior.coords[0]) if g.geom_type == "Polygon" else None
        teil = mm(g).intersection(rahmen).simplify(.1)
        if teil.is_empty or teil.area < .8:
            continue
        hoch = max(1.6, min(hoehen.get(key, 12.0) * s * 1.6, 22))
        if not g.equals(haus):
            prismen(haeuser, teil, 2.8, 2.8 + hoch)
    teil = mm(haus)
    dach = 2.8 + max(1.6, min(hoehen.get(tuple(round(v, 1) for v in haus.exterior.coords[0]), 12.0) * s * 1.6, 22))
    prismen(mein, teil, 2.8, dach)
    prismen(mein, herzform(teil.centroid.x, teil.centroid.y, 7.0), dach - .2, dach + 3)
    stl(ziel + "_weiss.stl", platte + haeuser)
    stl(ziel + "_rot.stl", mein)


# ---------- Holz (Laserschnitt) ----------
def holz(d, a, ziel, b=300.0, h=400.0):
    """Schneidedatei in mm: ein zusammenhaengendes Teil aus Rahmen, Strassennetz und Namensfeld."""
    rand, fuss = 14.0, 70.0
    fenster = box(rand, rand, b - rand, h - fuss)
    s = fenster.bounds[2] - fenster.bounds[0]
    s /= 2 * a.radius
    cx, cy = b / 2, (rand + h - fuss) / 2
    wege = [LineString([(cx + x * s, cy - y * s) for x, y in r["line"].coords]).buffer(max(BREITE.get(r["hw"], .6) * .5, .7), quad_segs=3)
            for r in d.roads if r["hw"] not in ("footway", "path", "steps", "cycleway", "service", "track")]
    netz = unary_union(wege).intersection(fenster.buffer(2))
    haus = haus_finden(d).centroid
    hx, hy = cx + haus.x * s, cy - haus.y * s
    holzherz = herzform(hx, hy, 8.0, -1)
    nah = shapely.ops.nearest_points(Point(hx, hy), netz)[1]
    steg = LineString([(hx, hy), (nah.x, nah.y)]).buffer(1.2)
    teil = unary_union([box(0, 0, b, h).difference(fenster), netz, holzherz, steg])
    teile = sorted(getattr(teil, "geoms", [teil]), key=lambda g: -g.area)
    teil = teile[0].simplify(.15)  # lose Stuecke wuerden beim Schneiden herausfallen
    pfad = "".join("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in ring.coords) + "Z" for ring in [teil.exterior, *teil.interiors])
    herzpfad = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in herzform(hx, hy, 6.5, -1).exterior.coords) + "Z"
    with open(ziel, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{b}mm" height="{h}mm" viewBox="0 0 {b} {h}">'
                f'<path id="schnitt" d="{pfad}" fill="#C9A06A" fill-rule="evenodd" stroke="#FF0000" stroke-width="0.1"/>'
                f'<path id="herz" d="{herzpfad}" fill="#C8102E"/>'
                f'<g fill="#3A2410" text-anchor="middle" font-family="Montserrat">'
                f'<text x="{b / 2}" y="{h - 42}" font-size="17" letter-spacing="4">{escape(a.titel.upper())}</text>'
                f'<text x="{b / 2}" y="{h - 26}" font-size="11" font-family="Cormorant Garamond" font-weight="600">{escape(a.namen)}</text>'
                f'<text x="{b / 2}" y="{h - 14}" font-size="5" letter-spacing="1">{escape(a.zeile.upper())}</text></g></svg>')
    print("Holz: lose Teile entfernt:", len(teile) - 1)


def vorschau(pdf):
    subprocess.run(["pdftoppm", "-jpeg", "-r", "60", "-singlefile", pdf, pdf[:-4] + "_vorschau"], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Druckdatei fuer eine Bestellung. Ausgabe nie ins Repo legen.")
    ap.add_argument("--adresse", required=True, help='"Strasse 12a, 12345 Ort"')
    ap.add_argument("--namen", required=True)
    ap.add_argument("--zeile", default="", help="Datum oder Zeile darunter; der Ort wird angehaengt")
    ap.add_argument("--titel", default="Zuhause")
    ap.add_argument("--farbe", choices=list(STILE), default="weiss")
    ap.add_argument("--format", choices=list(FORMATE), default="50x70")
    ap.add_argument("--extra", action="store_true", help="zusaetzlich 3D-Dateien und Holzkarte")
    ap.add_argument("--radius", type=float, default=450)
    ap.add_argument("--radius-3d", type=float, default=240)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    a.lat, a.lon, ort = adresse_suchen(a.adresse)
    a.zeile = "  ·  ".join(x for x in (a.zeile.strip(), ort) if x)
    d, raw, proj = daten_holen(a.lat, a.lon, a.radius)
    abstand = haus_finden(d).distance(Point(0, 0))
    if abstand > 10:
        print(f"ACHTUNG: naechstes Gebaeude liegt {abstand:.0f} m neben der Adresse, bitte pruefen.")
    pdf = os.path.join(a.out, f"zuhause_{a.farbe}_{a.format}.pdf")
    poster(d, a, a.farbe, pdf, a.format)
    vorschau(pdf)
    if a.extra:
        modell(d, raw, proj, a, os.path.join(a.out, "stadt3d"))
        holz(d, a, os.path.join(a.out, "holz.svg"))
    print("fertig:", pdf, f"({len(d.roads)} Wege, {len(d.buildings)} Gebaeude, Haus {abstand:.0f} m)")
