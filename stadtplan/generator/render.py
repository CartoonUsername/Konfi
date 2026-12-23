"""Zeichnet das Poster mit cairo: Vektor-PDF (Druckdatei) und Vorschau aus derselben Zeichnung.

Alle Maße in Millimetern. Die Vorschau ist keine Näherung, sie ist exakt dieselbe Zeichnung wie die Druckdatei.
"""
import math

import cairocffi as cairo
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union
from shapely.strtree import STRtree

from stile import HW_GROUP, HW_MIN, HW_ORDER, HW_REAL, LABEL_HW, STILE

PT = 72.0 / 25.4
BESCHNITT = 4.0  # mm je Seite in der Druck-PDF (Vorgabe Gelato)
_M = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10))


def col(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return (r, g, b, a)


_FO = cairo.FontOptions()
_FO.set_hint_metrics(cairo.HINT_METRICS_OFF)  # sonst werden Buchstabenbreiten bei kleinen Größen gerundet
_FO.set_hint_style(cairo.HINT_STYLE_NONE)


def setfont(ctx, fam, size, bold=False, italic=False):
    ctx.set_font_options(_FO)
    ctx.select_font_face(fam, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def tw(ctx, s, tracking=0.0):
    if tracking == 0:
        return ctx.text_extents(s)[4]
    return sum(ctx.text_extents(c)[4] for c in s) + tracking * (len(s) - 1)


def put(ctx, s, x, y, tracking=0.0, align="center"):
    w = tw(ctx, s, tracking)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    if tracking == 0:
        ctx.move_to(x0, y)
        ctx.show_text(s)
        ctx.new_path()  # sonst verbindet der nächste Kreis den Textrand mit einer Linie
        return
    for c in s:
        ctx.move_to(x0, y)
        ctx.show_text(c)
        x0 += ctx.text_extents(c)[4] + tracking
    ctx.new_path()


def kuerzen(ctx, s, maxw):
    if tw(ctx, s) <= maxw:
        return s
    while len(s) > 3 and tw(ctx, s + "…") > maxw:
        s = s[:-1]
    return s.rstrip(" ,;:-") + "…"


# ---------------------------------------------------------------- Textblock

def block(ctx, st, W, cfg, cx, y0, bw, dry):
    """Titel, Ort, Koordinaten, persönliche Zeile, Straßengeschichten, Legende, Quellenhinweis.
    Gibt die Höhe zurück. Mit dry=True wird nur gemessen."""
    y = y0 + 0.032 * W
    titel = cfg["titel"].upper()
    size, track = W * 0.078, 0.10
    while True:
        setfont(ctx, st["title_font"], size, st["title_bold"])
        if tw(ctx, titel, track * size) <= bw * 0.94 or size < W * 0.028:
            break
        size *= 0.95
    y += size * 0.8
    if not dry:
        ctx.set_source_rgba(*col(st["title"]))
        put(ctx, titel, cx, y, track * size)
    y += W * 0.026
    if cfg.get("untertitel"):
        ss = W * 0.03
        setfont(ctx, st["body_font"], ss)
        sub = cfg["untertitel"].upper()
        while tw(ctx, sub, 0.34 * ss) > bw * 0.9 and ss > W * 0.014:
            ss *= 0.95
            setfont(ctx, st["body_font"], ss)
        y += ss * 0.75
        if not dry:
            ctx.set_source_rgba(*col(st["sub"]))
            put(ctx, sub, cx, y, 0.34 * ss)
        y += W * 0.024
    if not dry:
        ctx.set_source_rgba(*col(st["accent"]))
        ctx.set_line_width(W * 0.0012)
        ctx.move_to(cx - W * 0.05, y)
        ctx.line_to(cx + W * 0.05, y)
        ctx.stroke()
    y += W * 0.027
    cs = W * 0.0165
    setfont(ctx, st["body_font"], cs)
    y += cs * 0.75
    if not dry:
        ctx.set_source_rgba(*col(st["muted"]))
        put(ctx, cfg["koord"], cx, y, 0.18 * cs)
    y += cs * 0.25
    if cfg.get("zeile"):
        zs = W * 0.03
        setfont(ctx, st["serif_italic"], zs, False, True)
        z = kuerzen(ctx, cfg["zeile"], bw * 0.92)
        y += W * 0.032 + zs * 0.7
        if not dry:
            ctx.set_source_rgba(*col(st["title"]))
            put(ctx, z, cx, y)
        y += zs * 0.3
    if cfg.get("geschichten"):
        hs = W * 0.0118
        setfont(ctx, st["body_font"], hs, True)
        y += W * 0.04 + hs * 0.75
        if not dry:
            ctx.set_source_rgba(*col(st["accent"]))
            put(ctx, "WOHER DIE STRASSEN IHRE NAMEN HABEN", cx, y, 0.3 * hs)
        ls = W * 0.0148
        for g in cfg["geschichten"]:
            y += W * 0.0215
            setfont(ctx, st["body_font"], ls)
            zeile = kuerzen(ctx, f'{g["strasse"]} · {g["text"]}', bw * 0.93)
            if not dry:
                ctx.set_source_rgba(*col(st["title"]))
                put(ctx, zeile, cx, y)
    if cfg.get("pins"):
        n = len(cfg["pins"])
        cols = 1 if n <= 3 else 2
        rows = math.ceil(n / cols)
        y += W * 0.035
        lw = bw * 0.84 / cols
        x_start = cx - bw * 0.42
        ls = W * 0.0175
        r = W * 0.0095
        for i, p in enumerate(cfg["pins"]):
            c, rr = i // rows, i % rows
            xx = x_start + c * lw
            yy = y + rr * W * 0.032
            if not dry:
                ctx.set_source_rgba(*col(st["accent"]))
                ctx.arc(xx + r, yy - ls * 0.3, r, 0, 2 * math.pi)
                ctx.fill()
                setfont(ctx, st["body_font"], r * 1.15, True)
                ctx.set_source_rgba(*col(st["bg"]))
                put(ctx, str(i + 1), xx + r, yy - ls * 0.3 + r * 0.4)
            setfont(ctx, st["body_font"], ls)
            if not dry:
                ctx.set_source_rgba(*col(st["title"]))
                put(ctx, kuerzen(ctx, p["titel"], lw - 3 * r - W * 0.02), xx + 2.6 * r, yy, align="left")
        y += (rows - 1) * W * 0.032 + W * 0.006
    y += W * 0.03
    qs = W * 0.0083
    setfont(ctx, st["body_font"], qs)
    y += qs
    if not dry:
        ctx.set_source_rgba(*col(st["muted"]))
        put(ctx, "Kartendaten © OpenStreetMap-Mitwirkende", cx, y, 0.06 * qs)
    y += W * 0.026
    return y - y0


# ---------------------------------------------------------------- Rahmen

def rahmen(W, H, layout, block_h):
    m = 0.055 * W
    if layout == "vollflaeche":
        return {"kind": "rect", "x": 0, "y": 0, "w": W, "h": H}
    if layout == "kreis":
        d = min(W - 2 * m, H - block_h - 2 * m)  # Kreis schrumpft, damit der Text immer aufs Blatt passt
        return {"kind": "circle", "x": (W - d) / 2, "y": m, "w": d, "h": d}
    return {"kind": "rect", "x": m, "y": m, "w": W - 2 * m, "h": H - block_h - 2 * m}


def block_hoehe(st, W, cfg, bw):
    return block(_M, st, W, cfg, 0, 0, bw, True)


# ---------------------------------------------------------------- Karte

def _flat(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _poly_path(ctx, g):
    for p in _flat(g):
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        for ring in [p.exterior] + list(p.interiors):
            c = list(ring.coords)
            ctx.move_to(*c[0])
            for q in c[1:]:
                ctx.line_to(*q)
            ctx.close_path()


def _line_path(ctx, ln):
    c = list(ln.coords)
    ctx.move_to(*c[0])
    for q in c[1:]:
        ctx.line_to(*q)


def _strassenbreite(hw, s, st, W):
    return max(HW_REAL[hw] * s * st["wmul"], HW_MIN[hw] * (W / 500.0), 0.15)  # dünner druckt nicht sicher


def vorbereiten(cfg, daten):
    """Rechnet alles in Millimeter um und platziert die Straßennamen. Geräteunabhängig."""
    st = STILE[cfg["stil"]]
    W, H = cfg["W"], cfg["H"]
    bw = W - 2 * 0.055 * W if cfg["layout"] != "vollflaeche" else W * 0.78
    bh = block_hoehe(st, W, cfg, bw)
    fr = rahmen(W, H, cfg["layout"], bh)
    s = fr["w"] / (2 * cfg["radius"])  # mm pro Meter
    cx, cy = cfg["cx"], cfg["cy"]
    mat = [s, 0, 0, -s, fr["x"] + fr["w"] / 2 - cx * s, fr["y"] + fr["h"] / 2 + cy * s]
    tf = lambda g: affinity.affine_transform(g, mat)
    hx, hy = fr["w"] / 2 / s * 1.05, fr["h"] / 2 / s * 1.05
    view = box(cx - hx, cy - hy, cx + hx, cy + hy)
    if fr["kind"] == "circle":
        frame_mm = Point(fr["x"] + fr["w"] / 2, fr["y"] + fr["h"] / 2).buffer(fr["w"] / 2, 64)
    else:
        frame_mm = box(fr["x"], fr["y"], fr["x"] + fr["w"], fr["y"] + fr["h"])
    plan = {"st": st, "fr": fr, "s": s, "bh": bh, "bw": bw, "frame_mm": frame_mm, "mat": mat}

    def areas(lst):
        out = []
        for g in lst:
            if g.is_empty or not g.intersects(view):
                continue
            g = g.intersection(view)
            if not g.is_empty:
                out.append(tf(g))
        return out
    plan["water"] = areas(daten.water)
    plan["green"] = areas(daten.green) if st["green"] else []
    plan["build"] = areas(daten.buildings) if (st["build"] and fr["w"] / s <= 3600) else []
    plan["waterlines"] = [(tf(l), k) for l, k in daten.waterlines if l.intersects(view)]
    plan["rails"] = [tf(l) for l in daten.rails if l.intersects(view)]
    roads = []
    for r in daten.roads:
        if r["hw"] in HW_REAL and r["line"].intersects(view):
            roads.append({**r, "line_mm": tf(r["line"])})
    plan["roads"] = roads
    plan["pins"] = [(tf(Point(p["x"], p["y"])), p["titel"]) for p in cfg.get("pins", [])]
    g = cfg.get("grenze")
    plan["grenze"] = tf(g) if (g is not None and cfg.get("grenze_hervorheben", True)) else None
    if plan["grenze"] is not None:
        ant = plan["grenze"].intersection(frame_mm).area / frame_mm.area
        if ant < 0.01 or ant > 0.985:
            plan["grenze"] = None
    plan["labels"] = []
    if cfg.get("strassennamen", True):
        plan["labels"] = labels_platzieren(st, cfg, plan)
    return plan


def labels_platzieren(st, cfg, plan):
    W = cfg["W"]
    fr = plan["fr"]
    fs = max(2.6, 0.0054 * W)  # nicht kleiner als etwa 7 pt
    ins = fs * 1.2
    if fr["kind"] == "circle":
        inner = Point(fr["x"] + fr["w"] / 2, fr["y"] + fr["h"] / 2).buffer(fr["w"] / 2 - ins, 64)
    else:
        inner = box(fr["x"] + ins, fr["y"] + ins, fr["x"] + fr["w"] - ins, fr["y"] + fr["h"] - ins)
    if cfg["layout"] == "vollflaeche":
        cardw = plan["bw"]
        inner = inner.difference(box(W / 2 - cardw / 2 - 4, cfg["H"] - W * 0.06 - plan["bh"] - 4, W / 2 + cardw / 2 + 4, cfg["H"] - W * 0.06 + 4))
    pin_blocks = [Point(p.x, p.y).buffer(W * 0.03) for p, _ in plan["pins"]]
    groups = {}
    for r in plan["roads"]:
        if r["hw"] in LABEL_HW and r["name"]:
            major = HW_GROUP[r["hw"]] in ("major", "sec")
            groups.setdefault((r["name"], major), []).append(r["line_mm"])
    gr = plan["grenze"]

    def im_viertel(lines):
        if gr is None:
            return True
        tot = sum(l.length for l in lines) or 1.0
        return sum(l.intersection(gr).length for l in lines) / tot >= 0.4
    order = sorted(groups.items(), key=lambda kv: (not im_viertel(kv[1]), not kv[0][1], -sum(l.length for l in kv[1])))
    grid, out = {}, []
    CELL = 12.0

    def cells(b):
        for i in range(int(b[0] // CELL), int(b[2] // CELL) + 1):
            for j in range(int(b[1] // CELL), int(b[3] // CELL) + 1):
                yield (i, j)

    def frei(poly):
        for c in cells(poly.bounds):
            for q in grid.get(c, ()):
                if poly.intersects(q):
                    return False
        return True
    for pb in pin_blocks:
        for c in cells(pb.bounds):
            grid.setdefault(c, []).append(pb)
    quer = [(r["name"], HW_GROUP[r["hw"]] in ("major", "sec"), r["line_mm"]) for r in plan["roads"] if HW_GROUP[r["hw"]] != "path"]
    baum = STRtree([q[2] for q in quer])

    def kreuzt(win, name, nur_haupt):
        for i in baum.query(win):
            n2, haupt, ln = quer[i]
            if n2 != name and (haupt or not nur_haupt) and win.crosses(ln):
                return True
        return False
    for (name, major), lines in order:
        drin = im_viertel(lines)
        merged = linemerge(MultiLineString(lines)) if len(lines) > 1 else lines[0]
        for faktor in (1.0, 0.86, 0.74):
            fsz = fs * (1.18 if major else 1.0) * faktor
            if fsz < max(2.1, 1.7 * W / 500):  # etwa 6 pt
                break
            setfont(_M, st["label_font"], fsz, st["label_bold"])
            track = 0.07 * fsz
            w = tw(_M, name, track)
            pieces = []
            for g in _flat(merged):
                ii = g.intersection(inner)
                pieces += [p for p in _flat(ii) if p.geom_type == "LineString"]
            pieces = sorted([p for p in pieces if p.length >= w * 1.04], key=lambda p: -p.length)
            total = 0
            maxn = 3 if drin else 1
            for p in pieces:
                L = p.length
                limit = 3 if L > w * 5 else (2 if L > w * 3 else 1)
                used = []
                starts = sorted([(L - w) * k / 20 for k in range(21)], key=lambda a: abs(a - (L - w) / 2))
                # erst Stellen ohne Kreuzung, dann notfalls nur Nebenstrassen kreuzen, nie eine Hauptstrasse
                sauber = [a for a in starts if not kreuzt(substring(p, a, a + w), name, False)]
                notfalls = [a for a in starts if a not in sauber and not kreuzt(substring(p, a, a + w), name, True)]
                for a in sauber + notfalls:
                    if total >= maxn or len(used) >= limit:
                        break
                    if any(abs(a - u) < w * 1.35 for u in used):
                        continue
                    win = substring(p, a, a + w)
                    if win.geom_type != "LineString" or win.length < w * 0.999:
                        continue
                    c0, c1 = win.coords[0], win.coords[-1]
                    if math.hypot(c1[0] - c0[0], c1[1] - c0[1]) < 0.95 * w:
                        continue
                    poly = win.buffer(fsz * 0.62, cap_style=2)
                    if not frei(poly):
                        continue
                    for c in cells(poly.bounds):
                        grid.setdefault(c, []).append(poly)
                    used.append(a)
                    total += 1
                    out.append({"name": name, "coords": list(win.coords), "fs": fsz, "track": track, "major": major})
            if total:
                break
    return out


def _glyphs_on_path(ctx, st, lab):
    coords = lab["coords"]
    x0, y0, x1, y1 = coords[0][0], coords[0][1], coords[-1][0], coords[-1][1]
    if (x1 - x0) < -1e-6 or (abs(x1 - x0) < 1e-6 and y1 > y0):
        coords = coords[::-1]
    line = LineString(coords)
    fs, track, name = lab["fs"], lab["track"], lab["name"]
    setfont(ctx, st["label_font"], fs, st["label_bold"])
    total = tw(ctx, name, track)
    L = line.length
    d = max((L - total) / 2, 0.0)  # nie negativ: sonst setzt shapely den ersten Buchstaben ans Wortende
    band = substring(line, max(d - fs * 0.35, 0), min(d + total + fs * 0.35, L))
    ctx.new_path()
    _line_path(ctx, band)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(fs * 1.18)
    ctx.set_source_rgba(*col(st["halo"]))
    ctx.stroke()
    zeichen = []
    for ch in name:
        adv = ctx.text_extents(ch)[4]
        mid = d + adv / 2
        p = line.interpolate(mid)
        p1, p2 = line.interpolate(max(mid - adv * 0.6, 0)), line.interpolate(min(mid + adv * 0.6, L))
        zeichen.append((ch, p, math.atan2(p2.y - p1.y, p2.x - p1.x), adv))
        d += adv + track
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)  # sonst Löcher in Buchstaben mit überlappenden Konturen
    # erst alle Ränder, dann alle Buchstaben, sonst übermalt ein Rand den vorigen Buchstaben
    for rand in (True, False):
        for ch, p, ang, adv in zeichen:
            ctx.save()
            ctx.translate(p.x, p.y)
            ctx.rotate(ang)
            ctx.new_path()
            ctx.move_to(-adv / 2, fs * 0.34)
            ctx.text_path(ch)
            if rand:
                ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.set_line_width(fs * 0.3)
                ctx.set_source_rgba(*col(st["halo"]))
                ctx.stroke()
            else:
                ctx.set_source_rgba(*col(st["label"]))
                ctx.fill()
            ctx.restore()


def _pin(ctx, st, x, y, n, r):
    ctx.new_path()
    cyy = y - 2.3 * r
    alpha = math.acos(1 / 2.3)
    tl = (x - r * math.sin(alpha), cyy + r * math.cos(alpha))
    tr = (x + r * math.sin(alpha), cyy + r * math.cos(alpha))
    for dx, dy, c in ((0.5, 0.6, (0, 0, 0, 0.28)), (0, 0, col(st["accent"]))):
        ctx.set_source_rgba(*c)
        ctx.arc(x + dx, cyy + dy, r, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(x + dx, y + dy)
        ctx.line_to(tl[0] + dx, tl[1] + dy)
        ctx.line_to(tr[0] + dx, tr[1] + dy)
        ctx.close_path()
        ctx.fill()
    ctx.set_source_rgba(*col(st["bg"]))
    ctx.arc(x, cyy, r * 0.66, 0, 2 * math.pi)
    ctx.fill()
    setfont(ctx, st["body_font"], r * 0.95, True)
    ctx.set_source_rgba(*col(st["accent"]))
    put(ctx, str(n), x, cyy + r * 0.34)


def zeichnen(ctx, cfg, plan):
    st, fr, s = plan["st"], plan["fr"], plan["s"]
    W, H = cfg["W"], cfg["H"]
    ctx.set_source_rgba(*col(st["bg"]))
    ctx.paint()
    # Karte (geklippt)
    ctx.save()
    if fr["kind"] == "circle":
        ctx.arc(fr["x"] + fr["w"] / 2, fr["y"] + fr["h"] / 2, fr["w"] / 2, 0, 2 * math.pi)
    else:
        rand = BESCHNITT if cfg["layout"] == "vollflaeche" else 0
        ctx.rectangle(fr["x"] - rand, fr["y"] - rand, fr["w"] + 2 * rand, fr["h"] + 2 * rand)
    ctx.clip()
    ctx.set_source_rgba(*col(st["land"]))
    ctx.paint()
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    if st["green"]:
        ctx.set_source_rgba(*col(st["green"]))
        for g in plan["green"]:
            _poly_path(ctx, g)
        ctx.fill()
    ctx.set_source_rgba(*col(st["water"]))
    for g in plan["water"]:
        _poly_path(ctx, g)
    ctx.fill()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for ln, kind in plan["waterlines"]:
        ctx.set_line_width(max({"river": 14, "canal": 10, "stream": 3}[kind] * s, 0.45))
        for l in _flat(ln):
            _line_path(ctx, l)
        ctx.stroke()
    if plan["build"]:
        ctx.set_source_rgba(*col(st["build"]))
        for g in plan["build"]:
            _poly_path(ctx, g)
        ctx.fill()
    if st.get("grid"):
        step = next((g for g in (50, 100, 250, 500, 1000, 2000) if g * s >= 14), 2000)
        ctx.set_source_rgba(1, 1, 1, 0.1)
        ctx.set_line_width(0.18)
        gx0 = fr["x"] + fr["w"] / 2 - (cfg["cx"] % step) * s
        k = -int(fr["w"] / 2 / (step * s)) - 2
        for i in range(k, -k + 1):
            x = gx0 + i * step * s
            ctx.move_to(x, fr["y"]); ctx.line_to(x, fr["y"] + fr["h"])
        gy0 = fr["y"] + fr["h"] / 2 + (cfg["cy"] % step) * s
        k = -int(fr["h"] / 2 / (step * s)) - 2
        for i in range(k, -k + 1):
            y = gy0 + i * step * s
            ctx.move_to(fr["x"], y); ctx.line_to(fr["x"] + fr["w"], y)
        ctx.stroke()
    ctx.set_source_rgba(*col(st["rail"]))
    ctx.set_line_width(max(0.35 * W / 500, 0.25))
    ctx.set_dash([1.6 * W / 500, 1.6 * W / 500])
    for ln in plan["rails"]:
        _line_path(ctx, ln)
    ctx.stroke()
    ctx.set_dash([])
    # Strassen: nach Klasse sortiert, unten nach oben
    by_hw = {}
    for r in plan["roads"]:
        by_hw.setdefault(r["hw"], []).append(r["line_mm"])
    for hw in HW_ORDER:
        lines = by_hw.get(hw)
        if not lines:
            continue
        wd = _strassenbreite(hw, s, st, W)
        grp = HW_GROUP[hw]
        if st["casing"] and grp != "path":
            ctx.set_source_rgba(*col(st["casing"]))
            ctx.set_line_width(wd + max(0.28 * W / 500, 0.22) * 2)
            for l in lines:
                _line_path(ctx, l)
            ctx.stroke()
        ctx.set_source_rgba(*col(st[grp]))
        ctx.set_line_width(wd)
        for l in lines:
            _line_path(ctx, l)
        ctx.stroke()
    for lab in plan["labels"]:
        _glyphs_on_path(ctx, st, lab)
    # Viertel hervorheben: alles außerhalb der Grenze abdunkeln
    gr = plan["grenze"]
    if gr is not None:
        ctx.new_path()
        ctx.rectangle(fr["x"] - 1, fr["y"] - 1, fr["w"] + 2, fr["h"] + 2)
        for p in _flat(gr):
            if p.geom_type == "Polygon":
                c = list(p.exterior.coords)
                ctx.move_to(*c[0])
                for q in c[1:]:
                    ctx.line_to(*q)
                ctx.close_path()
        r_, g_, b_, _ = col(st["bg"])
        ctx.set_source_rgba(r_, g_, b_, st["dim"])
        ctx.fill()
        ctx.set_source_rgba(*col(st["accent"]))
        ctx.set_line_width(max(0.5 * W / 500, 0.3))
        ctx.set_dash([2.2 * W / 500, 1.4 * W / 500])
        for p in _flat(gr):
            if p.geom_type == "Polygon":
                c = list(p.exterior.coords)
                ctx.move_to(*c[0])
                for q in c[1:]:
                    ctx.line_to(*q)
                ctx.close_path()
        ctx.stroke()
        ctx.set_dash([])
    for i, (pt, _) in enumerate(plan["pins"]):
        _pin(ctx, st, pt.x, pt.y, i + 1, W * 0.0105)
    ctx.restore()
    # Rahmenlinie
    ctx.set_source_rgba(*col(st["frame"]))
    ctx.set_line_width(max(0.4 * W / 500, 0.25))
    if cfg["layout"] != "vollflaeche":
        if fr["kind"] == "circle":
            ctx.arc(fr["x"] + fr["w"] / 2, fr["y"] + fr["h"] / 2, fr["w"] / 2, 0, 2 * math.pi)
        else:
            ctx.rectangle(fr["x"], fr["y"], fr["w"], fr["h"])
        ctx.stroke()
    # Text
    if cfg["layout"] == "vollflaeche":
        cw = plan["bw"]
        y = H - W * 0.06 - plan["bh"]
        r_, g_, b_, _ = col(st["bg"])
        ctx.set_source_rgba(r_, g_, b_, 0.96)
        ctx.rectangle(W / 2 - cw / 2, y, cw, plan["bh"])
        ctx.fill()
        ctx.set_source_rgba(*col(st["frame"]))
        ctx.set_line_width(max(0.3 * W / 500, 0.2))
        ctx.rectangle(W / 2 - cw / 2 + W * 0.008, y + W * 0.008, cw - W * 0.016, plan["bh"] - W * 0.016)
        ctx.stroke()
        block(ctx, st, W, cfg, W / 2, y, cw, False)
    else:
        block(ctx, st, W, cfg, W / 2, fr["y"] + fr["h"] + 0.0 * W, plan["bw"], False)


def ausgeben(cfg, plan, basis, px_per_mm=2.4, png_dpi=None):
    W, H = cfg["W"], cfg["H"]
    pdf = cairo.PDFSurface(basis + ".pdf", (W + 2 * BESCHNITT) * PT, (H + 2 * BESCHNITT) * PT)
    pdf.set_metadata(cairo.PDF_METADATA_TITLE, cfg["titel"])
    c = cairo.Context(pdf)
    c.scale(PT, PT)
    c.translate(BESCHNITT, BESCHNITT)
    zeichnen(c, cfg, plan)
    pdf.show_page()
    pdf.finish()
    out = {"pdf": basis + ".pdf"}
    for label, ppm in (("vorschau", px_per_mm),) + ((("druck", png_dpi / 25.4),) if png_dpi else ()):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W * ppm), int(H * ppm))
        c = cairo.Context(surf)
        c.scale(ppm, ppm)
        zeichnen(c, cfg, plan)
        p = f"{basis}_{label}.png"
        surf.write_to_png(p)
        out[label] = p
    return out
