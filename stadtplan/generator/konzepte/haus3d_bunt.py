#!/usr/bin/env python3
"""Kiez in 3D als freundlich-buntes Modell, rund.
Hausformen aus dem amtlichen LoD2, Bäume und Wiesen aus den Grünflächen des 3D-Mesh NRW, Straßen aus OSM.
Farben und Fenster sind illustriert, das eigene Haus steht vergrößert in Korall.
  python3 haus3d_bunt.py --lat 50.9506 --lon 6.9244 --out /pfad/poster"""
import argparse
import io
import math
import os
import random

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image
from shapely.affinity import scale as strecken
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

import haus3d_echt as echt
import haus3d_foto as foto
import mesh_nrw

WAENDE = ["#F8DFA9", "#C4DFC9", "#BFD9EE", "#FBEDB9", "#DCD0EE", "#FDF5E6", "#F6D3B5", "#D5E6B8", "#CDE7E4"]
DAECHER = ["#D9B38C", "#E3C07A", "#8FA3BF", "#A8978C", "#7FAAA3", "#C2B299"]
LAUB = ["#7FB069", "#98C379", "#5E9C6B", "#B5CF6B", "#6FAE83"]


def gruen_aus_mesh(x, y, r):
    """Punkte (x, y, höhe über Straße) überall dort, wo das Luftbild grün ist."""
    s = mesh_nrw.Slpk(foto.PAKET, os.path.join(foto.CACHE, foto.PAKET[:-5]))
    knoten = foto.blaetter(s, x, y, r)
    geo = s.viele([f"nodes/{n['mesh']['geometry']['resource']}/geometries/0.bin.gz" for n in knoten])
    tex = s.viele([f"nodes/{n['mesh']['material']['resource']}/textures/0.jpg" for n in knoten])
    punkte, gruen = [], []
    for n, g, t in zip(knoten, geo, tex):
        anzahl = int.from_bytes(g[:4], "little")
        nf = anzahl // 3
        pos = np.frombuffer(g, "<f4", nf * 9, 8).reshape(-1, 3, 3).mean(axis=1) + np.array(n["obb"]["center"]) - [x, y, 0]
        uv = np.frombuffer(g, "<f4", nf * 6, 8 + anzahl * 12).reshape(-1, 3, 2).mean(axis=1)
        bild = np.asarray(Image.open(io.BytesIO(t)).convert("RGB"), np.float32)
        hh, bb = bild.shape[:2]
        f = bild[np.clip((uv[:, 1] * hh).astype(int), 0, hh - 1), np.clip((uv[:, 0] * bb).astype(int), 0, bb - 1)]
        punkte.append(pos)
        gruen.append((f[:, 1] > f[:, 0] * 1.05) & (f[:, 1] > f[:, 2] * 1.04))
    p, g = np.concatenate(punkte), np.concatenate(gruen)
    innen = np.hypot(p[:, 0], p[:, 1]) < r
    p, g = p[innen], g[innen]
    p[:, 2] -= np.percentile(p[:, 2], 3)
    return p[g]


def fenster(wand, rahmen_liste, glas_liste, tuer_liste, k):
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
            if etage == 0 and i == spalten // 2:
                viereck(tuer_liste, um, min(zs), 1.2 * k, 2.3 * k, 0.07)
                continue
            viereck(rahmen_liste, um, z - 0.14 * k, 1.28 * k, 1.68 * k, 0.05)
            viereck(glas_liste, um, z, 1.0 * k, 1.4 * k, 0.09)
        etage += 1


