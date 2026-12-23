#!/usr/bin/env python3
"""Kiez in 3D als freundlich-buntes Modell, rund.
Hausformen aus dem amtlichen LoD2, Bäume und Wiesen aus den Grünflächen des 3D-Mesh NRW, Straßen aus OSM.
Alle Häuser maßstabsgetreu, Dach- und Wandfarben aus dem Luftbild (freundlicher abgestimmt), Fenster illustriert.
Das eigene Haus ist korallrot und erscheint zusätzlich groß in einer Lupe.
  python3 haus3d_bunt.py --lat 50.9506 --lon 6.9244 --out /pfad/poster"""
import argparse
import colorsys
import io
import math
import os
import random

import bpy
import numpy as np
import osmium
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

import haus3d_echt as echt
import haus3d_foto as foto
import mesh_nrw
from basis import cairo, farbe, text

WAENDE = ["#F8DFA9", "#C4DFC9", "#BFD9EE", "#FBEDB9", "#DCD0EE", "#FDF5E6", "#F6D3B5", "#D5E6B8", "#CDE7E4"]
DAECHER = ["#D9B38C", "#E3C07A", "#8FA3BF", "#A8978C", "#7FAAA3", "#C2B299"]
WAND_ERSATZ = []
LAUB = ["#7FB069", "#98C379", "#5E9C6B", "#B5CF6B", "#6FAE83"]


def luftbild(x, y, r):
    """Aus dem 3D-Mesh je Dreieck: Mittelpunkt (Höhe über Straße), Farbe im Luftbild, Anteil 'zeigt nach oben'."""
    s = mesh_nrw.Slpk(foto.PAKET, os.path.join(foto.CACHE, foto.PAKET[:-5]))
    knoten = foto.blaetter(s, x, y, r)
    geo = s.viele([f"nodes/{n['mesh']['geometry']['resource']}/geometries/0.bin.gz" for n in knoten])
    tex = s.viele([f"nodes/{n['mesh']['material']['resource']}/textures/0.jpg" for n in knoten])
    punkte, farben, oben = [], [], []
    for n, g, t in zip(knoten, geo, tex):
        anzahl = int.from_bytes(g[:4], "little")
        nf = anzahl // 3
        d = np.frombuffer(g, "<f4", nf * 9, 8).reshape(-1, 3, 3).astype(np.float64)
        nv = np.cross(d[:, 1] - d[:, 0], d[:, 2] - d[:, 0])
        oben.append(np.abs(nv[:, 2]) / (np.linalg.norm(nv, axis=1) + 1e-9))
        punkte.append(d.mean(axis=1) + np.array(n["obb"]["center"]) - [x, y, 0])
        uv = np.frombuffer(g, "<f4", nf * 6, 8 + anzahl * 12).reshape(-1, 3, 2).mean(axis=1)
        bild = np.asarray(Image.open(io.BytesIO(t)).convert("RGB"), np.float32) / 255
        hh, bb = bild.shape[:2]
        farben.append(bild[np.clip((uv[:, 1] * hh).astype(int), 0, hh - 1), np.clip((uv[:, 0] * bb).astype(int), 0, bb - 1)])
    p, f, o = np.concatenate(punkte), np.concatenate(farben), np.concatenate(oben)
    innen = np.hypot(p[:, 0], p[:, 1]) < r
    p, f, o = p[innen], f[innen], o[innen]
    p[:, 2] -= np.percentile(p[:, 2], 3)
    # Blaustich der Schatten ausgleichen: der Durchschnitt aller nicht grünen Flächen wird neutral
    neutral = np.median(f[~((f[:, 1] > f[:, 0] * 1.05) & (f[:, 1] > f[:, 2] * 1.04))], axis=0)
    wb = np.clip(f * (neutral.mean() / neutral), 0, 1)
    return p, f, o, wb


