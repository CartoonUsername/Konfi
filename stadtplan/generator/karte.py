#!/usr/bin/env python3
"""Kartengenerator: Viertel-Poster als Druck-PDF (Vektor) und Vorschau.

Beispiele:
  python3 karte.py --ort "Köln Ehrenfeld" --stil papier --format 50x70 --geschichten
  python3 karte.py --ort "Berlin Kreuzberg" --stil nacht --layout kreis --zeile "Hier fing alles an · 14.06.2019" \
      --pin "Oranienplatz, Berlin|Unser erstes Date" --pin "Görlitzer Park, Berlin|Der Sommer 2020"
  python3 karte.py --mitte "Venloer Straße 10, Köln" --radius 500 --stil blaupause
"""
import argparse
import json
import math
import os
import re
import sys
import unicodedata

from PIL import Image
from shapely.geometry import box
from shapely import affinity

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daten as D  # noqa: E402
import render as R  # noqa: E402
from geschichten import auswaehlen  # noqa: E402
from stile import FORMATE, LABEL_HW, STILE  # noqa: E402


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def koordtext(lat, lon):
    return f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'}  ·  {abs(lon):.4f}° {'E' if lon >= 0 else 'W'}"


def pin_punkt(text, proj):
    adr, _, titel = text.partition("|")
    adr = adr.strip()
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$", adr)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
    else:
        g = D.geocode(adr)
        lat, lon = g["lat"], g["lon"]
    x, y = proj.fwd(lon, lat)
    return {"x": x, "y": y, "titel": (titel or adr).strip(), "lat": lat, "lon": lon}


def fakten(daten, grenze):
    """Echte Kennzahlen des Viertels, berechnet aus den Kartendaten. Taugt als einzigartiger Text für jede Produktseite."""
    if grenze is None or grenze.is_empty:
        return {}
    from shapely.ops import unary_union
    namen, km, mit_namensgeber = {}, 0.0, set()
    for r in daten.roads:
        if r["hw"] in LABEL_HW and r["name"] and r["line"].intersects(grenze):
            l = r["line"].intersection(grenze).length
            namen[r["name"]] = namen.get(r["name"], 0.0) + l
            km += l
            if r["qid"]:
                mit_namensgeber.add(r["name"])

    def anteil(geoms):
        gs = [g for g in geoms if g.intersects(grenze)]
        return unary_union(gs).intersection(grenze).area / grenze.area if gs else 0.0
    laengste = max(namen.items(), key=lambda kv: kv[1]) if namen else ("", 0.0)
    return {"flaeche_km2": round(grenze.area / 1e6, 2), "strassen": len(namen), "strassen_km": round(km / 1000, 1),
            "laengste_strasse": laengste[0], "laengste_strasse_km": round(laengste[1] / 1000, 2),
            "gruen_prozent": round(100 * anteil(daten.green), 1), "wasser_prozent": round(100 * anteil(daten.water), 1),
            "strassen_mit_bekanntem_namensgeber": len(mit_namensgeber)}