def rendern(a):
    x, y = echt.UTM.transform(a.lon, a.lat)
    r = a.radius
    zufall = random.Random(7)
    alle = list(echt.gebaeude(x, y, r + 30))
    held = min(alle, key=lambda h: h[0].distance(Point(0, 0)) - min(h[0].area, 150) / 40)
    kreis = Point(0, 0).buffer(r - 2, 90)
    mitte = held[0].centroid
    gross = strecken(held[0], a.gross, a.gross, origin=mitte)
    haeuser = [h for h in alle if h is not held and kreis.contains(h[0]) and h[0].intersection(gross).area < 0.25 * h[0].area]
    strassen, _, _ = echt.osm(a.lat, a.lon, x, y, r)
    rund = Point(0, 0).buffer(r - 1, 90)
    strassen = strassen.intersection(rund)
    fuesse = unary_union([h[0] for h in haeuser] + [gross])
    gruen = gruen_aus_mesh(x, y, r - 2)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = echt.material
    waende = [m(f"w{i}", c) for i, c in enumerate(WAENDE)]
    daecher = [m(f"d{i}", c) for i, c in enumerate(DAECHER)]
    weiss, glas, tuer = m("weiss", "#FFFCF5"), m("glas", "#5E7F9E", 0.25), m("tuer", "#8A5A44")
    rahmen_l, glas_l, tuer_l = [], [], []
    for i, (_, f) in enumerate(haeuser):
        w, d = zufall.randrange(len(waende)), zufall.randrange(len(daecher))
        echt.netz(f"w{i}", f["Wall"], waende[w])
        echt.netz(f"d{i}", f["Roof"], daecher[d])
        for wand in f["Wall"]:
            fenster(wand, rahmen_l, glas_l, tuer_l, 1.0)

    k = a.gross

    def gr(rs):
        return [[((px - mitte.x) * k + mitte.x, (py - mitte.y) * k + mitte.y, pz * k) for px, py, pz in q] for q in rs]

    _, f = held
    echt.netz("hw", [gr(p) for p in f["Wall"]], m("hw", "#FF7F6E", 0.6))
    echt.netz("hd", [gr(p) for p in f["Roof"]], m("hd", "#E5484D", 0.6))
    for wand in f["Wall"]:
        fenster(gr(wand), rahmen_l, glas_l, tuer_l, k)
    echt.netz("rahmen", rahmen_l, weiss)
    echt.netz("glas", glas_l, glas)
    echt.netz("tueren", tuer_l, tuer)

    def scheibe(name, radius, oben, unten, mat_o, mat_s):
        ring = [(radius * math.cos(t), radius * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 181)[:-1]]
        echt.netz(name, [[[(a_, b, oben) for a_, b in ring]]], mat_o)
        echt.netz(name + "r", [[[(*p, oben), (*q, oben), (*q, unten), (*p, unten)]] for p, q in zip(ring, ring[1:] + ring[:1])], mat_s)

    scheibe("boden", r, 0, -3, m("boden", "#EBE0C8"), m("erde", "#C9A57B"))
    scheibe("sockel", r, -3, -8, m("erde2", "#A87F5A"), m("erde3", "#A87F5A"))
    echt.netz("strassen", list(echt.flaechen(strassen, 0.14)), m("asphalt", "#FBF7EE"))

    wiese = gruen[gruen[:, 2] < 1.5]
    zellen = {(int(px // 2), int(py // 2)) for px, py, _ in wiese}
    flecken = unary_union([Point(i * 2 + 1, j * 2 + 1).buffer(1.7, 4) for i, j in zellen]).intersection(rund)
    echt.netz("wiese", list(echt.flaechen(flecken.difference(strassen).difference(fuesse), 0.08)), m("wiese", "#B9D98F"))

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
    frei = fuesse.buffer(1.2)
    baeume = {}
    for px, py, pz in gruen[gruen[:, 2] > 3]:
        key = (int(px // 3.6), int(py // 3.6))
        baeume.setdefault(key, []).append(pz)
    anzahl = 0
    for (i, j), hoehen in baeume.items():
        if len(hoehen) < 6:
            continue
        px, py = i * 3.6 + 1.8 + zufall.uniform(-.8, .8), j * 3.6 + 1.8 + zufall.uniform(-.8, .8)
        if frei.contains(Point(px, py)) or math.hypot(px, py) > r - 3:
            continue
        hoch = min(float(np.percentile(hoehen, 80)), 8.5)
        s = zufall.uniform(1.9, 2.8)
        z = max(hoch - s, s + 1)
        o = bpy.data.objects.new("baum", kronen[zufall.randrange(len(kronen))])
        o.location, o.scale = (px, py, z), (s, s, s * 1.15)
        bpy.context.collection.objects.link(o)
        echt.netz("stamm", [[[(px - .45, py, 0), (px + .45, py, 0), (px + .45, py, z), (px - .45, py, z)]],
                            [[(px, py - .45, 0), (px, py + .45, 0), (px, py + .45, z), (px, py - .45, z)]]], stamm)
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
    spitze = k * max(q[2] for rs in f["Roof"] for q in rs[0])
    bpy.context.view_layer.update()
    v = world_to_camera_view(szene, ko, Vector((mitte.x, mitte.y, spitze)))
    return v.x * a.pixel, (1 - v.y) * a.pixel


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--radius", type=float, default=85)
    p.add_argument("--gross", type=float, default=1.4, help="Vergrößerung des eigenen Hauses")
    p.add_argument("--dreh", type=float, default=35)
    p.add_argument("--hoehe", type=float, default=40)
    p.add_argument("--pixel", type=int, default=2400)
    p.add_argument("--proben", type=int, default=48)
    p.add_argument("--marke", default="HIER WOHNEN WIR")
    p.add_argument("--titel", default="Unser Kiez")
    p.add_argument("--zeile", default="EHRENFELD · KÖLN")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    args.mitte = 305
    args.quelle = "Gebäude und Luftbilder: © Geobasis NRW (dl-de/zero-2-0) · Karte: © OpenStreetMap-Mitwirkende"
    echt.poster(args, rendern(args))
    print("fertig", args.out + ".jpg")
