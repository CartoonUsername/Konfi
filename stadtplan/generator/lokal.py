"""Kartendaten aus einem Städte-Auszug (.osm.pbf, z. B. download.bbbike.org) statt vom Overpass-Dienst.
Liefert dasselbe Format wie Overpass, damit daten.verarbeiten() unverändert bleibt."""
import osmium

import daten as D

KEYS = ("highway", "railway", "waterway", "natural", "leisure", "landuse", "building")


def _relevant(t):
    return ("highway" in t or "building" in t
            or t.get("railway") in ("rail", "light_rail", "subway", "tram")
            or t.get("waterway") in ("river", "canal", "stream", "riverbank")
            or t.get("natural") in ({"water"} | D.GREEN_N)
            or t.get("leisure") in D.GREEN_L or t.get("landuse") in D.GREEN_U)


def _flaeche(t):
    return (t.get("natural") in ({"water"} | D.GREEN_N) or t.get("waterway") == "riverbank"
            or t.get("leisure") in D.GREEN_L or t.get("landuse") in D.GREEN_U)


def auszug(pbf, boxen):
    """boxen: {name: (s, w, n, e)}. Ein Durchlauf für alle Ausschnitte; Ergebnis {name: overpass-ähnliches dict}."""
    rels, mitglieder = [], set()
    for r in osmium.FileProcessor(pbf, osmium.osm.RELATION):
        t = dict(r.tags)
        if t.get("type") != "multipolygon" or not _flaeche(t):
            continue
        ms = [(m.ref, m.role) for m in r.members if m.type == "w"]
        rels.append((t, ms))
        mitglieder.update(ref for ref, _ in ms)
    out = {n: [] for n in boxen}
    geom = {}
    for w in osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)):
        ist_mitglied = w.id in mitglieder
        if not ist_mitglied and not any(k in w.tags for k in KEYS):
            continue
        t = dict(w.tags)
        if not ist_mitglied and not _relevant(t):
            continue
        try:
            g = [{"lat": n.location.lat, "lon": n.location.lon} for n in w.nodes]
        except osmium.InvalidLocationError:
            continue
        if len(g) < 2:
            continue
        if ist_mitglied:
            geom[w.id] = g
        if not _relevant(t):
            continue
        la = [p["lat"] for p in g]
        lo = [p["lon"] for p in g]
        a, b, c, d = min(la), min(lo), max(la), max(lo)
        for name, (s, wst, nrd, e) in boxen.items():
            if a <= nrd and c >= s and b <= e and d >= wst:
                out[name].append({"type": "way", "id": w.id, "tags": t, "geometry": g})
    for t, ms in rels:
        members = [{"type": "way", "role": role, "geometry": geom[ref]} for ref, role in ms if ref in geom]
        if not members:
            continue
        pts = [p for m in members for p in m["geometry"]]
        a, c = min(p["lat"] for p in pts), max(p["lat"] for p in pts)
        b, d = min(p["lon"] for p in pts), max(p["lon"] for p in pts)
        for name, (s, wst, nrd, e) in boxen.items():
            if a <= nrd and c >= s and b <= e and d >= wst:
                out[name].append({"type": "relation", "tags": t, "members": members})
    return {n: {"elements": els} for n, els in out.items()}
