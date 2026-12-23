#!/usr/bin/env python3
"""Kiez in 3D aus dem amtlichen Gebäudemodell (LoD2, Geobasis NRW, Lizenz dl-de/zero-2-0).
Häuser, Höhen und Dachformen sind vermessen; Straßen, Grün und Bäume kommen aus OpenStreetMap.
  python3 haus3d_echt.py --lat 50.9506 --lon 6.9244 --out ../../katalog/konzepte/3d_echt
Braucht: pip install bpy pyproj lxml shapely osmium"""
import argparse
import math
import os
import subprocess

import bpy
import osmium
from bpy_extras.object_utils import world_to_camera_view
from lxml import etree
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from basis import PBF, cairo, text, farbe  # noqa: F401
from PIL import Image

CACHE = os.path.join(PBF, "..", "lod2")
URL = "https://www.opengeodata.nrw.de/produkte/geobasis/3dg/lod2_gml/lod2_gml/LoD2_32_{}_{}_1_NW.gml"
NS = {"bldg": "http://www.opengis.net/citygml/building/1.0", "gml": "http://www.opengis.net/gml"}
UTM = Transformer.from_crs(4326, 25832, always_xy=True)
BREITE = {"primary": 13, "secondary": 11, "tertiary": 10, "residential": 7.5, "living_street": 6.5,
          "unclassified": 7.5, "pedestrian": 6, "service": 3.5, "footway": 1.8, "cycleway": 1.8, "path": 1.5}


