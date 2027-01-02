"""Konzept 2, Kiez in 3D: alle Häuser im Umkreis räumlich, das eigene leuchtet."""
import math
import random

from shapely.geometry import Point, Polygon

from basis import MAJ, MID, MIN, cairo, farbe, text

RADIUS = 260  # Meter
NEIGUNG = 0.68
DREH = math.radians(38)


def haeuser(roh, proj):
    """Gebäude mit Höhe in Metern; echt aus OpenStreetMap, sonst geschätzt (zweiter Wert False)."""
    out = []
    for el in roh["elements"]:
        t = el.get("tags", {})
        if el["type"] != "way" or "building" not in t or len(el["geometry"]) < 4:
            continue
        p = Polygon([proj.fwd(g["lon"], g["lat"]) for g in el["geometry"]]).buffer(0)
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        z, echt = None, True
        for key, f in (("height", 1.0), ("building:levels", 3.1)):
            try:
                z = float(t[key].split()[0].replace(",", ".")) * f
                break
            except (KeyError, ValueError, IndexError):
                pass
        if z is None:
            echt = False
            z = 4 if p.area < 60 else random.Random(el["id"]).choice((10, 13, 13, 16))
        out.append((p, min(z, 45), echt))
    return out


def teile(g):
    return [x for x in getattr(g, "geoms", [g]) if not x.is_empty]


def zeichner(daten, roh, proj, titel, zeile, marke="HIER WOHNEN WIR"):
    kreis = Point(0, 0).buffer(RADIUS, 90)
    alle = [(q, z, e) for p, z, e in haeuser(roh, proj) if p.intersects(kreis)
            for q in teile(p.intersection(kreis)) if q.geom_type == "Polygon"]
    held = min(range(len(alle)), key=lambda i: alle[i][0].distance(Point(0, 0)) - min(alle[i][0].area, 200) / 100)
    ca, sa = math.cos(DREH), math.sin(DREH)

    def rot(p):
        return p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca

    reihenfolge = sorted(range(len(alle)), key=lambda i: -rot(alle[i][0].centroid.coords[0])[1])
    ring = [(RADIUS * math.cos(t / 90 * math.pi), RADIUS * math.sin(t / 90 * math.pi)) for t in range(181)]
    zufall = random.Random(7)
    baeume = []
    for g in daten.green:
        for p in teile(g.intersection(kreis)):
            if p.geom_type != "Polygon":
                continue
            x0, y0, x1, y1 = p.bounds
            for _ in range(int(p.area / 90)):
                q = Point(zufall.uniform(x0, x1), zufall.uniform(y0, y1))
                if p.contains(q):
                    baeume.append((q.x, q.y))

    def zeichne(c, hv):
        c.set_source_rgb(*farbe("#EFE6D8"))
        c.paint()
        sc = 232 / RADIUS
        mx, my = 250, (hv - 130) * 0.55

        def T(p, z=0):
            x, y = rot(p)
            return mx + x * sc, my - y * sc * NEIGUNG - z * sc

        def pfad(pts):
            c.new_sub_path()
            c.move_to(*pts[0])
            for q in pts[1:]:
                c.line_to(*q)

        def flaeche(pts, col, alpha=1.0):
            pfad(pts)
            c.close_path()
            c.set_source_rgba(*col, alpha)
            c.fill()

        sockel = farbe("#8A4A35")
        flaeche([T(p, -20) for p in ring], sockel)
        for p, q in zip(ring, ring[1:]):
            flaeche([T(p), T(q), T(q, -20), T(p, -20)], sockel)
        flaeche([T(p) for p in ring], farbe("#D9C9AE"))
        for liste, col in ((daten.green, "#A9B98A"), (daten.water, "#8DB0BC")):
            for g in liste:
                for p in teile(g.intersection(kreis)):
                    if p.geom_type == "Polygon":
                        flaeche([T(q) for q in p.exterior.coords], farbe(col))
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for r in daten.roads:
            if r["hw"] in MAJ | MID | MIN:
                for l in teile(r["line"].intersection(Point(0, 0).buffer(RADIUS - 6, 90))):
                    if l.geom_type == "LineString":
                        pfad([T(q) for q in l.coords])
                        c.set_line_width((14 if r["hw"] in MAJ else 9) * sc)
                        c.set_source_rgb(*farbe("#FBF7EF"))
                        c.stroke()
        for i in reihenfolge:  # Schlagschatten
            p, z, _ = alle[i]
            flaeche([T((x + z * 0.45, y - z * 0.2)) for x, y in p.exterior.coords], sockel, 0.2)
        dinge = [(rot(alle[i][0].centroid.coords[0])[1], 0, i) for i in reihenfolge]
        dinge += [(rot(b)[1], 1, b) for b in baeume]
        for _, art, ding in sorted(dinge, key=lambda d: -d[0]):
            if art == 1:
                x, y = T(ding, 5)
                c.arc(x, y, 3.4 * sc, 0, 2 * math.pi)
                c.set_source_rgb(*farbe("#6F8A55"))
                c.fill()
                continue
            p, z, _ = alle[ding]
            ist = ding == held
            if ist:
                z = max(z * 1.5, 26)
            wand = farbe("#C0392B" if ist else "#C9785A")
            pts = list(p.exterior.coords)
            for u, v in sorted(zip(pts, pts[1:]), key=lambda e: -(rot(e[0])[1] + rot(e[1])[1])):
                ru, rv = rot(u), rot(v)
                hell = 0.6 + 0.4 * abs(math.cos(math.atan2(rv[1] - ru[1], rv[0] - ru[0])))
                flaeche([T(u), T(v), T(v, z), T(u, z)], tuple(k * hell for k in wand))
            pfad([T(q, z) for q in pts])
            c.close_path()
            c.set_source_rgb(*farbe("#E8553F" if ist else "#F6EBDA"))
            c.fill_preserve()
            c.set_source_rgb(*farbe("#9C5A43"))
            c.set_line_width(0.3)
            c.stroke()
        p, z, _ = alle[held]
        hx, hy = T(p.centroid.coords[0], max(z * 1.5, 26))
        ink, rot_ = farbe("#3A2620"), farbe("#C0392B")
        oben = my - 232 * NEIGUNG - 44
        c.set_source_rgb(*ink)
        c.set_line_width(0.8)
        c.move_to(hx, hy)
        c.line_to(hx, oben + 8)
        c.stroke()
        c.arc(hx, hy, 2.4, 0, 2 * math.pi)
        c.fill()
        text(c, marke, hx, oben, "Montserrat", 11, rot_, True, 2)
        text(c, titel, 250, hv - 82, "Cormorant Garamond", 44, ink, True, 2)
        text(c, zeile, 250, hv - 52, "Montserrat", 10, rot_, True, 3)
        text(c, "Kartendaten © OpenStreetMap-Mitwirkende", 250, hv - 16, "Montserrat", 5, ink)

    zeichne.echt = sum(e for _, _, e in alle) / len(alle)
    return zeichne
