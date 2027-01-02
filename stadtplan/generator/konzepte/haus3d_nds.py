#!/usr/bin/env python3
"""Buntes Kiez-Modell für Niedersachsen (LGLN Open Data, CC BY 4.0): LoD2, DOP20-Luftbild, DOM1/DGM1-Höhen.
Lädt die Kacheln selbst; Straßen kommen als OSM-Ausschnitt.
  python3 haus3d_nds.py --lat .. --lon .. --cache /pfad --out /pfad/poster"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
import rasterio
from rasterio.windows import from_bounds

import haus3d_bunt as bunt
import haus3d_echt as echt

LOD = "https://lod2.s3.eu-de.cloud-object-storage.appdomain.cloud/LoD2_32_{}_{}_1_ni.gml"


def laden(url, datei):
    if not os.path.exists(datei):
        subprocess.run(["curl", "-sSf", "-A", "Kiezkarte-Generator/0.1", "-o", datei + ".teil", url], check=True)
        os.replace(datei + ".teil", datei)
    return datei


def stac(art, sammlung, bbox):
    f = subprocess.run(["curl", "-sSf", f"https://{art}.stac.lgln.niedersachsen.de/collections/{sammlung}/items?limit=50&bbox=" + ",".join(f"{v:.5f}" for v in bbox)],
                       check=True, capture_output=True).stdout
    neu = {}  # je Kachel nur die neueste Befliegung
    for it in sorted(json.loads(f)["features"], key=lambda i: i["properties"]["datetime"]):
        neu[it["id"].rsplit("_", 1)[0]] = it["assets"]
    return list(neu.values())


def raster(assets, baender, x, y, r, schritt):
    """Ausschnitt aus mehreren Kacheln als Gitter (Bänder, n, n), Norden oben."""
    n = int(2 * r / schritt)
    out = np.full((len(baender), n, n), np.nan, np.float32)
    for url in assets:
        with rasterio.open(url) as q:
            d = q.read(baender, window=from_bounds(x - r, y - r, x + r, y + r, q.transform), out_shape=(len(baender), n, n),
                       boundless=True, masked=True).astype(np.float32).filled(np.nan)
        out = np.where(np.isnan(out), d, out)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--radius", type=float, default=80)
    p.add_argument("--dreh", type=float, default=35)
    p.add_argument("--hoehe", type=float, default=40)
    p.add_argument("--pixel", type=int, default=3000)
    p.add_argument("--proben", type=int, default=48)
    p.add_argument("--marke", default="HIER WOHNEN WIR")
    p.add_argument("--titel", default="Unser Zuhause")
    p.add_argument("--zeile", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    a.quelle = "Gebäude, Höhen, Luftbild: © GeoBasis-DE / LGLN (CC BY 4.0), verändert · Karte: © OpenStreetMap-Mitwirkende"
    os.makedirs(a.cache, exist_ok=True)
    os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else "")
    bbox = (a.lon - .0025, a.lat - .0016, a.lon + .0025, a.lat + .0016)
    osm = laden("https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(f"{v:.5f}" for v in bbox), os.path.join(a.cache, "ausschnitt.osm"))

    def kacheln(x, y, r):
        for e in range(int((x - r) // 1000), int((x + r) // 1000) + 1):
            for n in range(int((y - r) // 1000), int((y + r) // 1000) + 1):
                yield laden(LOD.format(e, n), os.path.join(a.cache, f"lod2_{e}_{n}.gml"))

    def luftbild(x, y, r):
        s = 0.4
        dop = raster([k["dop20_rgbi"]["href"] for k in stac("dop", "DOP", bbox)], [1, 2, 3, 4], x, y, r, s)
        hoch = {}
        for art, sm in (("dom", "dom1"), ("dgm", "dgm1")):
            urls = [v["href"] for k in stac(art, sm, bbox) for v in k.values() if v["href"].endswith(".tif")]
            hoch[art] = raster(urls, [1], x, y, r, s)[0]
        h = np.nan_to_num(hoch["dom"] - hoch["dgm"])
        rot, gruen, blau, nir = np.nan_to_num(dop)
        pflanze = (nir - rot) / (nir + rot + 1e-6) > 0.18
        farben = np.stack([rot, gruen, blau], axis=-1) / 255
        farben[pflanze] = (0.3, 0.6, 0.25)
        n = h.shape[0]
        i, j = np.mgrid[0:n, 0:n]
        punkte = np.stack([-r + (j + .5) * s, r - (i + .5) * s, h], axis=-1)
        innen = np.hypot(punkte[..., 0], punkte[..., 1]) < r
        f = farben[innen]
        return punkte[innen], f, np.ones(len(f)), f

    original = bunt.wege
    bunt.wege = lambda lat, lon, x, y: original(lat, lon, x, y, datei=osm)
    bunt.luftbild = luftbild
    bunt.WAND_ERSATZ[:] = ["#C98F76", "#D9A58A", "#F4EBDA", "#E8D3AE", "#B9826C", "#F7F1E6"]
    echt.kacheln = kacheln
    bunt.poster(a, bunt.rendern(a))
    print("fertig", a.out + ".jpg")


if __name__ == "__main__":
    sys.exit(main())
