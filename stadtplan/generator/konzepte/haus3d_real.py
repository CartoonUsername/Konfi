#!/usr/bin/env python3
"""Realistisches Kiez-Modell (Niedersachsen): Luftbild (DOP20) auf Dächern und Boden, Hausformen aus LoD2,
Bäume aus den Höhendaten. Wandfarben stehen in keinem Datensatz: die wählt der Kunde.
  python3 haus3d_real.py --lat .. --lon .. --zeile "STRASSE · ORT" --cache /pfad --out /pfad/poster [--vorschau]
  eigenes Haus: --wand "#9A5544" --klinker  bzw.  --wand "#EDE6D6"   (optional --dach "#5A4A48")"""
import argparse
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

import haus3d_bunt as bunt
import haus3d_echt as echt
from basis import cairo, farbe, text
from haus3d_nds import LOD, laden, raster, stac

KLINKER = ["#9A5544", "#8C4A3C", "#A9654C", "#7E4E45"]
PUTZ = ["#E9E2D3", "#DCD3C0", "#F2EEE4", "#CFC6B6"]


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


def krone(mat, seed):
    """Eine Krone aus vielen kleinen, unregelmäßigen Laubballen."""
    z = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    o = bpy.context.object
    roh = [v.co.copy() for v in o.data.vertices]
    fl = [list(p.vertices) for p in o.data.polygons]
    bpy.data.objects.remove(o)
    ecken, flaechen = [], []
    for _ in range(46):
        while True:
            c = Vector((z.uniform(-1, 1), z.uniform(-1, 1), z.uniform(-1, 1)))
            if 0.35 < c.length < 1:
                break
        c *= 0.82
        rad, n = z.uniform(0.2, 0.34), len(ecken)
        ecken += [c + v * rad * z.uniform(0.6, 1.35) for v in roh]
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
    alle = list(echt.gebaeude(x, y, a.radius + 90))
    drin = [h for h in alle if h[0].distance(Point(0, 0)) < a.radius - 4]  # alles, was in den Kreis ragt
    r = max([a.radius] + [math.hypot(*c) + 2 for h in drin for g in getattr(h[0], "geoms", [h[0]]) for c in g.exterior.coords])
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
    bild = Image.fromarray(rgb).resize((2048, 2048), Image.BICUBIC).filter(ImageFilter.SMOOTH)
    bild = ImageEnhance.Color(ImageEnhance.Brightness(bild).enhance(1.08)).enhance(1.25)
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

    def haus(i, f, wand_mat, dach_mat):
        uv_setzen(netz(f"w{i}", f["Wall"], wand_mat), wand_uv)
        dach = netz(f"d{i}", f["Roof"], dach_mat or luft)
        if dach_mat is None:
            uv_setzen(dach, boden_uv)
        tw = bunt.laengste(f["Wall"])
        for w in f["Wall"]:
            bunt.fenster(w, rahmen_l, glas_l, tuer_l, 1.0, w is tw)

    for i, (_, f) in enumerate(haeuser):
        haus(i, f, z.choice(mauern) if z.random() < 0.75 else z.choice(putze), None)
        trauf += [rs[0] for rs in f["Roof"]]
    fuss, f = held
    wand_held = mauer(a.wand, "kh") if a.klinker else echt.material("ph", a.wand, 0.95)
    haus("held", f, wand_held, echt.material("dh", a.dach, 0.8) if a.dach else None)
    trauf += [rs[0] for rs in f["Roof"]]
    bunt.kanten("trauf", trauf, 0.07, leiste)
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
        c = np.clip(np.median(stueck, axis=0) * 0.45 + np.array(z.choice([(48, 66, 30), (58, 74, 34), (40, 58, 30)])), 25, 190)
        key = tuple((c // 22).astype(int))
        if key not in kronen:
            kronen[key] = [krone(echt.material(f"l{len(kronen)}", "#%02X%02X%02X" % tuple(int(v) for v in c), 0.9), len(kronen) * 3 + t) for t in range(2)]
        rad = min(3.8, max(1.1, pz * 0.33))
        hoch = max(min(pz, 18) - rad, rad * 0.8 + 0.6)
        o = bpy.data.objects.new("baum", z.choice(kronen[key]))
        o.location, o.scale, o.rotation_euler = (px, py, hoch), (rad, rad, rad * 1.1), (0, 0, z.uniform(0, 6.3))
        bpy.context.collection.objects.link(o)
        netz("stamm", [[[(px - .2, py, 0), (px + .2, py, 0), (px + .2, py, hoch), (px - .2, py, hoch)]],
                       [[(px, py - .2, 0), (px, py + .2, 0), (px, py + .2, hoch), (px, py - .2, hoch)]]], stamm)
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
    sonne.energy, sonne.angle, sonne.color = 2.6, math.radians(2), (1.0, 0.93, 0.82)
    so = bpy.data.objects.new("s", sonne)
    so.rotation_euler = (math.radians(50), 0, math.radians(a.dreh - 55))
    szene.collection.objects.link(so)
    welt = bpy.data.worlds.new("w")
    welt.use_nodes = True
    hg = welt.node_tree.nodes["Background"]
    hg.inputs["Color"].default_value = (0.7, 0.8, 1.0, 1)
    hg.inputs["Strength"].default_value = 0.5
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
    bild_von(Vector((0, 0, 0)), 2 * r * 1.03, pixel, "_modell.png")
    spitze = max(q[2] for rs in f["Roof"] for q in rs[0])
    v = world_to_camera_view(szene, ko, Vector((mitte.x, mitte.y, spitze)))
    l, u, re_, ob = fuss.bounds
    bild_von(Vector((mitte.x, mitte.y, spitze * 0.45)), max(math.hypot(re_ - l, ob - u), spitze) * 1.7, pixel // 3, "_lupe.png")
    return v.x * pixel, (1 - v.y) * pixel, pixel


def poster(a, haus):
    hx0, hy0, pixel = haus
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
        text(c, "Gebäude, Höhen, Luftbild: © GeoBasis-DE / LGLN (CC BY 4.0), verändert", 250, 684, "Montserrat", 5, ink)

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