def hausfarben(fuss, p, f, o, wb):
    """Echte Dach- und Wandfarbe des Hauses aus dem Luftbild, nur freundlicher abgestimmt."""
    l, u, re_, ob = fuss.buffer(0.8).bounds
    i = np.nonzero((p[:, 0] > l) & (p[:, 0] < re_) & (p[:, 1] > u) & (p[:, 1] < ob) & (p[:, 2] > 2))[0]
    i = i[contains_xy(fuss.buffer(0.8), p[i, 0], p[i, 1])]
    gruen = (f[i, 1] > f[i, 0] * 1.05) & (f[i, 1] > f[i, 2] * 1.04)
    i = i[~gruen]

    def farbe_von(wahl, ersatz, dach):
        if len(wahl) < 6:
            return ersatz
        hell = wahl[np.argsort(wb[wahl].sum(axis=1))[len(wahl) // 2:]]  # die besonnte Hälfte zeigt die echte Farbe
        h, sa, v = colorsys.rgb_to_hsv(*np.median(wb[hell], axis=0))
        if sa < 0.2 or (0.45 < h < 0.75 and sa < 0.3):  # graues oder weißes Bauteil bleibt grau bzw. weiß
            h, sa = (0.07, 0.07) if dach else (0.11, 0.09)
        else:
            sa = min(0.6 if dach else 0.44, sa * 1.5)
        v = (0.26 + 0.66 * v) if dach else (0.5 + 0.5 * v)
        return "#%02X%02X%02X" % tuple(int(min(c, 1) * 255) for c in colorsys.hsv_to_rgb(h, sa, min(v, 0.97)))

    return (farbe_von(i[o[i] > 0.5], "#A9A6A8", True), farbe_von(i[o[i] < 0.3], "#F1E6D2", False))


def wege(lat, lon, x, y, datei=None):
    """Alle Straßen, Wege, Gleise, Mauern und Parkplätze aus OpenStreetMap rund um den Punkt."""
    d = 0.004
    out = {k: [] for k in ("gehweg", "fahrbahn", "pfad", "mitte", "gleis", "mauer", "hecke", "parken")}

    for o in osmium.FileProcessor(datei or os.path.join(echt.PBF, "Koeln.osm.pbf")).with_locations():
        if not o.is_way():
            continue
        t = o.tags
        hw, rw, ba, am = t.get("highway"), t.get("railway"), t.get("barrier"), t.get("amenity")
        if not (hw or rw == "tram" or ba in ("wall", "hedge", "fence") or am == "parking"):
            continue
        try:
            pts = [(n.location.lat, n.location.lon) for n in o.nodes]
        except osmium.InvalidLocationError:
            continue
        if len(pts) < 2 or not any(abs(a - lat) < d and abs(b - lon) < d for a, b in pts) or t.get("tunnel") == "yes":
            continue
        q = [(px - x, py - y) for px, py in (echt.UTM.transform(b, a) for a, b in pts)]
        linie = LineString(q)
        if hw:
            art = hw.replace("_link", "")
            if art in ("footway", "path", "cycleway", "steps", "track"):
                out["pfad"].append(linie.buffer(0.8))
            elif art in echt.BREITE:
                b = echt.BREITE[art]
                out["fahrbahn"].append(linie.buffer(b / 2 * 0.85))
                if art not in ("service", "pedestrian"):
                    out["gehweg"].append(linie.buffer(b / 2 * 0.85 + 2.2))
                if art in ("primary", "secondary", "tertiary"):
                    out["mitte"] += [substring(linie, i, i + 2.5).buffer(0.16, cap_style=2) for i in np.arange(1, linie.length - 3, 6)]
        elif rw:
            for v in (-0.72, 0.72):
                out["gleis"].append(linie.offset_curve(v).buffer(0.12))
        elif am and len(q) > 3:
            out["parken"].append(Polygon(q).buffer(0))
        elif ba:
            out["hecke" if ba == "hedge" else "mauer"].append(linie.buffer(0.45 if ba == "hedge" else 0.18, cap_style=2))
    return {k: unary_union(v) for k, v in out.items()}


def kanten(name, ringe_liste, dicke, mat):
    """Feine Leisten entlang von Kanten (Traufe, First), damit jedes Dach klar gezeichnet ist."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", dicke, 1
    for ring in ringe_liste:
        sp = cu.splines.new("POLY")
        sp.points.add(len(ring) - 1)
        for pt, q in zip(sp.points, ring):
            pt.co = (*q, 1)
        sp.use_cyclic_u = True
    cu.materials.append(mat)
    bpy.context.collection.objects.link(bpy.data.objects.new(name, cu))


def laengste(waende):
    """Die breiteste Wand bekommt die Haustür."""
    return max(waende, key=lambda w: math.dist(min(w[0])[:2], max(w[0])[:2]))


def fenster(wand, rahmen_liste, glas_liste, tuer_liste, k, mit_tuer=False):
    """Fenster in regelmäßigen Achsen auf eine senkrechte Wandfläche setzen; k = Vergrößerung."""
    p = [Vector(q) for q in wand[0]]
    n = Vector((0, 0, 0))
    for a, b in zip(p, p[1:] + p[:1]):
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.length < 1e-6 or abs(n.normalized().z) > 0.2:
        return
    n.normalize()
    u = Vector((-n.y, n.x, 0)).normalized()
    us, zs = [q.dot(u) for q in p], [q.z for q in p]
    umriss = Polygon(list(zip(us, zs))).buffer(0.05)
    lang = max(us) - min(us)
    if lang < 2.2 * k or max(zs) - min(zs) < 2.6 * k:
        return
    spalten = max(1, int((lang - 0.6 * k) / (2.3 * k)))
    schritt = lang / spalten
    ebene = p[0].dot(n)

    def viereck(liste, um, z0, breite, hoch, vor):
        ecken = [(um - breite / 2, z0), (um + breite / 2, z0), (um + breite / 2, z0 + hoch), (um - breite / 2, z0 + hoch)]
        liste.append([[tuple(u * a + n * (ebene + vor) + Vector((0, 0, z))) for a, z in ecken]])

    etage = 0
    while min(zs) + etage * 3 * k + 2.5 * k < max(zs):
        z = min(zs) + etage * 3 * k + 0.9 * k
        for i in range(spalten):
            um = min(us) + schritt * (i + 0.5)
            if not umriss.contains(Polygon([(um - 0.65 * k, z), (um + 0.65 * k, z), (um + 0.65 * k, z + 1.6 * k), (um - 0.65 * k, z + 1.6 * k)])):
                continue
            if mit_tuer and etage == 0 and i == spalten // 2:
                viereck(tuer_liste, um, min(zs), 1.2 * k, 2.3 * k, 0.07)
                continue
            viereck(rahmen_liste, um, z - 0.14 * k, 1.28 * k, 1.68 * k, 0.05)
            viereck(glas_liste, um, z, 1.0 * k, 1.4 * k, 0.09)
            viereck(rahmen_liste, um, z, 0.09 * k, 1.4 * k, 0.11)  # Sprosse
            viereck(rahmen_liste, um, z + 0.92 * k, 1.0 * k, 0.09 * k, 0.11)
            viereck(rahmen_liste, um, z - 0.3 * k, 1.5 * k, 0.16 * k, 0.2)  # Fensterbank
        etage += 1


def rendern(a):
    x, y = echt.UTM.transform(a.lon, a.lat)
    r = a.radius
    zufall = random.Random(7)
    alle = list(echt.gebaeude(x, y, r + 60))
    held = min(alle, key=lambda h: h[0].distance(Point(0, 0)) - min(h[0].area, 150) / 40)
    mitte = held[0].centroid
    haeuser = [h for h in alle if h is not held and h[0].centroid.distance(Point(0, 0)) < r - 4]
    # die Scheibe wächst so weit, dass kein Haus angeschnitten oder weggelassen wird
    r = max(r, max(math.hypot(*c) for h in haeuser for g in getattr(h[0], "geoms", [h[0]]) for c in g.exterior.coords) + 3)
    w_ = wege(a.lat, a.lon, x, y)
    rund = Point(0, 0).buffer(r - 1, 90)
    fuesse = unary_union([h[0] for h in haeuser] + [held[0]])
    p, farben, oben, wb = luftbild(x, y, r - 1)
    gruen = p[(farben[:, 1] > farben[:, 0] * 1.05) & (farben[:, 1] > farben[:, 2] * 1.04)]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = echt.material
    lager = {}

    def mat(hexwert):
        if hexwert not in lager:
            lager[hexwert] = m("f" + hexwert, hexwert)
        return lager[hexwert]

    weiss, glas, tuer = m("weiss", "#FFFCF5"), m("glas", "#5E7F9E", 0.25), m("tuer", "#8A5A44")
    leiste = m("leiste", "#FBF6EC")
    rahmen_l, glas_l, tuer_l, trauf = [], [], [], []
    for i, (fuss, f) in enumerate(haeuser):
        dach, wand_f = hausfarben(fuss, p, farben, oben, wb)
        if wand_f == "#F1E6D2" and WAND_ERSATZ:  # keine Wandfarbe im Luftbild (nur Senkrechtaufnahme)
            wand_f = zufall.choice(WAND_ERSATZ)
        echt.netz(f"w{i}", f["Wall"], mat(wand_f))
        echt.netz(f"d{i}", f["Roof"], mat(dach))
        trauf += [rs[0] for rs in f["Roof"]]
        tuerwand = laengste(f["Wall"])
        for wand in f["Wall"]:
            fenster(wand, rahmen_l, glas_l, tuer_l, 1.0, wand is tuerwand)
    kanten("trauf", trauf, 0.11, leiste)

    _, f = held
    echt.netz("hw", f["Wall"], m("hw", "#FF6F61", 0.6))
    echt.netz("hd", f["Roof"], m("hd", "#E02D3C", 0.6))
    held_teile = [len(rahmen_l), len(glas_l), len(tuer_l)]
    tuerwand = laengste(f["Wall"])
    for wand in f["Wall"]:
        fenster(wand, rahmen_l, glas_l, tuer_l, 1.0, wand is tuerwand)
    kanten("htrauf", [rs[0] for rs in f["Roof"]], 0.32, weiss)
    echt.netz("hrahmen", rahmen_l[held_teile[0]:], weiss)
    echt.netz("hglas", glas_l[held_teile[1]:], glas)
    echt.netz("htueren", tuer_l[held_teile[2]:], tuer)
    echt.netz("rahmen", rahmen_l[:held_teile[0]], weiss)
    echt.netz("glas", glas_l[:held_teile[1]], glas)
    echt.netz("tueren", tuer_l[:held_teile[2]], tuer)

    def scheibe(name, radius, oben, unten, mat_o, mat_s):
        ring = [(radius * math.cos(t), radius * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 181)[:-1]]
        echt.netz(name, [[[(a_, b, oben) for a_, b in ring]]], mat_o)
        echt.netz(name + "r", [[[(*p, oben), (*q, oben), (*q, unten), (*p, unten)]] for p, q in zip(ring, ring[1:] + ring[:1])], mat_s)

    scheibe("boden", r, 0, -3, m("boden", "#EBE0C8"), m("erde", "#C9A57B"))
    scheibe("sockel", r, -3, -8, m("erde2", "#A87F5A"), m("erde3", "#A87F5A"))
    def lage(name, geo, z, farbe_hex, ohne=None):
        g = geo.intersection(rund)
        if ohne is not None:
            g = g.difference(ohne)
        echt.netz(name, list(echt.flaechen(g, z)), mat(farbe_hex))

    wiese = gruen[gruen[:, 2] < 1.5]
    zellen = {(int(px // 1.5), int(py // 1.5)) for px, py, _ in wiese}
    flecken = unary_union([Point(i * 1.5 + .75, j * 1.5 + .75).buffer(1.25, 3) for i, j in zellen])
    lage("wiese", flecken, 0.06, "#B5D68A", fuesse)
    lage("parken", w_["parken"], 0.08, "#D3CCC0", fuesse)
    lage("gehweg", w_["gehweg"], 0.12, "#F7F2E6", fuesse)
    lage("fahrbahn", w_["fahrbahn"], 0.16, "#B7B2B4", fuesse)
    lage("mitte", w_["mitte"], 0.2, "#FFFFFF")
    lage("pfad", w_["pfad"], 0.14, "#E3CFA8", unary_union([fuesse, w_["fahrbahn"]]))
    lage("gleis", w_["gleis"], 0.24, "#6E6A70")
    for name, hoch, farbe_hex in (("mauer", 1.8, "#C9A890"), ("hecke", 1.3, "#6FA05C")):
        g = w_[name].intersection(rund).difference(fuesse)
        for teil in getattr(g, "geoms", [g]):
            if teil.geom_type != "Polygon" or teil.is_empty:
                continue
            ring = list(teil.exterior.coords)
            echt.netz(name, list(echt.flaechen(teil, hoch)) + [[[(*q, 0), (*w, 0), (*w, hoch), (*q, hoch)]] for q, w in zip(ring, ring[1:])], mat(farbe_hex))

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    krone = bpy.context.object
    for v in krone.data.vertices:
        v.co *= 1 + 0.12 * math.sin(7 * v.co.x + 3) * math.sin(5 * v.co.y + 1) * math.sin(6 * v.co.z)
    for p in krone.data.polygons:
        p.use_smooth = True
    basis_netz = krone.data
    bpy.context.collection.objects.unlink(krone)
    kronen = []
    for i, c in enumerate(LAUB):
        me = basis_netz.copy()
        me.materials.append(m(f"laub{i}", c))
        kronen.append(me)
    stamm = m("stamm", "#8C6A4F")
    frei = fuesse.buffer(1.0)
    spitzen = gruen[gruen[:, 2] > 2.5]
    spitzen = spitzen[np.argsort(-spitzen[:, 2])]
    gesetzt, anzahl = {}, 0
    for px, py, pz in spitzen:  # von der höchsten Krone abwärts, mit Mindestabstand
        i, j = int(px // 3.2), int(py // 3.2)
        if any(math.hypot(px - qx, py - qy) < 3.2 for di in (-1, 0, 1) for dj in (-1, 0, 1) for qx, qy in gesetzt.get((i + di, j + dj), [])):
            continue
        if frei.contains(Point(px, py)) or math.hypot(px, py) > r - 3:
            continue
        gesetzt.setdefault((i, j), []).append((px, py))
        s = min(2.8, max(1.3, pz * 0.25))
        z = max(min(pz, 16) - s, s * 0.9 + 0.8)
        kr = zufall.randrange(len(kronen))
        for dx, dy, dz, g_ in ((0, 0, 0, 1.0), (0.75, 0.3, -0.45, 0.68), (-0.6, -0.55, -0.35, 0.72)):
            o = bpy.data.objects.new("baum", kronen[kr])
            o.location, o.scale = (px + dx * s, py + dy * s, z + dz * s), (s * g_,) * 3
            bpy.context.collection.objects.link(o)
        echt.netz("stamm", [[[(px - .3, py, 0), (px + .3, py, 0), (px + .3, py, z), (px - .3, py, z)]],
                            [[(px, py - .3, 0), (px, py + .3, 0), (px, py + .3, z), (px, py - .3, z)]]], stamm)
        anzahl += 1
    print(f"{len(haeuser) + 1} Gebäude, {anzahl} Bäume", flush=True)

    szene = bpy.context.scene
    dreh, hoehe = math.radians(a.dreh), math.radians(a.hoehe)
    kam = bpy.data.cameras.new("k")
    kam.type = "ORTHO"
    kam.ortho_scale = 2 * r * 1.03
    kam.clip_end = 6000
    ko = bpy.data.objects.new("k", kam)
    szene.collection.objects.link(ko)
    richtung = Vector((math.sin(dreh) * math.cos(hoehe), -math.cos(dreh) * math.cos(hoehe), math.sin(hoehe)))
    ko.location = richtung * 2000
    ko.rotation_euler = richtung.to_track_quat("Z", "Y").to_euler()
    szene.camera = ko
    sonne = bpy.data.lights.new("s", "SUN")
    sonne.energy, sonne.angle, sonne.color = 2.1, math.radians(12), (1.0, 0.94, 0.85)
    so = bpy.data.objects.new("s", sonne)
    so.rotation_euler = (math.radians(46), 0, math.radians(a.dreh - 50))
    szene.collection.objects.link(so)
    welt = bpy.data.worlds.new("w")
    welt.use_nodes = True
    hg = welt.node_tree.nodes["Background"]
    hg.inputs["Color"].default_value = (0.85, 0.88, 0.95, 1)
    hg.inputs["Strength"].default_value = 0.62
    szene.world = welt
    szene.render.engine = "CYCLES"
    szene.cycles.samples = a.proben
    szene.cycles.use_denoising = True
    szene.render.film_transparent = True
    szene.view_settings.view_transform = "Standard"
    szene.render.resolution_x = szene.render.resolution_y = a.pixel
    szene.render.filepath = os.path.abspath(a.out + "_modell.png")
    bpy.ops.render.render(write_still=True)
    spitze = max(q[2] for rs in f["Roof"] for q in rs[0])
    bpy.context.view_layer.update()
    v = world_to_camera_view(szene, ko, Vector((mitte.x, mitte.y, spitze)))
    for o in bpy.context.collection.objects:
        if o.type in ("MESH", "CURVE") and not o.name.startswith("h") or o.name.startswith("hecke"):
            o.hide_render = True
    l, u, re_, ob = held[0].bounds
    ziel = Vector(((l + re_) / 2, (u + ob) / 2, spitze / 2))
    ko.location = ziel + richtung * 2000
    kam.ortho_scale = max(math.hypot(re_ - l, ob - u), spitze * 1.3) * 1.08
    szene.render.resolution_x = szene.render.resolution_y = 900
    szene.render.filepath = os.path.abspath(a.out + "_lupe.png")
    bpy.ops.render.render(write_still=True)
    return v.x * a.pixel, (1 - v.y) * a.pixel


def poster(a, haus):
    """Blatt 50 x 70: Lupe mit dem eigenen Haus, darunter das maßstabsgetreue Viertel."""
    modell = Image.open(a.out + "_modell.png").convert("RGBA")
    links, oben = modell.getbbox()[:2]
    modell = modell.crop(modell.getbbox())
    voll = modell.width
    b = round(a.pixel * 1.08)
    h = round(b * 1.4)
    n = b / 500
    mb = round(470 * n)
    modell = modell.resize((mb, round(modell.height * mb / voll)), Image.LANCZOS)
    mx, my = (b - mb) // 2, round(565 * n) - modell.height
    hx, hy = (mx + (haus[0] - links) * mb / voll) / n, (my + (haus[1] - oben) * mb / voll) / n
    lx, ly, lr = 250, 140, 82
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, b, h)
    c = cairo.Context(s)
    c.scale(n, n)
    c.set_source_rgb(*farbe("#EDE6DA"))
    c.paint()
    ink, rot = farbe("#2E2521"), farbe("#C2313A")
    text(c, a.titel, 250, 618, "Cormorant Garamond", 44, ink, True, 2)
    text(c, a.zeile, 250, 647, "Montserrat", 10, rot, True, 3)
    text(c, a.quelle, 250, 684, "Montserrat", 5, ink)
    s.write_to_png(a.out + ".png")
    blatt = Image.open(a.out + ".png").convert("RGBA")
    blatt.alpha_composite(modell, (mx, my))
    blatt.save(a.out + ".png")
    s = cairo.ImageSurface.create_from_png(a.out + ".png")
    c = cairo.Context(s)
    c.scale(n, n)
    c.set_source_rgb(*rot)
    c.set_line_width(1.2)
    c.move_to(lx, ly + lr)
    c.line_to(hx, hy)
    c.stroke()
    c.arc(hx, hy, 2.6, 0, 2 * math.pi)
    c.fill()
    c.arc(lx, ly, lr, 0, 2 * math.pi)
    c.set_source_rgb(*farbe("#FBF7EE"))
    c.fill_preserve()
    c.set_source_rgb(*rot)
    c.set_line_width(2.2)
    c.stroke()
    text(c, a.marke, 250, 40, "Montserrat", 11, rot, True, 2.5)
    s.write_to_png(a.out + ".png")
    blatt = Image.open(a.out + ".png").convert("RGBA")
    lupe = Image.open(a.out + "_lupe.png").convert("RGBA")
    lupe = lupe.crop(lupe.getbbox())
    kante = lr * 1.62 * n
    f_ = min(kante / lupe.width, kante / lupe.height)
    lupe = lupe.resize((round(lupe.width * f_), round(lupe.height * f_)), Image.LANCZOS)
    blatt.alpha_composite(lupe, (round(lx * n - lupe.width / 2), round(ly * n - lupe.height / 2)))
    blatt.convert("RGB").save(a.out + ".jpg", quality=93)
    os.remove(a.out + ".png")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--radius", type=float, default=80)
    p.add_argument("--dreh", type=float, default=35)
    p.add_argument("--hoehe", type=float, default=40)
    p.add_argument("--pixel", type=int, default=3000)
    p.add_argument("--proben", type=int, default=48)
    p.add_argument("--marke", default="HIER WOHNEN WIR")
    p.add_argument("--titel", default="Unser Kiez")
    p.add_argument("--zeile", default="EHRENFELD · KÖLN")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    args.mitte = 305
    args.quelle = "Gebäude und Luftbilder: © Geobasis NRW (dl-de/zero-2-0) · Karte: © OpenStreetMap-Mitwirkende"
    poster(args, rendern(args))
    print("fertig", args.out + ".jpg")
