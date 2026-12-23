#!/usr/bin/env python3
"""Kiez als Architekturmodell (Niedersachsen): Flächen und Dachfarben aus dem Luftbild (DOP20), Straßen aus OpenStreetMap, Hausformen aus LoD2,
Bäume aus den Höhendaten. Wandfarben stehen in keinem Datensatz: die wählt der Kunde.
  python3 haus3d_real.py --lat .. --lon .. --zeile "STRASSE · ORT" --cache /pfad --out /pfad/poster [--vorschau]
  eigenes Haus: --wand "#9A5544" --klinker  bzw.  --wand "#EDE6D6"   (optional --dach "#5A4A48")"""
import argparse
import colorsys
import math
import os
import random
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from shapely.geometry import Point
from shapely.ops import unary_union

import haus3d_bunt as bunt
import gebaeudetyp
import haus3d_echt as echt
from basis import cairo, farbe, text
from haus3d_nds import LOD, laden, raster, stac

KLINKER = ["#B06A55", "#A25C4B", "#BC7A5E", "#96645A"]
PUTZ = ["#EFE7D6", "#E4D9C2", "#F6F1E6", "#D8CFBE"]


def linear(h):
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in farbe(h)] + [1]


def foto(bild):
    m = bpy.data.materials.new("foto")
    m.use_nodes = True
    nt = m.node_tree
    s = nt.nodes["Principled BSDF"]
    s.inputs["Roughness"].default_value = 0.95
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image, t.extension = bild, "EXTEND"
    nt.links.new(t.outputs["Color"], s.inputs["Base Color"])
    return m


def mauer(hexwert, name):
    """Klinkerwand mit Fugen, in Metern (UV = Länge an der Wand, Höhe)."""
    m = echt.material(name, hexwert, 0.9)
    nt = m.node_tree
    uv, t = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeTexBrick")
    nt.links.new(uv.outputs["UV"], t.inputs["Vector"])
    for k, v in (("Scale", 1.0), ("Brick Width", 0.5), ("Row Height", 0.17), ("Mortar Size", 0.025)):
        t.inputs[k].default_value = v
    c = linear(hexwert)
    t.inputs["Color1"].default_value = c
    t.inputs["Color2"].default_value = [v * 0.75 for v in c[:3]] + [1]
    t.inputs["Mortar"].default_value = [v * 0.5 + 0.22 for v in c[:3]] + [1]
    nt.links.new(t.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def uv_setzen(obj, fkt):
    me = obj.data
    ebene = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            ebene.data[li].uv = fkt(me.vertices[me.loops[li].vertex_index].co, poly.normal)


def netz(name, polys, mat):
    echt.netz(name, polys, mat)
    return bpy.context.collection.objects[-1] if name not in bpy.data.objects else bpy.data.objects[name]


def modellboden(rgb, pflanze, strassen, r, groesse=3072):
    """Ruhiger Modellboden: Grün, Pflaster, Erde und Sand wie im Luftbild, Straßen und Wege sauber aus der Karte."""
    n = 1100
    klein = np.array(Image.fromarray(rgb).resize((n, n), Image.BICUBIC).filter(ImageFilter.MedianFilter(5)), np.float32) / 255
    hell, tief = klein.max(axis=2), klein.min(axis=2)
    satt = (hell - tief) / (hell + 1e-6)
    gruen = np.array(Image.fromarray((pflanze * 255).astype(np.uint8)).resize((n, n), Image.BILINEAR)) > 127
    klassen = [(gruen, "#A3BC80"),
               (~gruen & (satt < 0.15) & (hell <= 0.8), "#CBC6BD"),
               (~gruen & (satt >= 0.15) & (hell <= 0.8), "#CFBF9F"),
               (~gruen & (hell > 0.8), "#E8DDC2")]
    beste, bild = np.zeros((groesse, groesse), np.float32), np.zeros((groesse, groesse, 3), np.uint8)
    for wahl, c in klassen:  # weich zusammenfassen, die stärkste Fläche gewinnt: keine Flecken
        m = Image.fromarray((wahl * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)).resize((groesse, groesse), Image.BILINEAR)
        m = np.array(m, np.float32)
        sieg = m >= beste
        beste[sieg] = m[sieg]
        bild[sieg] = [int(v * 255) for v in farbe(c)]
    karte = Image.fromarray(bild)
    z = ImageDraw.Draw(karte)

    def punkte(ring):
        return [((px + r) / (2 * r) * groesse, (r - py) / (2 * r) * groesse) for px, py in ring.coords]

    kreis = Point(0, 0).buffer(r, 90)
    for name, c in (("parken", "#C2BEB8"), ("gehweg", "#EEE9DD"), ("fahrbahn", "#A9A6A6"), ("mitte", "#F6F4EE"), ("pfad", "#E2D2AE")):
        g = strassen[name].intersection(kreis)
        for teil in getattr(g, "geoms", [g]):
            if teil.geom_type == "Polygon" and not teil.is_empty:
                z.polygon(punkte(teil.exterior), fill=c)
    korn = np.random.default_rng(3).normal(0, 2.5, (groesse, groesse, 1))
    return Image.fromarray(np.clip(np.array(karte) + korn, 0, 255).astype(np.uint8))


def dachfarbe(fuss, rgb, r):
    """Echte Dachfarbe aus dem Luftbild, etwas beruhigt."""
    n = rgb.shape[0]
    maske = Image.new("L", (n, n), 0)
    z = ImageDraw.Draw(maske)
    innen = fuss.buffer(-0.6)
    innen = fuss if innen.is_empty else innen
    for g in getattr(innen, "geoms", [innen]):
        z.polygon([((px + r) / (2 * r) * n, (r - py) / (2 * r) * n) for px, py in g.exterior.coords], fill=1)
    wahl = rgb[np.array(maske) > 0]
    if not len(wahl):
        return "#8A7C78"
    h, sa, v = colorsys.rgb_to_hsv(*(np.median(wahl, axis=0) / 255))
    if sa < 0.14 or 0.5 < h < 0.8:
        h, sa = 0.6, 0.07
    else:
        sa = min(0.55, sa * 1.35)
    return "#%02X%02X%02X" % tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, sa, min(0.82, 0.14 + 0.82 * v)))


