"""OpenStreetMap-Daten holen (Nominatim + Overpass), zwischenspeichern und in Meter umrechnen.

Kartendaten © OpenStreetMap-Mitwirkende (ODbL). Der Hinweis steht auf jedem Poster.
"""
import hashlib
import json
import math
import os
import time

import requests
from shapely.geometry import LineString, Polygon, shape
from shapely.ops import polygonize, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("KARTE_CACHE", os.path.join(HERE, ".cache"))
os.makedirs(CACHE, exist_ok=True)
UA = os.environ.get("KARTE_UA", "Kiezkarte-Poster-Generator/0.1 (privates Projekt)")
OVERPASS = os.environ.get("OVERPASS_URL", "https://overpass.openstreetmap.fr/api/interpreter")
NOMINATIM = os.environ.get("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
_last_nominatim = [0.0]


def _cached(key, fn):
    p = os.path.join(CACHE, hashlib.sha1(key.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    d = fn()
    with open(p, "w") as f:
        json.dump(d, f)
    return d


class Proj:
    """Einfache lokale Projektion (Meter) um einen Mittelpunkt. Genau genug für Ausschnitte bis ~20 km."""

    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = 111320.0 * math.cos(math.radians(lat0))
        self.ky = 110540.0

    def fwd(self, lon, lat):
        return ((lon - self.lon0) * self.kx, (lat - self.lat0) * self.ky)

    def inv(self, x, y):
        return (self.lon0 + x / self.kx, self.lat0 + y / self.ky)


def _nominatim(query):
    """Bis zu 8 Treffer inklusive Umriss. Nominatim drosselt bei schnellen Anfragen, darum Pausen und Wiederholung."""
    def go():
        for i in range(5):
            wait = 1.5 - (time.time() - _last_nominatim[0])
            if wait > 0:
                time.sleep(wait)
            r = requests.get(NOMINATIM, params={"q": query, "format": "jsonv2", "limit": 8, "polygon_geojson": 1,
                                                "polygon_threshold": 0.00005, "addressdetails": 1, "accept-language": "de"},
                             headers={"User-Agent": UA}, timeout=60)
            _last_nominatim[0] = time.time()
            if r.status_code == 200 and r.text.lstrip().startswith("["):
                return r.json()
            time.sleep(4 * (i + 1))
        raise SystemExit("Ortssuche (Nominatim) antwortet nicht. Später nochmal versuchen.")
    return _cached("geo8:" + query.lower().strip(), go)


def _hat_umriss(d):
    gj = d.get("geojson")
    return bool(gj) and gj["type"] in ("Polygon", "MultiPolygon") and d.get("category") in ("boundary", "place", "landuse")


def geocode(query, umriss=True):
    """Ort oder Adresse suchen. Gibt Mittelpunkt, Rahmen, Grenze (falls gefunden) und Namen zurück.
    Bei Vierteln wird gezielt der Verwaltungsumriss gewählt (nicht der Bahnhof gleichen Namens)."""
    res = _nominatim(query)
    if not res:
        raise SystemExit(f"Nichts gefunden für: {query}")
    wahl = next((d for d in res if _hat_umriss(d)), None)
    if wahl is None and umriss and "," not in query and len(query.split()) >= 2:
        w = query.split()
        res2 = _nominatim(f"{w[-1]}, {' '.join(w[:-1])}")  # "Köln Ehrenfeld" -> "Ehrenfeld, Köln"
        wahl = next((d for d in res2 if _hat_umriss(d)), None)
    d = wahl or res[0]
    a = d.get("address", {})
    stadt = a.get("city") or a.get("town") or a.get("village") or a.get("municipality") or a.get("county") or ""
    s, n, w, e = (float(x) for x in d["boundingbox"])
    gj = d.get("geojson")
    return {"name": d.get("name") or d["display_name"].split(",")[0], "stadt": stadt, "lat": float(d["lat"]),
            "lon": float(d["lon"]), "bbox": (s, n, w, e), "geojson": gj if wahl is not None else None,
            "kategorie": f'{d.get("category", "")}/{d.get("type", "")}', "anzeige": d["display_name"]}


def grenze_in_meter(geo, proj):
    if not geo.get("geojson"):
        return None
    from shapely import affinity
    g = shape(geo["geojson"])
    # lon/lat -> Meter ist eine lineare Abbildung
    return affinity.affine_transform(g, [proj.kx, 0, 0, proj.ky, -proj.lon0 * proj.kx, -proj.lat0 * proj.ky]).buffer(0)


HW_ALL = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service|footway|path|cycleway|track|steps"
HW_MED = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian"


def overpass_query(bbox, detail):
    """detail: 'voll' (mit Gebäuden und Wegen), 'mittel' (nur Strassen), 'grob' (nur grosse Strassen)."""
    s, w, n, e = bbox
    bb = f"{s:.5f},{w:.5f},{n:.5f},{e:.5f}"
    hw = {"voll": HW_ALL, "mittel": HW_MED, "grob": "motorway|trunk|primary|secondary|tertiary"}[detail]
    parts = [f'way["highway"~"^({hw})(_link)?$"]({bb});',
             f'way["railway"~"^(rail|light_rail|subway|tram)$"]({bb});',
             f'way["waterway"~"^(river|canal|stream)$"]({bb});',
             f'way["natural"="water"]({bb});', f'relation["natural"="water"]({bb});',
             f'way["waterway"="riverbank"]({bb});', f'relation["waterway"="riverbank"]({bb});',
             f'way["leisure"~"^(park|garden|nature_reserve)$"]({bb});', f'relation["leisure"~"^(park|garden|nature_reserve)$"]({bb});',
             f'way["landuse"~"^(forest|grass|meadow|recreation_ground|village_green|cemetery|allotments)$"]({bb});',
             f'relation["landuse"~"^(forest|grass|recreation_ground|cemetery)$"]({bb});',
             f'way["natural"~"^(wood|scrub|grassland)$"]({bb});']
    if detail == "voll":
        parts.append(f'way["building"]({bb});')
        parts.append(f'relation["building"]({bb});')  # grosse Haeuser mit Innenhof
    return "[out:json][timeout:170];(" + "".join(parts) + ");out geom;"


def holen(bbox, detail):
    q = overpass_query(bbox, detail)

    def go():
        last = None
        for i in range(4):
            try:
                r = requests.post(OVERPASS, data={"data": q}, headers={"User-Agent": UA}, timeout=200)
                if r.status_code == 200:
                    return r.json()
                last = f"HTTP {r.status_code}"
            except requests.RequestException as ex:
                last = str(ex)
            time.sleep(6 * (i + 1))
        raise SystemExit("Overpass nicht erreichbar: " + str(last))
    return _cached("ovp:" + q, go)


class Daten:
    def __init__(self):
        self.roads = []      # dict(name, hw, line, qid, etym)
        self.rails = []
        self.waterlines = []
        self.water = []
        self.green = []
        self.buildings = []


def _pts(geom, proj):
    return [proj.fwd(g["lon"], g["lat"]) for g in geom]


def _relation_geom(el, proj):
    outers, inners = [], []
    for m in el.get("members", []):
        if m.get("type") != "way" or "geometry" not in m:
            continue
        pts = _pts(m["geometry"], proj)
        if len(pts) < 2:
            continue
        (inners if m.get("role") == "inner" else outers).append(LineString(pts))

    def polys(lines):
        if not lines:
            return None
        ps = list(polygonize(unary_union(lines)))
        return unary_union(ps) if ps else None
    o = polys(outers)
    if o is None:
        return None
    i = polys(inners)
    return o.difference(i) if i is not None else o


GREEN_L = {"park", "garden", "nature_reserve"}
GREEN_U = {"forest", "grass", "meadow", "recreation_ground", "village_green", "cemetery", "allotments"}
GREEN_N = {"wood", "scrub", "grassland"}


def verarbeiten(raw, proj):
    d = Daten()
    for el in raw.get("elements", []):
        t = el.get("tags", {})
        typ = el["type"]
        is_water = t.get("natural") == "water" or t.get("waterway") == "riverbank"
        is_green = (t.get("leisure") in GREEN_L) or (t.get("landuse") in GREEN_U) or (t.get("natural") in GREEN_N)
        if typ == "relation":
            is_haus = "building" in t
            if not (is_water or is_green or is_haus):
                continue
            g = _relation_geom(el, proj)
            if g is None or g.is_empty:
                continue
            if is_haus:  # Einzelflaechen, damit "das Haus an der Adresse" immer ein Polygon ist
                d.buildings.extend(p for p in getattr(g.buffer(0), "geoms", [g.buffer(0)]) if p.geom_type == "Polygon")
                continue
            (d.water if is_water else d.green).append(g.buffer(0))
            continue
        if typ != "way" or "geometry" not in el:
            continue
        pts = _pts(el["geometry"], proj)
        if len(pts) < 2:
            continue
        closed = len(pts) >= 4 and pts[0] == pts[-1]
        if "highway" in t:
            hw = t["highway"].replace("_link", "")
            if hw in ("corridor", "proposed", "construction", "platform"):
                continue
            if t.get("area") == "yes":
                continue
            qid = (t.get("name:etymology:wikidata") or "").split(";")[0].strip()
            d.roads.append({"name": t.get("name", ""), "hw": hw, "line": LineString(pts), "qid": qid,
                            "etym": t.get("name:etymology", "")})
        elif "railway" in t:
            d.rails.append(LineString(pts))
        elif t.get("waterway") in ("river", "canal", "stream"):
            d.waterlines.append((LineString(pts), t["waterway"]))
        elif is_water and closed:
            d.water.append(Polygon(pts).buffer(0))
        elif is_green and closed:
            d.green.append(Polygon(pts).buffer(0))
        elif "building" in t and closed:
            d.buildings.append(Polygon(pts).buffer(0))
    return d