def kacheln(x, y, r):
    os.makedirs(CACHE, exist_ok=True)
    for e in range(int((x - r) // 1000), int((x + r) // 1000) + 1):
        for n in range(int((y - r) // 1000), int((y + r) // 1000) + 1):
            f = os.path.join(CACHE, f"{e}_{n}.gml")
            if not os.path.exists(f):
                subprocess.run(["curl", "-sSf", "-o", f + ".teil", URL.format(e, n)], check=True)
                os.replace(f + ".teil", f)
            yield f


def ringe(poly):
    out = []
    for pl in poly.iterfind(".//gml:posList", NS):
        v = [float(t) for t in pl.text.split()]
        out.append([(v[i], v[i + 1], v[i + 2]) for i in range(0, len(v) - 3, 3)])
    return out


def gebaeude(x, y, r):
    """Liste (grundriss, {'Wall'|'Roof': [ringe]}) in Metern um den Mittelpunkt, Boden auf 0."""
    rahmen = box(-r, -r, r, r)
    for datei in kacheln(x, y, r):
        for _, b in etree.iterparse(datei, tag="{%s}Building" % NS["bldg"], huge_tree=True):
            boden, flaechen = [], {"Wall": [], "Roof": []}
            for art in ("Ground", "Wall", "Roof"):
                for s in b.iterfind(".//bldg:%sSurface" % art, NS):
                    for p in s.iterfind(".//gml:Polygon", NS):
                        rs = [[(a - x, c - y, z) for a, c, z in q] for q in ringe(p)]
                        if rs and len(rs[0]) >= 3:
                            (boden if art == "Ground" else flaechen[art]).append(rs)
            b.clear()
            if not boden:
                continue
            fuss = unary_union([Polygon([q[:2] for q in rs[0]]).buffer(0) for rs in boden])
            if fuss.is_empty or not rahmen.contains(fuss):
                continue
            z0 = min(q[2] for rs in boden for q in rs[0])
            yield fuss, {k: [[[(a, c, z - z0) for a, c, z in q] for q in rs] for rs in v] for k, v in flaechen.items()}


def osm(lat, lon, x, y, r):
    d = 0.006
    strassen, gruen, baeume = [], [], []
    datei = os.path.join(PBF, "Koeln.osm.pbf")

    def m(la, lo):
        a, b = UTM.transform(lo, la)
        return a - x, b - y

    fp = osmium.FileProcessor(datei).with_locations()
    for o in fp:
        if o.is_node():
            if o.tags.get("natural") == "tree" and abs(o.location.lat - lat) < d and abs(o.location.lon - lon) < d:
                p = m(o.location.lat, o.location.lon)
                if max(map(abs, p)) < r - 3:
                    baeume.append(p)
        elif o.is_way():
            hw, gr = o.tags.get("highway"), o.tags.get("leisure") or o.tags.get("landuse")
            if not hw and gr not in ("park", "garden", "playground", "grass", "cemetery", "recreation_ground"):
                continue
            try:
                pts = [(n.location.lat, n.location.lon) for n in o.nodes]
            except osmium.InvalidLocationError:
                continue
            if not any(abs(a - lat) < d and abs(b - lon) < d for a, b in pts):
                continue
            q = [m(a, b) for a, b in pts]
            if hw and o.tags.get("tunnel") != "yes" and hw.replace("_link", "") in BREITE:
                strassen.append(LineString(q).buffer(BREITE[hw.replace("_link", "")] / 2))
            elif not hw and len(q) > 3:
                gruen.append(Polygon(q).buffer(0))
    rahmen = box(-r, -r, r, r)
    return unary_union(strassen).intersection(rahmen), unary_union(gruen).intersection(rahmen), baeume


def material(name, hexwert, rau=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in farbe(hexwert)]
    s.inputs["Base Color"].default_value = (*lin, 1)
    s.inputs["Roughness"].default_value = rau
    return m


def netz(name, polys, mat):
    """polys: Liste von Polygonen, je Liste von 3D-Ringen (außen zuerst)."""
    ecken, dreiecke = [], []
    for rs in polys:
        alle = [Vector(p) for q in rs for p in q]
        n = len(ecken)
        try:
            tri = tessellate_polygon([[Vector(p) for p in q] for q in rs])
        except ValueError:
            continue
        ecken += alle
        dreiecke += [[n + i for i in t] for t in tri]
    me = bpy.data.meshes.new(name)
    me.from_pydata(ecken, [], dreiecke)
    me.materials.append(mat)
    bpy.context.collection.objects.link(bpy.data.objects.new(name, me))


def flaechen(g, z):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and not p.is_empty:
            yield [[(a, b, z) for a, b in list(q.coords)[:-1]] for q in [p.exterior, *p.interiors]]


def rendern(a):
    x, y = UTM.transform(a.lon, a.lat)
    r = a.radius
    haeuser = list(gebaeude(x, y, r))
    strassen, gruen, baeume = osm(a.lat, a.lon, x, y, r)
    ziel = Point(0, 0)
    held = min(range(len(haeuser)), key=lambda i: haeuser[i][0].distance(ziel) - min(haeuser[i][0].area, 150) / 40)
    print(f"{len(haeuser)} Gebäude, {len(baeume)} Bäume", flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    wand, dach = material("wand", "#E9E0D0"), material("dach", "#8F5F4C")
    hw, hd = material("hw", "#E0321C", 0.5), material("hd", "#E8462C", 0.5)
    boden, weg = material("boden", "#C9BFAD"), material("weg", "#EDE8DD")
    park, laub = material("park", "#93A477"), material("laub", "#62784A")
    sockel = material("sockel", "#B6A893")
    for i, (_, f) in enumerate(haeuser):
        netz(f"w{i}", f["Wall"], hw if i == held else wand)
        netz(f"d{i}", f["Roof"], hd if i == held else dach)
    ecken = [(-r, -r), (r, -r), (r, r), (-r, r)]
    netz("platte", [[[(a_, b, 0) for a_, b in ecken]]], boden)
    for p, q in zip(ecken, ecken[1:] + ecken[:1]):
        netz("kante", [[[(*p, 0), (*q, 0), (*q, -12), (*p, -12)]]], sockel)
    netz("strassen", list(flaechen(strassen, 0.12)), weg)
    netz("park", list(flaechen(gruen.difference(strassen), 0.08)), park)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    krone = bpy.context.object
    for v in krone.data.vertices:
        v.co *= 1 + 0.18 * math.sin(7 * v.co.x + 3) * math.sin(5 * v.co.y + 1) * math.sin(6 * v.co.z)
    krone.data.materials.append(laub)
    bpy.context.collection.objects.unlink(krone)
    fuesse = unary_union([h[0] for h in haeuser])
    for i, p in enumerate(baeume):
        if fuesse.distance(Point(p)) < 1:
            continue
        o = bpy.data.objects.new(f"baum{i}", krone.data)
        s = 2.4 + (i * 37 % 10) / 10
        o.location, o.scale = (*p, s * 1.25), (s, s, s * 1.15)
        bpy.context.collection.objects.link(o)

    szene = bpy.context.scene
    dreh, hoehe = math.radians(a.dreh), math.radians(52)
    kam = bpy.data.cameras.new("k")
    kam.type = "ORTHO"
    kam.ortho_scale = 2 * r * (abs(math.cos(dreh)) + abs(math.sin(dreh))) * 1.02
    k = bpy.data.objects.new("k", kam)
    szene.collection.objects.link(k)
    richtung = Vector((math.sin(dreh) * math.cos(hoehe), -math.cos(dreh) * math.cos(hoehe), math.sin(hoehe)))
    k.location = richtung * 2000
    k.rotation_euler = richtung.to_track_quat("Z", "Y").to_euler()
    kam.clip_end = 6000
    szene.camera = k
    sonne = bpy.data.lights.new("s", "SUN")
    sonne.energy, sonne.angle, sonne.color = 2.3, math.radians(3), (1.0, 0.93, 0.83)
    so = bpy.data.objects.new("s", sonne)
    so.rotation_euler = (math.radians(48), 0, math.radians(a.dreh - 55))
    szene.collection.objects.link(so)
    welt = bpy.data.worlds.new("w")
    welt.use_nodes = True
    hg = welt.node_tree.nodes["Background"]
    hg.inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
    hg.inputs["Strength"].default_value = 0.42
    szene.world = welt
    szene.render.engine = "CYCLES"
    szene.cycles.samples = a.proben
    szene.cycles.use_denoising = True
    szene.render.film_transparent = True
    szene.view_settings.view_transform = "Standard"
    szene.render.resolution_x = szene.render.resolution_y = a.pixel
    szene.render.filepath = os.path.abspath(a.out + "_modell.png")
    bpy.ops.render.render(write_still=True)
    fuss, f = haeuser[held]
    spitze = max(q[2] for rs in f["Roof"] for q in rs[0])
    bpy.context.view_layer.update()
    v = world_to_camera_view(szene, k, Vector((fuss.centroid.x, fuss.centroid.y, spitze)))
    return v.x * a.pixel, (1 - v.y) * a.pixel


def poster(a, haus):
    """Modell freigestellt auf das Posterblatt (50 x 70) setzen."""
    modell = Image.open(a.out + "_modell.png").convert("RGBA")
    links, oben = modell.getbbox()[:2]
    modell = modell.crop(modell.getbbox())
    voll = modell.width
    b = round(a.pixel * 1.08)
    h = round(b * 1.4)
    u = b / 500
    mb = round(462 * u)
    modell = modell.resize((mb, round(modell.height * mb / modell.width)), Image.LANCZOS)
    mx, my = (b - mb) // 2, max(0, round(getattr(a, 'mitte', 280) * u) - modell.height // 2)
    hx, hy = (mx + (haus[0] - links) * mb / voll) / u, (my + (haus[1] - oben) * mb / voll) / u
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, b, h)
    c = cairo.Context(s)
    c.scale(u, u)
    c.set_source_rgb(*farbe("#EDE6DA"))
    c.paint()
    ink, rot = farbe("#2E2521"), farbe("#B02E1E")
    text(c, a.titel, 250, 608, "Cormorant Garamond", 46, ink, True, 2)
    text(c, a.zeile, 250, 638, "Montserrat", 10, rot, True, 3)
    text(c, getattr(a, "quelle", "Gebäude: © Geobasis NRW (dl-de/zero-2-0) · Karte: © OpenStreetMap-Mitwirkende"), 250, 684, "Montserrat", 5, ink)
    s.write_to_png(a.out + ".png")
    blatt = Image.open(a.out + ".png").convert("RGBA")
    blatt.alpha_composite(modell, (mx, my))
    blatt.save(a.out + ".png")
    s = cairo.ImageSurface.create_from_png(a.out + ".png")
    c = cairo.Context(s)
    c.scale(u, u)
    c.set_source_rgb(*rot)
    c.set_line_width(1.1)
    c.move_to(hx, hy - 1)
    c.line_to(hx, 52)
    c.stroke()
    c.arc(hx, hy - 1, 2.6, 0, 2 * math.pi)
    c.fill()
    text(c, a.marke, hx, 43, "Montserrat", 11, rot, True, 2.5)
    s.write_to_png(a.out + ".png")
    blatt = Image.open(a.out + ".png")
    blatt.convert("RGB").save(a.out + ".jpg", quality=93)
    os.remove(a.out + ".png")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--radius", type=float, default=140)
    p.add_argument("--dreh", type=float, default=40)
    p.add_argument("--pixel", type=int, default=1800)
    p.add_argument("--proben", type=int, default=48)
    p.add_argument("--marke", default="HIER WOHNEN WIR")
    p.add_argument("--titel", default="Unser Kiez")
    p.add_argument("--zeile", default="EHRENFELD · KÖLN")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    poster(args, rendern(args))
    print("fertig", args.out + ".jpg")