def krone(mat, seed):
    """Eine Krone aus vielen kleinen, unregelmäßigen Laubballen."""
    z = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    o = bpy.context.object
    roh = [v.co.copy() for v in o.data.vertices]
    fl = [list(p.vertices) for p in o.data.polygons]
    bpy.data.objects.remove(o)
    ecken, flaechen = [], []
    for nr in range(150):
        while True:
            c = Vector((z.uniform(-1, 1), z.uniform(-1, 1), z.uniform(-1, 1)))
            if 0.55 < c.length < 1 or (nr < 12 and c.length < 0.4):
                break
        c *= 0.88
        rad, n = (0.42 if nr < 12 else z.uniform(0.11, 0.19)), len(ecken)
        ecken += [c + v * rad * z.uniform(0.75, 1.2) for v in roh]
        flaechen += [[n + i for i in f] for f in fl]
    me = bpy.data.meshes.new("krone")
    me.from_pydata(ecken, [], flaechen)
    me.materials.append(mat)
    return me


def daten(a):
    """Alles neu vom Amt holen (jeweils neueste Befliegung); Kacheln werden zwischengespeichert."""
    bbox = (a.lon - .0025, a.lat - .0016, a.lon + .0025, a.lat + .0016)
    x, y = echt.UTM.transform(a.lon, a.lat)

    def kacheln(x, y, r):
        for e in range(int((x - r) // 1000), int((x + r) // 1000) + 1):
            for n in range(int((y - r) // 1000), int((y + r) // 1000) + 1):
                yield laden(LOD.format(e, n), os.path.join(a.cache, f"lod2_{e}_{n}.gml"))

    echt.kacheln = kacheln
    alle = list(echt.gebaeude(x, y, a.radius + 130))
    r = a.radius
    for _ in range(4):  # die Scheibe wächst, bis die angeschnittenen Häuser ganz darauf stehen
        drin = [h for h in alle if h[0].distance(Point(0, 0)) < r - 3]
        aussen = max(math.hypot(*c) + 2 for h in drin for g in getattr(h[0], "geoms", [h[0]]) for c in g.exterior.coords)
        r = min(max(r, aussen), a.radius + 70)
    drin = [h for h in alle if h[0].centroid.distance(Point(0, 0)) < r - 3]
    zwischen = os.path.join(a.cache, f"ausschnitt_{x:.0f}_{y:.0f}_{r:.0f}.npz")
    if not os.path.exists(zwischen):
        kach = stac("dop", "DOP", bbox)
        dop = raster([k["dop20_rgbi"]["href"] for k in kach], [1, 2, 3, 4], x, y, r, 0.2)
        h = {}
        for art, sm in (("dom", "dom1"), ("dgm", "dgm1")):
            urls = [v["href"] for k in stac(art, sm, bbox) for v in k.values() if v["href"].endswith(".tif")]
            h[art] = raster(urls, [1], x, y, r, 0.2)[0]
        np.savez_compressed(zwischen, dop=np.nan_to_num(dop), h=np.nan_to_num(h["dom"] - h["dgm"]))
    d = np.load(zwischen)
    return drin, r, d["dop"], d["h"]


def rendern(a):
    drin, r, dop, hoehen = daten(a)
    z = random.Random(7)
    n = hoehen.shape[0]
    rgb = np.moveaxis(dop[:3], 0, -1).astype(np.uint8)
    pflanze = (dop[3] - dop[0]) / (dop[3] + dop[0] + 1e-6) > 0.18
    x, y = echt.UTM.transform(a.lon, a.lat)
    osm = laden("https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(
        f"{v:.5f}" for v in (a.lon - .0025, a.lat - .0016, a.lon + .0025, a.lat + .0016)), os.path.join(a.cache, "ausschnitt.osm"))
    wege = bunt.wege(a.lat, a.lon, x, y, datei=osm)
    bild = modellboden(rgb, pflanze, wege, r)
    strassen = unary_union([wege["fahrbahn"], wege["parken"]])
    funk = gebaeudetyp.funktionen([os.path.join(a.cache, f) for f in os.listdir(a.cache) if f.startswith("lod2_") and f.endswith(".gml")], x, y)
    orte = gebaeudetyp.orte(osm, x, y)
    schilder = []
    datei = os.path.abspath(a.out + "_boden.png")
    bild.save(datei)

    held = min(drin, key=lambda h: h[0].distance(Point(0, 0)) - min(h[0].area, 150) / 40)
    mitte = held[0].centroid
    haeuser = [h for h in drin if h is not held]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    luft = foto(bpy.data.images.load(datei))
    boden_uv = lambda co, nv: ((co.x + r) / (2 * r), (co.y + r) / (2 * r))

    def wand_uv(co, nv):
        u = Vector((-nv.y, nv.x, 0)).normalized()
        return (co.dot(u), co.z)

    ring = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 241)[:-1]]
    uv_setzen(netz("boden", [[[(px, py, 0) for px, py in ring]]], luft), boden_uv)
    netz("erde", [[[(*p, 0), (*q, 0), (*q, -3.5), (*p, -3.5)]] for p, q in zip(ring, ring[1:] + ring[:1])], echt.material("erde", "#8A6F55"))

    weiss, glas, tuer = echt.material("weiss", "#F4F2EC"), echt.material("glas", "#2F3D49", 0.08), echt.material("tuer", "#4A3A32")
    leiste = echt.material("leiste", "#D9D5CC")
    mauern = [mauer(c, f"k{i}") for i, c in enumerate(KLINKER)]
    putze = [echt.material(f"p{i}", c, 0.95) for i, c in enumerate(PUTZ)]
    rahmen_l, glas_l, tuer_l, trauf = [], [], [], []

    glatt = [echt.material(f"g{i}", c, 0.9) for i, c in enumerate(["#D9D4CB", "#CBC6BE", "#E3DED4"])]
    pfosten = echt.material("pfosten", "#9B9893", 0.6)

    def haus(i, f, wand_mat, dach_mat, typ, fuss):
        dach = netz(f"d{i}", f["Roof"], dach_mat)
        if typ == "dach":  # Überdachung: nur Dach auf Stützen
            unten = min(q[2] for rs in f["Roof"] for q in rs[0])
            for px, py in list(fuss.minimum_rotated_rectangle.buffer(-0.5, join_style=2).exterior.coords)[:-1]:
                netz("stuetze", [[[(px - .2, py, 0), (px + .2, py, 0), (px + .2, py, unten), (px - .2, py, unten)]],
                                 [[(px, py - .2, 0), (px, py + .2, 0), (px, py + .2, unten), (px, py - .2, unten)]]], pfosten)
            return
        uv_setzen(netz(f"w{i}", f["Wall"], wand_mat), wand_uv)
        vorn = gebaeudetyp.eingangswand(f["Wall"], strassen)
        if typ in ("wohnhaus", "gastro", "laden", "oeffentlich"):
            for w in f["Wall"]:
                if w is vorn and typ in ("gastro", "laden"):
                    ladenfront(w, typ)
                else:
                    bunt.fenster(w, rahmen_l, glas_l, tuer_l, 1.0, w is vorn)
        elif typ in ("markt", "halle", "neben", "kirche"):
            breit = {"markt": 7.0, "halle": 3.5, "neben": 2.4, "kirche": 2.0}[typ]
            tor(vorn, breit, glas_l if typ == "markt" else tuer_l)

    def tor(w, breit, liste):
        """Ein Eingang bzw. Tor mittig in der Wand."""
        p = [Vector(q) for q in w[0]]
        nv = sum(((a.cross(b)) for a, b in zip(p, p[1:] + p[:1])), Vector())
        if nv.length < 1e-6:
            return
        nv.normalize()
        u = Vector((-nv.y, nv.x, 0)).normalized()
        us = [q.dot(u) for q in p]
        lang, mid, z0 = max(us) - min(us), (max(us) + min(us)) / 2, min(q.z for q in p)
        hoch = min(2.8, max(q.z for q in p) - z0 - 0.2)
        breit = min(breit, lang * 0.7)
        if hoch < 1.5 or breit < 1:
            return
        ebene = p[0].dot(nv) + 0.08
        liste.append([[tuple(u * a_ + nv * ebene + Vector((0, 0, z_))) for a_, z_ in
                       ((mid - breit / 2, z0), (mid + breit / 2, z0), (mid + breit / 2, z0 + hoch), (mid - breit / 2, z0 + hoch))]])

    markisen = {"gastro": echt.material("mg", "#A8382C", 0.8), "laden": echt.material("ml", "#2F5C73", 0.8)}

    def ladenfront(w, typ):
        """Restaurant und Laden: Schaufenster und Markise unten, Fenster nur darüber."""
        p = [Vector(q) for q in w[0]]
        nv = sum(((a_.cross(b_)) for a_, b_ in zip(p, p[1:] + p[:1])), Vector())
        if nv.length < 1e-6:
            return
        nv.normalize()
        u = Vector((-nv.y, nv.x, 0)).normalized()
        us = [q.dot(u) for q in p]
        lang, mid, z0 = max(us) - min(us), (max(us) + min(us)) / 2, min(q.z for q in p)
        oben = [[], [], []]
        bunt.fenster(w, oben[0], oben[1], oben[2], 1.0, False)
        for liste, teile in ((rahmen_l, oben[0]), (glas_l, oben[1])):
            liste += [t_ for t_ in teile if min(q[2] for q in t_[0]) > z0 + 3.0]
        if lang < 3 or max(q.z for q in p) - z0 < 2.8:
            return
        ebene = p[0].dot(nv)

        def ecke(a_, z_, vor):
            return tuple(u * a_ + nv * (ebene + vor) + Vector((0, 0, z0 + z_)))

        def flaeche(liste, a0, a1, h0, h1, vor):
            liste.append([[ecke(a0, h0, vor), ecke(a1, h0, vor), ecke(a1, h1, vor), ecke(a0, h1, vor)]])

        halb = lang * 0.42
        flaeche(rahmen_l, mid - halb - .12, mid + halb + .12, 0, 2.5, .06)
        flaeche(glas_l, mid - halb, mid - .7, .35, 2.35, .1)
        flaeche(glas_l, mid + .7, mid + halb, .35, 2.35, .1)
        flaeche(tuer_l, mid - .55, mid + .55, 0, 2.3, .11)
        netz("markise", [[[ecke(mid - halb - .3, 3.0, .08), ecke(mid + halb + .3, 3.0, .08),
                           ecke(mid + halb + .3, 2.45, 1.4), ecke(mid - halb - .3, 2.45, 1.4)]]], markisen[typ])

    def wand_fuer(typ):
        if typ in ("markt", "halle", "neben"):
            return z.choice(glatt)
        if typ == "kirche":
            return mauern[0]
        return z.choice(mauern) if z.random() < 0.75 else z.choice(putze)

    for i, (grund, f) in enumerate(haeuser):
        typ, namen = gebaeudetyp.bestimmen(grund, funk, orte)
        haus(i, f, wand_fuer(typ), echt.material(f"dk{i}", dachfarbe(grund, rgb, r), 0.85), typ, grund)
        if namen:
            schilder += [(grund.representative_point(), max(q[2] for rs in f["Roof"] for q in rs[0]), nm, grund.area, typ) for nm in namen]
        if typ != "dach":
            trauf += [rs[0] for rs in f["Roof"]]
    fuss, f = held
    wand_held = mauer(a.wand, "kh") if a.klinker else echt.material("ph", a.wand, 0.95)
    typ, namen = gebaeudetyp.bestimmen(fuss, funk, orte)
    haus("held", f, wand_held, echt.material("dh", a.dach or dachfarbe(fuss, rgb, r), 0.8), typ, fuss)
    print("eigenes Gebäude:", typ, namen, flush=True)
    trauf += [rs[0] for rs in f["Roof"]]
    bunt.kanten("trauf", trauf, 0.11, leiste)
    netz("rahmen", rahmen_l, weiss)
    netz("glas", glas_l, glas)
    netz("tueren", tuer_l, tuer)
    markierung = fuss.buffer(2.0).difference(fuss.buffer(1.45))
    netz("marke", list(echt.flaechen(markierung, 0.15)), echt.material("marke", "#E5303F", 0.5))

    # Bäume: höchste Stellen der Vegetation aus dem Höhenmodell, Farbe aus dem Luftbild
    s = 2 * r / n
    ii, jj = np.nonzero(pflanze & (hoehen > 2.2))
    reihenfolge = np.argsort(-hoehen[ii, jj])
    frei = [h[0].buffer(1.2) for h in haeuser + [held]]
    stamm = echt.material("stamm", "#5B4636")
    kronen, gesetzt = {}, []
    for k in reihenfolge:
        px, py, pz = -r + (jj[k] + .5) * s, r - (ii[k] + .5) * s, float(hoehen[ii[k], jj[k]])
        if math.hypot(px, py) > r - 3 or any(math.dist((px, py), q) < 3.0 for q in gesetzt) or any(g.contains(Point(px, py)) for g in frei):
            continue
        gesetzt.append((px, py))
        stueck = rgb[max(ii[k] - 6, 0):ii[k] + 7, max(jj[k] - 6, 0):jj[k] + 7].reshape(-1, 3)
        c = np.array(z.choice([(112, 138, 84), (128, 150, 90), (96, 126, 82), (142, 156, 96), (104, 132, 92)]))
        key = tuple((c // 22).astype(int))
        if key not in kronen:
            kronen[key] = [krone(echt.material(f"l{len(kronen)}", "#%02X%02X%02X" % tuple(int(v) for v in c), 0.9), len(kronen) * 3 + t) for t in range(2)]
        rad = min(3.6, max(1.0, pz * 0.3))
        hz = min(max((min(pz, 17) - 1.6) / 2, rad * 0.8), rad * 1.7)  # Krone füllt die echte Höhe
        hoch = max(min(pz, 17) - hz, hz + 0.4)
        o = bpy.data.objects.new("baum", z.choice(kronen[key]))
        o.location, o.scale, o.rotation_euler = (px, py, hoch), (rad, rad, hz), (0, 0, z.uniform(0, 6.3))
        bpy.context.collection.objects.link(o)
        netz("stamm", [[[(px - .3, py, 0), (px + .3, py, 0), (px + .3, py, hoch), (px - .3, py, hoch)]],
                       [[(px, py - .3, 0), (px, py + .3, 0), (px, py + .3, hoch), (px, py - .3, hoch)]]], stamm)
    print(f"{len(haeuser) + 1} Gebäude, {len(gesetzt)} Bäume", flush=True)

    szene = bpy.context.scene
    dreh, hoehe = math.radians(a.dreh), math.radians(a.hoehe)
    kam = bpy.data.cameras.new("k")
    kam.type, kam.clip_end = "ORTHO", 6000
    ko = bpy.data.objects.new("k", kam)
    szene.collection.objects.link(ko)
    richtung = Vector((math.sin(dreh) * math.cos(hoehe), -math.cos(dreh) * math.cos(hoehe), math.sin(hoehe)))
    ko.rotation_euler = richtung.to_track_quat("Z", "Y").to_euler()
    szene.camera = ko
    sonne = bpy.data.lights.new("s", "SUN")
    sonne.energy, sonne.angle, sonne.color = 2.2, math.radians(9), (1.0, 0.94, 0.85)
    so = bpy.data.objects.new("s", sonne)
    so.rotation_euler = (math.radians(50), 0, math.radians(a.dreh - 55))
    szene.collection.objects.link(so)
    welt = bpy.data.worlds.new("w")
    welt.use_nodes = True
    hg = welt.node_tree.nodes["Background"]
    hg.inputs["Color"].default_value = (0.86, 0.88, 0.95, 1)
    hg.inputs["Strength"].default_value = 0.65
    szene.world = welt
    szene.render.engine = "CYCLES"
    szene.cycles.samples = 10 if a.vorschau else a.proben
    szene.cycles.use_denoising = True
    szene.render.film_transparent = True
    szene.view_settings.view_transform = "Standard"

    def bild_von(ziel, breite, pixel, endung):
        ko.location = ziel + richtung * 2000
        kam.ortho_scale = breite
        szene.render.resolution_x = szene.render.resolution_y = pixel
        szene.render.filepath = os.path.abspath(a.out + endung)
        bpy.ops.render.render(write_still=True)
        bpy.context.view_layer.update()

    pixel = 1100 if a.vorschau else a.pixel
    bild_von(Vector((0, 0, 0)), 2 * r * 1.04, pixel, "_modell.png")
    spitze = max(q[2] for rs in f["Roof"] for q in rs[0])
    v = world_to_camera_view(szene, ko, Vector((mitte.x, mitte.y, spitze)))
    l, u, re_, ob = fuss.bounds
    bild_von(Vector((mitte.x, mitte.y, spitze * 0.45)), max(math.hypot(re_ - l, ob - u), spitze) * 1.7, pixel // 3, "_lupe.png")
    ko.location, kam.ortho_scale = richtung * 2000, 2 * r * 1.04
    szene.render.resolution_x = szene.render.resolution_y = pixel
    bpy.context.view_layer.update()
    einmal = {}  # jeder Name nur einmal, am größten Gebäude; höchstens acht, die nächsten zuerst
    for p, h_, name, flaeche, typ_ in schilder:
        if name not in einmal or flaeche > einmal[name][3]:
            einmal[name] = (p, h_, name, flaeche, typ_)
    marken = []
    for p, hoehe_, name, _, typ_ in sorted(einmal.values(), key=lambda e: e[0].distance(mitte))[:8]:
        name = gebaeudetyp.kurz(name)
        q = world_to_camera_view(szene, ko, Vector((p.x, p.y, hoehe_ + 1.5)))
        marken.append((q.x * pixel, (1 - q.y) * pixel, name, typ_))
    return v.x * pixel, (1 - v.y) * pixel, pixel, marken


def poster(a, haus):
    hx0, hy0, pixel, marken = haus
    modell = Image.open(a.out + "_modell.png").convert("RGBA")
    links, oben = modell.getbbox()[:2]
    modell = modell.crop(modell.getbbox())
    voll = modell.width
    b = round(pixel * 1.08)
    n = b / 500
    mb = round(470 * n)
    modell = modell.resize((mb, round(modell.height * mb / voll)), Image.LANCZOS)
    mx, my = (b - mb) // 2, round(565 * n) - modell.height
    hx, hy = (mx + (hx0 - links) * mb / voll) / n, (my + (hy0 - oben) * mb / voll) / n
    lx, ly, lr = 250, 140, 82
    ink, rot = farbe("#2E2521"), farbe("#B02E1E")

    def ebene(zeichne, unten=None):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, b, round(b * 1.4))
        c = cairo.Context(s)
        c.scale(n, n)
        zeichne(c)
        s.write_to_png(a.out + "_e.png")
        e = Image.open(a.out + "_e.png").convert("RGBA")
        os.remove(a.out + "_e.png")
        return e

    def grund(c):
        c.set_source_rgb(*farbe("#EDE6DA"))
        c.paint()
        text(c, a.titel, 250, 618, "Cormorant Garamond", 44, ink, True, 2)
        text(c, a.zeile, 250, 647, "Montserrat", 10, rot, True, 3)
        text(c, "Gebäude, Höhen, Luftbild: © GeoBasis-DE / LGLN (CC BY 4.0), verändert · Karte: © OpenStreetMap-Mitwirkende", 250, 684, "Montserrat", 5, ink)

    def zeiger(c):
        c.set_source_rgb(*rot)
        c.set_line_width(1.2)
        c.move_to(lx, ly + lr)
        c.line_to(hx, hy)
        c.stroke()
        c.arc(hx, hy, 2.4, 0, 2 * math.pi)
        c.fill()
        text(c, a.marke, 250, 40, "Montserrat", 11, rot, True, 2.5)

    blatt = ebene(grund)
    blatt.alpha_composite(modell, (mx, my))
    punkt = {"gastro": "#A8382C", "laden": "#2F5C73", "markt": "#2F5C73"}
    art = {"#A8382C": "Restaurant & Café", "#2F5C73": "Geschäft", "#77716A": "Sonstiges"}

    def namen(c):
        belegt, benutzt = [], set()
        c.select_font_face("Montserrat")
        for sx, sy, name, typ_ in sorted(marken, key=lambda m_: m_[1]):
            px_, py_ = (mx + (sx - links) * mb / voll) / n, (my + (sy - oben) * mb / voll) / n
            c.set_font_size(3.2)
            w_ = c.text_extents(name)[2] + 8
            while any(abs(px_ - bx) < (w_ + bw) / 2 and abs(py_ - by) < 6 for bx, by, bw in belegt):
                py_ -= 6
            belegt.append((px_, py_, w_))
            f_ = punkt.get(typ_, "#77716A")
            benutzt.add(f_)
            c.set_source_rgba(*farbe("#FBF8F1"), 0.9)
            c.rectangle(px_ - w_ / 2, py_ - 3.8, w_, 5.4)
            c.fill()
            c.set_source_rgb(*farbe(f_))
            c.arc(px_ - w_ / 2 + 2.8, py_ - 1.1, 1.1, 0, 6.3)
            c.fill()
            text(c, name, px_ + 1.8, py_, "Montserrat", 3.2, ink, True)
        liste = [f_ for f_ in art if f_ in benutzt]
        for i, f_ in enumerate(liste):  # Legende
            lx = 250 + (i - (len(liste) - 1) / 2) * 62
            c.set_source_rgb(*farbe(f_))
            c.set_font_size(4.2)
            halb = c.text_extents(art[f_])[2] / 2
            c.arc(lx - halb - 3, 668.5, 1.4, 0, 6.3)
            c.fill()
            text(c, art[f_], lx + 1, 670, "Montserrat", 4.2, ink)

    blatt.alpha_composite(ebene(namen))
    blatt.alpha_composite(ebene(zeiger))
    # Lupe: derselbe Ausschnitt der Szene, rund zugeschnitten
    d = round(2 * lr * n)
    rund = Image.new("RGBA", (d, d), "#EDE6DA")
    rund.alpha_composite(Image.open(a.out + "_lupe.png").convert("RGBA").resize((d, d), Image.LANCZOS))
    maske = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(maske).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    blatt.paste(rund, (round((lx - lr) * n), round((ly - lr) * n)), maske.resize((d, d), Image.LANCZOS))

    def rand(c):
        c.set_source_rgb(*rot)
        c.set_line_width(2.2)
        c.arc(lx, ly, lr, 0, 2 * math.pi)
        c.stroke()

    blatt.alpha_composite(ebene(rand))
    blatt.convert("RGB").save(a.out + ".jpg", quality=93)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--radius", type=float, default=58)
    p.add_argument("--dreh", type=float, default=35)
    p.add_argument("--hoehe", type=float, default=40)
    p.add_argument("--pixel", type=int, default=3000)
    p.add_argument("--proben", type=int, default=48)
    p.add_argument("--vorschau", action="store_true", help="schnell und klein, für den Kunden beim Bestellen")
    p.add_argument("--wand", default="#9A5544")
    p.add_argument("--klinker", action="store_true")
    p.add_argument("--dach", help="nur wenn das Luftbild nicht passt")
    p.add_argument("--marke", default="HIER WOHNEN WIR")
    p.add_argument("--titel", default="Unser Zuhause")
    p.add_argument("--zeile", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    os.makedirs(args.cache, exist_ok=True)
    os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else "")
    start = time.time()
    poster(args, rendern(args))
    print(f"fertig {args.out}.jpg in {time.time() - start:.0f} s")
