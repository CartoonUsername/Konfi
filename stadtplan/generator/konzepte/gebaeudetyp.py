"""Was für ein Gebäude ist das? Aus der Gebäudefunktion im LoD2 (amtlich) und den Einträgen in OpenStreetMap.
Danach wird nur gezeichnet, was zum Typ passt: keine Fensterreihen an Märkten, Hallen oder Kirchen."""
import osmium
from lxml import etree
from shapely.geometry import LineString, Point, Polygon

import haus3d_echt as echt

AMENITY = ("restaurant", "cafe", "fast_food", "ice_cream", "pub", "bar", "bank", "pharmacy", "fuel", "school",
           "kindergarten", "townhall", "place_of_worship", "post_office", "fire_station", "doctors", "library")
GASTRO = ("restaurant", "cafe", "fast_food", "ice_cream", "pub", "bar")


def funktionen(dateien, x, y):
    """(Grundrissmitte relativ zum Punkt, Funktionsschlüssel) je Gebäude."""
    out = []
    for f in dateien:
        for _, b in etree.iterparse(f, tag="{%s}Building" % echt.NS["bldg"], huge_tree=True):
            ringe = []
            for g in b.iterfind(".//bldg:GroundSurface", echt.NS):
                for s in g.iterfind(".//gml:posList", echt.NS):
                    v = s.text.split()
                    ringe.append(Polygon([(float(v[i]) - x, float(v[i + 1]) - y) for i in range(0, len(v), 3)]))
            fn = b.findtext(".//bldg:function", default="", namespaces=echt.NS)
            if ringe:
                p = max(ringe, key=lambda g: g.area)
                if p.centroid.distance(Point(0, 0)) < 250:
                    out.append((p.representative_point(), fn))
            b.clear()
    return out


def orte(datei, x, y):
    """Geschäfte, Lokale, Kirchen, Schulen … mit Namen: (Fläche oder Punkt, Art, Name)."""
    out = []
    for o in osmium.FileProcessor(datei).with_locations():
        t = o.tags
        art = t.get("shop") and "shop=" + t["shop"]
        if t.get("amenity") in AMENITY:
            art = t["amenity"]
        if not art:
            continue
        if o.is_node():
            q = [(o.location.lat, o.location.lon)]
        elif o.is_way():
            q = [(n.location.lat, n.location.lon) for n in o.nodes]
        else:
            continue
        q = [(a - x, b - y) for a, b in (echt.UTM.transform(lo, la) for la, lo in q)]
        g = Polygon(q).buffer(0) if len(q) > 3 else Point(q[0])
        out.append((g, art, t.get("name", "")))
    return out


def kurz(name, laenge=34):
    """Schriftzug fürs Poster: ohne Zusätze, höchstens ein paar Wörter."""
    name = name.split(" - ")[0].split(" – ")[0]
    woerter = name.split()
    while len(" ".join(woerter)) > laenge and len(woerter) > 1:
        woerter.pop()
    return " ".join(woerter)


def bestimmen(fuss, funk, alle_orte):
    """-> (typ, namen). typ: wohnhaus, gastro, laden, markt, halle, neben, kirche, oeffentlich, dach"""
    fn = next((f for p, f in funk if fuss.buffer(0.5).contains(p)), "")
    hier = [(a, n) for g, a, n in alle_orte
            if (fuss.buffer(1.5).contains(g) if g.geom_type == "Point" else g.intersection(fuss).area > 0.5 * min(g.area, fuss.area))]
    hier.sort(key=lambda e: e[0] not in ("shop=supermarket", "place_of_worship", *GASTRO))
    namen = list(dict.fromkeys(n for _, n in hier if n))[:2]
    arten = {a for a, _ in hier}
    if fn.startswith("51009"):
        return "dach", namen
    if "place_of_worship" in arten or fn.startswith("31001_304"):
        return "kirche", namen
    if fuss.area > 350 and any(a.startswith("shop=") for a in arten):
        return "markt", namen
    if arten & set(GASTRO):
        return "gastro", namen
    if any(a.startswith("shop=") or a in ("bank", "pharmacy", "post_office") for a in arten):
        return "laden", namen
    if fn.startswith("31001_3"):
        return "oeffentlich", namen
    if fn.startswith("31001_1"):
        return "wohnhaus", namen
    return ("halle" if fuss.area > 90 else "neben"), namen


def eingangswand(waende, strassen):
    """Die breite Wand, die zur Straße oder zum Parkplatz zeigt."""
    def wertung(w):
        p = w[0]
        linie = LineString([q[:2] for q in p] + [p[0][:2]])
        lang = max(Point(a[:2]).distance(Point(b[:2])) for a in p for b in p)
        return lang / (6 + linie.centroid.distance(strassen)) if not strassen.is_empty else lang
    boden = min(q[2] for w in waende for q in w[0])  # nur Wände, die am Boden stehen
    unten = [w for w in waende if min(q[2] for q in w[0]) < boden + 0.6 and max(q[2] for q in w[0]) > boden + 2.5]
    return max(unten or waende, key=wertung)


def adressen(datei, x, y):
    """{"straße hausnummer": Punkt relativ zur Mitte} aus OpenStreetMap."""
    out = {}
    for o in osmium.FileProcessor(datei).with_locations():
        t = o.tags
        if "addr:street" not in t or "addr:housenumber" not in t:
            continue
        if o.is_node():
            q = [(o.location.lat, o.location.lon)]
        elif o.is_way():
            q = [(n.location.lat, n.location.lon) for n in o.nodes]
        else:
            continue
        a, b = echt.UTM.transform(sum(p[1] for p in q) / len(q), sum(p[0] for p in q) / len(q))
        out[f"{t['addr:street']} {t['addr:housenumber']}".lower()] = Point(a - x, b - y)
    return out
