"""Konzept 3, Unser Weg: eine goldene Route verbindet die Orte einer Geschichte."""
import heapq
import math

from shapely.geometry import box

from basis import MAJ, MID, MIN, cairo, farbe, text


def netz(daten):
    g = {}
    for r in daten.roads:
        if r["hw"] in ("motorway", "trunk"):
            continue
        pts = [(round(x, 1), round(y, 1)) for x, y in r["line"].coords]
        for a, b in zip(pts, pts[1:]):
            g.setdefault(a, []).append(b)
            g.setdefault(b, []).append(a)
    rest, gross = set(g), set()
    while rest:
        teil = {rest.pop()}
        stapel = list(teil)
        while stapel:
            for n in g[stapel.pop()]:
                if n not in teil:
                    teil.add(n)
                    stapel.append(n)
        rest -= teil
        gross = max(gross, teil, key=len)
    return g, gross


def kuerzester(g, a, b):
    offen, fertig, vor = [(0, a, None)], set(), {}
    while offen:
        k, n, v = heapq.heappop(offen)
        if n in fertig:
            continue
        fertig.add(n)
        vor[n] = v
        if n == b:
            break
        for m in g[n]:
            if m not in fertig:
                heapq.heappush(offen, (k + math.dist(n, m), m, n))
    pfad = [b]
    while vor.get(pfad[-1]) is not None:
        pfad.append(vor[pfad[-1]])
    return pfad[::-1]


def zeichner(daten, proj, namen, zeile, orte):
    """orte: Liste {"lat","lon","text","jahr"} in der Reihenfolge der Geschichte."""
    g, gross = netz(daten)
    ks = [min(gross, key=lambda n: math.dist(n, proj.fwd(o["lon"], o["lat"]))) for o in orte]
    route = []
    for a, b in zip(ks, ks[1:]):
        route += kuerzester(g, a, b)
    xs, ys = [p[0] for p in route + ks], [p[1] for p in route + ks]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    def zeichne(c, hv):
        bg, gold, hell = farbe("#111A2B"), farbe("#E9B95C"), farbe("#F3EEE0")
        c.set_source_rgb(*bg)
        c.paint()
        x0, y0, w, h = 26, 26, 448, hv - 190
        sc = min(w * 0.8 / max(max(xs) - min(xs), 1), h * 0.8 / max(max(ys) - min(ys), 1))

        def T(p):
            return x0 + w / 2 + (p[0] - cx) * sc, y0 + h / 2 - (p[1] - cy) * sc

        def linie(pts):
            c.move_to(*T(pts[0]))
            for q in pts[1:]:
                c.line_to(*T(q))

        c.save()
        c.rectangle(x0, y0, w, h)
        c.clip()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgb(*farbe("#1B2942"))
        for p in daten.buildings:
            if p.geom_type == "Polygon":
                linie(p.exterior.coords)
                c.close_path()
        c.fill()
        for liste, col in ((daten.green, "#152A33"), (daten.water, "#1D3D5C")):
            c.set_source_rgb(*farbe(col))
            for gg in liste:
                for p in getattr(gg, "geoms", [gg]):
                    if p.geom_type == "Polygon":
                        linie(p.exterior.coords)
                        c.close_path()
            c.fill()
        for r in daten.roads:
            stark = r["hw"] in MAJ | MID
            c.set_source_rgba(*farbe("#8593B0"), 0.6 if stark else 0.4)
            c.set_line_width(1.8 if stark else 0.8 if r["hw"] in MIN else 0.3)
            linie(r["line"].coords)
            c.stroke()
        for br, al in ((12, 0.1), (7, 0.22), (2.8, 1)):
            c.set_source_rgba(*gold, al)
            c.set_line_width(br)
            linie(route)
            c.stroke()
        for i, k in enumerate(ks, 1):
            x, y = T(k)
            c.new_path()
            c.arc(x, y, 10, 0, 2 * math.pi)
            c.set_source_rgb(*gold)
            c.fill()
            text(c, str(i), x, y + 4, "Montserrat", 11, bg, True)
        c.restore()
        c.set_source_rgba(*gold, 0.7)
        c.set_line_width(0.6)
        c.rectangle(x0, y0, w, h)
        c.stroke()
        unten = y0 + h
        text(c, namen, 250, unten + 48, "Cormorant Garamond", 42, hell, True, 1)
        text(c, zeile.upper(), 250, unten + 70, "Montserrat", 9, gold, True, 3)
        for i, o in enumerate(orte, 1):
            text(c, f"{i}   {o['text']}  ·  {o['jahr']}", 250, unten + 76 + i * 16, "Montserrat", 9.5, hell)
        text(c, "Kartendaten © OpenStreetMap-Mitwirkende", 250, hv - 10, "Montserrat", 5, hell)

    return zeichne
