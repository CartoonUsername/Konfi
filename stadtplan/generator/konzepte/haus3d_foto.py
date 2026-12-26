#!/usr/bin/env python3
"""Kiez in 3D fotorealistisch: 3D-Mesh NRW (Geobasis NRW, Befliegung 2025) statt gezeichneter Häuser.
  python3 haus3d_foto.py --lat 50.9506 --lon 6.9244 --out /pfad/poster
Braucht: pip install bpy pyproj numpy pillow (und für das rote Haus: lxml shapely)"""
import argparse
import math
import os

import bpy
import bmesh  # erst nach bpy verfügbar
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image, ImageChops, ImageEnhance, ImageFilter
from shapely import contains_xy
from shapely.geometry import Point
from shapely.ops import unary_union

import haus3d_echt as echt
import mesh_nrw
from basis import PBF

PAKET = "Mesh_KB1450T12_nw_2025.slpk"  # Köln (Teilgebiet 1450 T12); andere Orte: MeshAktuell.geojson in mesh_meta.zip
CACHE = os.path.join(PBF, "..", "mesh")


def halbe_ausdehnung(obb):
    x, y, z, w = obb["quaternion"]
    m = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return np.abs(m) @ np.array(obb["halfSize"])


def blaetter(s, x, y, r):
    """Alle Knoten der feinsten Stufe, die das Quadrat berühren."""
    seiten, offen, out = {}, [0], []
    while offen:
        i = offen.pop()
        nr = i // 64
        if nr not in seiten:
            seiten[nr] = {n["index"]: n for n in s.json(f"nodepages/{nr}.json.gz")["nodes"]}
        n = seiten[nr][i]
        h = halbe_ausdehnung(n["obb"])
        c = n["obb"]["center"]
        if abs(c[0] - x) > r + h[0] or abs(c[1] - y) > r + h[1]:
            continue
        if n.get("children"):
            offen.extend(n["children"])
        elif "mesh" in n:
            out.append(n)
    return out


def foto_material(datei, ton=None):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bild = nt.nodes.new("ShaderNodeTexImage")
    bild.image = bpy.data.images.load(datei)
    bild.extension = "EXTEND"
    licht = nt.nodes.new("ShaderNodeEmission")
    aus = nt.nodes.new("ShaderNodeOutputMaterial")
    quelle = bild.outputs["Color"]
    if not ton:  # Umgebung entsättigt und heller, damit das eigene Haus heraussticht
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.34
        hsv.inputs["Value"].default_value = 0.98
        nt.links.new(quelle, hsv.inputs["Color"])
        quelle = hsv.outputs["Color"]
    if ton:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MIX"
        mix.inputs[0].default_value = 0.72
        nt.links.new(quelle, mix.inputs[6])
        mix.inputs[7].default_value = ton
        quelle = mix.outputs[2]
    nt.links.new(quelle, licht.inputs["Color"])
    nt.links.new(licht.outputs[0], aus.inputs["Surface"])
    return m