def erstellen(a):
    if not a.ort and not a.mitte:
        raise SystemExit("Bitte --ort oder --mitte angeben.")
    geo = D.geocode(a.ort or a.mitte, umriss=bool(a.ort))
    geo_mitte = D.geocode(a.mitte, umriss=False) if (a.ort and a.mitte) else geo
    s_, n_, w_, e_ = geo["bbox"]
    lat0, lon0 = (s_ + n_) / 2, (w_ + e_) / 2
    if a.mitte:
        lat0, lon0 = geo_mitte["lat"], geo_mitte["lon"]
    proj = D.Proj(lat0, lon0)
    st = STILE[a.stil]
    W, H = (v * 10 for v in FORMATE[a.format])
    grenze = None if (a.ohne_grenze or not a.ort) else D.grenze_in_meter(geo, proj)
    pins = [pin_punkt(p, proj) for p in a.pin]
    cfg = {"stil": a.stil, "W": W, "H": H, "layout": a.layout,
           "titel": a.titel or geo["name"], "zeile": a.zeile, "pins": pins,
           "strassennamen": not a.ohne_strassennamen, "grenze": grenze, "grenze_hervorheben": grenze is not None}
    cfg["untertitel"] = a.untertitel if a.untertitel is not None else (geo["stadt"] if geo["stadt"].lower() != cfg["titel"].lower() else "Stadtplan")
    cfg["koord"] = ""
    bw = W - 2 * 0.055 * W if a.layout != "vollflaeche" else W * 0.78
    leer = dict(cfg, geschichten=None, koord="0.0000° N · 0.0000° E")
    voll = dict(leer, geschichten=[{"strasse": "x", "text": "y"}] * 3) if a.geschichten else leer
    bh_min, bh_max = R.block_hoehe(st, W, leer, bw), R.block_hoehe(st, W, voll, bw)
    fw = R.rahmen(W, H, a.layout, bh_min)["w"]
    fh_hoch, fh_klein = R.rahmen(W, H, a.layout, bh_min)["h"], R.rahmen(W, H, a.layout, bh_max)["h"]
    # Mittelpunkt und Ausschnitt
    cx = cy = 0.0
    if a.ort and not a.mitte and grenze is not None:
        bx0, by0, bx1, by1 = grenze.bounds
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        r = max((bx1 - bx0) / 2 * 1.12, (by1 - by0) / 2 * 1.12 * fw / fh_klein)
        radius = a.radius or min(max(r, 300), 8000)
    elif a.ort and not a.mitte:
        radius = a.radius or 800
    else:
        radius = a.radius or 700
    if a.ort and not a.mitte and grenze is None:
        cx, cy = 0.0, 0.0
    width_m = 2 * radius
    detail = "voll" if width_m <= 3200 else ("mittel" if width_m <= 9000 else "grob")
    hx, hy = radius * 1.1, radius * 1.1 * fh_hoch / fw
    lo = proj.inv(cx - hx, cy - hy)
    hi = proj.inv(cx + hx, cy + hy)
    print(f"Ausschnitt {2 * radius:.0f} m breit, Detail {detail}; hole Kartendaten ...", flush=True)
    raw = D.holen((lo[1], lo[0], hi[1], hi[0]), detail)
    daten = D.verarbeiten(raw, proj)
    print(f"  {len(daten.roads)} Straßenstücke, {len(daten.buildings)} Gebäude, {len(daten.green)} Grünflächen, {len(daten.water)} Wasserflächen")
    geschichten = []
    if a.geschichten:
        view = box(cx - radius, cy - radius * fh_klein / fw, cx + radius, cy + radius * fh_klein / fw)
        laengen = [(r["name"], r["qid"], r["line"].intersection(view).length) for r in daten.roads if r["qid"] and r["line"].intersects(view)]
        geschichten = auswaehlen(laengen)
        print(f"  Straßengeschichten: {len(geschichten)}" + ("" if geschichten else " (zu wenige belegt, Block entfällt)"))
    lon_c, lat_c = proj.inv(cx, cy)
    cfg.update({"cx": cx, "cy": cy, "radius": radius, "geschichten": geschichten, "koord": koordtext(lat_c, lon_c)})
    plan = R.vorbereiten(cfg, daten)
    os.makedirs(a.out, exist_ok=True)
    basis = os.path.join(a.out, f"{slug(cfg['titel'])}_{slug(cfg['untertitel'])}_{a.stil}_{a.layout}_{a.format}")
    out = R.ausgeben(cfg, plan, basis, a.vorschau_px_pro_mm, a.druck_dpi)
    Image.open(out["vorschau"]).convert("RGB").save(basis + "_vorschau.jpg", quality=88)
    os.remove(out["vorschau"])
    out["vorschau"] = basis + "_vorschau.jpg"
    meta = {"titel": cfg["titel"], "untertitel": cfg["untertitel"], "stil": a.stil, "format": a.format, "layout": a.layout,
            "mitte": [lat_c, lon_c], "radius_m": radius, "strassennamen_gesetzt": len(plan["labels"]),
            "fakten": fakten(daten, grenze), "geschichten": geschichten, "pins": [{"titel": p["titel"], "lat": p["lat"], "lon": p["lon"]} for p in pins],
            "quelle": "Kartendaten © OpenStreetMap-Mitwirkende (ODbL)"}
    with open(basis + ".json", "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f"  {len(plan['labels'])} Straßennamen gesetzt")
    for k, v in out.items():
        print(f"  {k}: {v}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ort", help='Viertel oder Stadt, z. B. "Köln Ehrenfeld"')
    ap.add_argument("--mitte", help="Adresse oder 'lat,lon' als Mittelpunkt (statt der Mitte des Viertels)")
    ap.add_argument("--radius", type=float, help="halbe Kartenbreite in Metern")
    ap.add_argument("--stil", default="papier", choices=list(STILE))
    ap.add_argument("--format", default="50x70", choices=list(FORMATE))
    ap.add_argument("--layout", default="rahmen", choices=["rahmen", "vollflaeche", "kreis"])
    ap.add_argument("--titel")
    ap.add_argument("--untertitel")
    ap.add_argument("--zeile", help="persönliche Zeile, z. B. 'Hier fing alles an · 14.06.2019'")
    ap.add_argument("--pin", action="append", default=[], help="'Adresse|Titel' (mehrfach möglich)")
    ap.add_argument("--ohne-strassennamen", action="store_true")
    ap.add_argument("--geschichten", action="store_true", help="Woher die Straßen ihre Namen haben (nur wenn belegt)")
    ap.add_argument("--ohne-grenze", action="store_true", help="Viertelgrenze nicht hervorheben")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "beispiele"))
    ap.add_argument("--vorschau-px-pro-mm", type=float, default=2.4)
    ap.add_argument("--druck-dpi", type=int, help="zusätzlich eine PNG-Druckdatei in dieser Auflösung")
    erstellen(ap.parse_args())


if __name__ == "__main__":
    main()