def rendern(a):
    x, y = echt.UTM.transform(a.lon, a.lat)
    r = a.radius
    s = mesh_nrw.Slpk(PAKET, os.path.join(CACHE, PAKET[:-5]))
    knoten = blaetter(s, x, y, r)
    print(f"{len(knoten)} Kacheln des Fotomodells", flush=True)
    geo = s.viele([f"nodes/{n['mesh']['geometry']['resource']}/geometries/0.bin.gz" for n in knoten])
    tex = s.viele([f"nodes/{n['mesh']['material']['resource']}/textures/0.jpg" for n in knoten])

    haus = None
    if not a.ohne_haus:
        haeuser = list(echt.gebaeude(x, y, 60))
        fuss = min(haeuser, key=lambda h: h[0].distance(Point(0, 0)) - min(h[0].area, 150) / 40)[0]
        haus = fuss.buffer(0.7)

    # Häuser, die über den Kreisrand ragen, ganz weglassen: am Rand stehen nur vollständige Häuser
    kreis = Point(0, 0).buffer(r - 0.5, 90)
    weg = unary_union([h[0].buffer(1.3) for h in echt.gebaeude(x, y, r + 60) if h[0].intersects(Point(0, 0).buffer(r + 2)) and not kreis.contains(h[0])])

    teile = []
    for n, g, t in zip(knoten, geo, tex):
        anzahl = int.from_bytes(g[:4], "little")
        pos = np.frombuffer(g, "<f4", anzahl * 3, 8).reshape(-1, 3).astype(np.float64)
        uv = np.frombuffer(g, "<f4", anzahl * 2, 8 + anzahl * 12).reshape(-1, 2)
        pos = pos + np.array(n["obb"]["center"]) - np.array([x, y, 0])
        teile.append((pos, uv, t))
    innen = np.concatenate([p[np.hypot(p[:, 0], p[:, 1]) < r, 2] for p, _, _ in teile])
    ecken_zahl = 120
    normalen = [Vector((math.cos(2 * math.pi * i / ecken_zahl), math.sin(2 * math.pi * i / ecken_zahl), 0)) for i in range(ecken_zahl)]
    nmat = np.array([n[:2] for n in normalen])
    boden = float(np.percentile(innen, 3))
    sockel = float(innen.min()) - boden - 9

    bpy.ops.wm.read_factory_settings(use_empty=True)
    erde = bpy.data.materials.new("erde")
    erde.use_nodes = True
    nt = erde.node_tree
    nt.nodes.clear()
    em, aus = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], aus.inputs["Surface"])
    em.inputs["Color"].default_value = (0.55, 0.47, 0.36, 1)
    waende = []
    for i in range(ecken_zahl):  # Schnittfläche je nach Richtung heller oder dunkler, wie bei einem runden Sockel
        w_ = erde.copy()
        hell = 0.62 + 0.38 * (0.5 + 0.5 * math.cos(2 * math.pi * i / ecken_zahl - math.radians(200)))
        w_.node_tree.nodes[em.name].inputs["Color"].default_value = (0.55 * hell, 0.47 * hell, 0.36 * hell, 1)
        waende.append(w_)
    spitze = 0.0
    texdir = os.path.join(CACHE, "tex")
    os.makedirs(texdir, exist_ok=True)
    for i, (pos, uv, t) in enumerate(teile):
        pos = pos - np.array([0, 0, boden])
        datei = os.path.join(texdir, f"{knoten[i]['index']}.jpg")
        with open(datei, "wb") as f:
            f.write(t)
        nf = len(pos) // 3
        dreiecke = pos[: nf * 3].reshape(-1, 3, 3)
        mitte = dreiecke.mean(axis=1)
        bleibt = ~(contains_xy(weg, mitte[:, 0], mitte[:, 1]) & (mitte[:, 2] > 1.2))
        pos = dreiecke[bleibt].reshape(-1, 3)
        uv = uv[: nf * 3].reshape(-1, 3, 2)[bleibt].reshape(-1, 2)
        nf = len(pos) // 3
        if not nf:
            continue
        me = bpy.data.meshes.new("k")
        me.from_pydata(pos.tolist(), [], np.arange(nf * 3).reshape(-1, 3).tolist())
        ebene = me.uv_layers.new()
        uvb = uv[: nf * 3].copy()
        uvb[:, 1] = 1 - uvb[:, 1]
        ebene.data.foreach_set("uv", uvb.ravel())
        me.materials.append(foto_material(datei))
        if haus is not None:
            mitte = pos[: nf * 3].reshape(-1, 3, 3).mean(axis=1)
            drin = contains_xy(haus, mitte[:, 0], mitte[:, 1]) & (mitte[:, 2] > 1.5)
            if drin.any():
                me.materials.append(foto_material(datei, (0.8, 0.01, 0.0, 1)))
                me.polygons.foreach_set("material_index", drin.astype(np.int32))
                spitze = max(spitze, float(mitte[drin, 2].max()))
        # sauber am Quadrat abschneiden und darunter eine Schnittfläche wie bei einem Modell ziehen
        bm = bmesh.new()
        bm.from_mesh(me)
        if np.hypot(pos[:, 0], pos[:, 1]).max() > r * math.cos(math.pi / ecken_zahl):
            for normale in normalen:
                if (pos[:, :2] @ np.array(normale[:2])).max() > r:
                    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
                    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=normale * r, plane_no=normale, clear_outer=True)
        kanten = []
        for e in bm.edges:
            if not e.is_boundary:
                continue
            p, q = e.verts[0].co, e.verts[1].co
            dp, dq = nmat @ np.array(p[:2]), nmat @ np.array(q[:2])
            treffer = np.nonzero((np.abs(dp - r) < 0.01) & (np.abs(dq - r) < 0.01))[0]
            if len(treffer):
                kanten.append((int(treffer[0]), tuple(p), tuple(q)))
        bm.to_mesh(me)
        bm.free()
        bpy.context.collection.objects.link(bpy.data.objects.new("k", me))
        if kanten:
            w = bpy.data.meshes.new("w")
            # Schnittfläche bis zur Oberkante, damit angeschnittene Häuser nicht hohl wirken
            ecken = [v for _, p, q in kanten for v in ((p[0], p[1], min(p[2], 0.8)), (q[0], q[1], min(q[2], 0.8)),
                                                       (q[0], q[1], sockel), (p[0], p[1], sockel))]
            w.from_pydata(ecken, [], [(j, j + 1, j + 2, j + 3) for j in range(0, len(ecken), 4)])
            for w_ in waende:
                w.materials.append(w_)
            w.polygons.foreach_set("material_index", np.array([k[0] for k in kanten], np.int32))
            bpy.context.collection.objects.link(bpy.data.objects.new("w", w))

    scheibe = bpy.data.meshes.new("b")
    scheibe.from_pydata([(r * math.cos(2 * math.pi * i / ecken_zahl - math.pi / ecken_zahl) * 0.999,
                          r * math.sin(2 * math.pi * i / ecken_zahl - math.pi / ecken_zahl) * 0.999, -0.6) for i in range(ecken_zahl)],
                        [], [list(range(ecken_zahl))])
    scheibe.materials.append(erde)
    bpy.context.collection.objects.link(bpy.data.objects.new("b", scheibe))

    szene = bpy.context.scene
    dreh, hoehe = math.radians(a.dreh), math.radians(a.hoehe)
    kam = bpy.data.cameras.new("k")
    kam.type = "ORTHO"
    kam.ortho_scale = 2 * r * 1.04
    kam.clip_end = 6000
    k = bpy.data.objects.new("k", kam)
    szene.collection.objects.link(k)
    richtung = Vector((math.sin(dreh) * math.cos(hoehe), -math.cos(dreh) * math.cos(hoehe), math.sin(hoehe)))
    k.location = richtung * 2000
    k.rotation_euler = richtung.to_track_quat("Z", "Y").to_euler()
    szene.camera = k
    szene.render.engine = "CYCLES"
    szene.cycles.samples = a.proben
    szene.render.film_transparent = True
    szene.view_settings.view_transform = "Standard"
    szene.render.resolution_x = szene.render.resolution_y = a.pixel
    szene.render.filepath = os.path.abspath(a.out + "_modell.png")
    bpy.ops.render.render(write_still=True)
    bild = Image.open(a.out + "_modell.png").convert("RGBA")
    maske = None
    if haus is not None:
        schwarz, weiss = bpy.data.materials.new("s"), bpy.data.materials.new("w")
        for mat, wert in ((schwarz, 0), (weiss, 1)):
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            em, aus = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
            em.inputs["Color"].default_value = (wert, wert, wert, 1)
            nt.links.new(em.outputs[0], aus.inputs["Surface"])
        for o in bpy.context.collection.objects:
            if o.type == "MESH":
                hat_haus = o.name.startswith("k") and len(o.data.materials) > 1
                o.data.materials[0] = schwarz
                for j in range(1, len(o.data.materials)):
                    o.data.materials[j] = weiss if hat_haus else schwarz
        szene.render.filepath = os.path.abspath(a.out + "_maske.png")
        bpy.ops.render.render(write_still=True)
        maske = Image.open(a.out + "_maske.png").convert("L").point(lambda v: 255 if v > 90 else 0)
    alpha = bild.getchannel("A")
    rgb = ImageEnhance.Contrast(bild.convert("RGB")).enhance(1.12)
    rgb = ImageEnhance.Color(rgb).enhance(1.12)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.3)
    if maske is not None and maske.getbbox():
        l, o, re_, u = maske.getbbox()
        kasten = (max(l - 80, 0), max(o - 80, 0), min(re_ + 80, a.pixel), min(u + 80, a.pixel))
        klein = maske.crop(kasten).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
        aussen = klein.filter(ImageFilter.MaxFilter(int(a.pixel / 200) | 1))
        rand = klein.filter(ImageFilter.MaxFilter(int(a.pixel / 450) | 1))
        schein = aussen.filter(ImageFilter.GaussianBlur(a.pixel / 180))
        ausschnitt = rgb.crop(kasten)
        haus_bild = ausschnitt.copy()
        ausschnitt.paste((255, 70, 40), (0, 0), schein.point(lambda v: int(v * 0.85)))
        ausschnitt.paste((255, 255, 255), (0, 0), ImageChops.subtract(rand, klein))
        ausschnitt.paste(haus_bild, (0, 0), klein)
        rgb.paste(ausschnitt, kasten)
    rgb.putalpha(alpha)
    rgb.save(a.out + "_modell.png")
    bpy.context.view_layer.update()
    p = haus.centroid if haus is not None else Point(0, 0)
    v = world_to_camera_view(szene, k, Vector((p.x, p.y, spitze)))
    return v.x * a.pixel, (1 - v.y) * a.pixel


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--radius", type=float, default=115)
    p.add_argument("--dreh", type=float, default=40)
    p.add_argument("--hoehe", type=float, default=43)
    p.add_argument("--pixel", type=int, default=2600)
    p.add_argument("--proben", type=int, default=16)
    p.add_argument("--ohne-haus", action="store_true")
    p.add_argument("--marke", default="HIER WOHNEN WIR")
    p.add_argument("--titel", default="Unser Kiez")
    p.add_argument("--zeile", default="EHRENFELD · KÖLN")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    args.quelle = "3D-Modell und Luftbilder: © Geobasis NRW (dl-de/zero-2-0)"
    args.mitte = 305
    echt.poster(args, rendern(args))
    print("fertig", args.out + ".jpg")
