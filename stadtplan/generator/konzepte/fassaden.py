"""Jedes Haus sieht anders aus: eigene Wandfarbe, eigener Fenstertyp, Gesimse, Sockel, Läden und Schornsteine.
Farben und Schmuck stehen in keinem amtlichen Datensatz, sie sind gestaltet (Höhen, Grundrisse und Dächer sind echt)."""
import math
import random

from mathutils import Vector
from shapely.geometry import Point, Polygon

PUTZ = ["#D9A441", "#C4704F", "#8FA58A", "#7F9BB0", "#D8B78A", "#B5838D", "#A9B7A0", "#CC8B5C", "#6F8F8B", "#C9A9A0", "#B9A27E", "#9FA9BC"]
BACKSTEIN = ["#A8503C", "#8C4A3E", "#B97452", "#C08A63", "#7D5A50"]
LAEDEN = ["#3F5E4A", "#2F4A66", "#8A3B32", "#5B4636", "#4E6B73"]
STILE = ("altbau", "sprossen", "breit", "laeden", "paare", "hoch")


def farbwahl(z, grund, vergeben):
    """Wandfarbe, die sich von den Nachbarn unterscheidet. Gibt (Farbe, ist_backstein) zurück."""
    nah = {f for g, f in vergeben if g.distance(grund) < 6}
    alle = [(f, False) for f in PUTZ] + [(f, True) for f in BACKSTEIN]
    f, stein = z.choice([a for a in alle if a[0] not in nah] or alle)
    vergeben.append((grund, f))
    return f, stein


def _wand(wand):
    p = [Vector(q) for q in wand[0]]
    n = Vector((0, 0, 0))
    for a, b in zip(p, p[1:] + p[:1]):
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.length < 1e-6 or abs(n.normalized().z) > 0.2:
        return None
    n.normalize()
    u = Vector((-n.y, n.x, 0)).normalized()
    us, zs = [q.dot(u) for q in p], [q.z for q in p]
    return p, n, u, us, zs


def schmuecken(wand, teile, stil, saat, mit_tuer=False, ab=0.0):
    """teile: Listen 'stuck', 'glas', 'vorhang', 'tuer', 'laden', 'sockel'. ab: erst ab dieser Höhe über Grund (Ladengeschoss)."""
    w = _wand(wand)
    if not w:
        return
    p, n, u, us, zs = w
    umriss = Polygon(list(zip(us, zs))).buffer(0.05)
    lang, unten, oben = max(us) - min(us), min(zs), max(zs)
    if lang < 2.2 or oben - unten < 2.6:
        return
    z = random.Random(saat)
    abstand = {"breit": 3.4, "paare": 3.6, "hoch": 1.9}.get(stil, 2.4)
    breite, hoch = {"altbau": (1.05, 1.85), "sprossen": (1.1, 1.4), "breit": (2.3, 1.35), "laeden": (.95, 1.45),
                    "paare": (.85, 1.55), "hoch": (.8, 2.1)}[stil]
    stock = {"altbau": 3.4, "hoch": 3.2}.get(stil, 3.0)
    spalten = max(1, int((lang - .5) / abstand))
    schritt = lang / spalten
    ebene = p[0].dot(n)

    def viereck(name, um, z0, b, h, vor):
        ecken = [(um - b / 2, z0), (um + b / 2, z0), (um + b / 2, z0 + h), (um - b / 2, z0 + h)]
        teile[name].append([[tuple(u * a + n * (ebene + vor) + Vector((0, 0, zz))) for a, zz in ecken]])

    def passt(um, z0, b, h):
        return umriss.contains(Polygon([(um - b / 2, z0), (um + b / 2, z0), (um + b / 2, z0 + h), (um - b / 2, z0 + h)]))

    mitte = (max(us) + min(us)) / 2
    if not ab and passt(mitte, unten + .05, lang * .94, .7):
        viereck("sockel", mitte, unten, lang * .98, .75, .03)
    etage = 0
    while unten + etage * stock + hoch + .7 < oben:
        boden = unten + etage * stock
        z0 = boden + .85
        if boden - unten >= ab:
            if etage and stil in ("altbau", "hoch", "laeden") and passt(mitte, boden, lang * .94, .2):
                viereck("stuck", mitte, boden + .05, lang * .99, .18, .12)  # Geschossgesims
            for i in range(spalten):
                um = min(us) + schritt * (i + .5)
                stellen = [um - .55, um + .55] if stil == "paare" and schritt > 2.6 else [um]
                for um_ in stellen:
                    if not passt(um_, z0, breite + .3, hoch + .2):
                        continue
                    if mit_tuer and etage == 0 and i == spalten // 2:
                        viereck("stuck", um_, unten, 1.55, 2.65, .06)
                        viereck("tuer", um_, unten, 1.2, 2.4, .09)
                        continue
                    viereck("stuck", um_, z0 - .13, breite + .26, hoch + .26, .05)
                    viereck("vorhang" if z.random() < .22 else "glas", um_, z0, breite, hoch, .09)
                    viereck("stuck", um_, z0, .08, hoch, .11)
                    if stil in ("sprossen", "altbau", "laeden"):
                        viereck("stuck", um_, z0 + hoch * .66, breite, .08, .11)
                    if stil == "altbau":  # Verdachung
                        viereck("stuck", um_, z0 + hoch + .2, breite + .55, .2, .22)
                    if stil == "laeden":
                        for seite in (-1, 1):
                            viereck("laden", um_ + seite * (breite / 2 + .36), z0, .46, hoch, .12)
                    viereck("stuck", um_, z0 - .28, breite + .4, .15, .2)  # Fensterbank
                    if stil in ("breit", "paare", "altbau") and etage and (i + saat) % 2 == 0:
                        b2, tief, h0 = breite / 2 + .35, 1.1, boden + .12

                        def ort(a_, vor, hoehe_):
                            return tuple(u * a_ + n * (ebene + vor) + Vector((0, 0, hoehe_)))

                        for name, ecken in (("stuck", [(um_ - b2, 0, h0), (um_ + b2, 0, h0), (um_ + b2, tief, h0), (um_ - b2, tief, h0)]),
                                            ("gelaender", [(um_ - b2, tief, h0), (um_ + b2, tief, h0), (um_ + b2, tief, h0 + 1.0), (um_ - b2, tief, h0 + 1.0)]),
                                            ("gelaender", [(um_ - b2, 0, h0), (um_ - b2, tief, h0), (um_ - b2, tief, h0 + 1.0), (um_ - b2, 0, h0 + 1.0)]),
                                            ("gelaender", [(um_ + b2, 0, h0), (um_ + b2, tief, h0), (um_ + b2, tief, h0 + 1.0), (um_ + b2, 0, h0 + 1.0)])):
                            teile[name].append([[ort(*e) for e in ecken]])
        etage += 1
    if passt(mitte, oben - .5, lang * .9, .3):
        viereck("stuck", mitte, oben - .3, lang, .3, .18)  # Traufgesims


def schornsteine(dach, saat):
    """Ein bis drei kleine Schornsteine auf dem Dach, als Liste senkrechter Flächen."""
    z = random.Random(saat)
    aus = []
    flaechen_ = [r for r in dach if len(r[0]) >= 3]
    for r in z.sample(flaechen_, min(len(flaechen_), z.randint(1, 3))):
        pts = [Vector(q) for q in r[0]]
        c = sum(pts, Vector()) / len(pts)
        c = c.lerp(z.choice(pts), .35)
        if not Polygon([(q.x, q.y) for q in pts]).contains(Point(c.x, c.y)):
            continue
        a = .38
        ecken = [(c.x - a, c.y - a), (c.x + a, c.y - a), (c.x + a, c.y + a), (c.x - a, c.y + a)]
        for (x1, y1), (x2, y2) in zip(ecken, ecken[1:] + ecken[:1]):
            aus.append([[(x1, y1, c.z - .6), (x2, y2, c.z - .6), (x2, y2, c.z + 1.3), (x1, y1, c.z + 1.3)]])
        aus.append([[(x, y, c.z + 1.3) for x, y in ecken]])
    return aus


AUTOFARBEN = ["#C8102E", "#1F4E8C", "#F2F2EE", "#23262B", "#E0A21B", "#3C7A5A", "#9AA3AD", "#6E2C5C"]


def autos(strassen, frei, saat=5):
    """Parkende Autos entlang der Fahrbahnränder. Gibt je Farbe eine Flächenliste zurück."""
    z = random.Random(saat)
    aus = [[] for _ in AUTOFARBEN]
    glas = []
    for teil in getattr(strassen, "geoms", [strassen]):
        if teil.geom_type != "Polygon":
            continue
        for ring in [teil.exterior, *teil.interiors]:
            d = z.uniform(0, 6)
            while d < ring.length - 3:
                a, b = ring.interpolate(d), ring.interpolate(d + 1.5)
                d += z.uniform(5.6, 7.5)
                richtung = Vector((b.x - a.x, b.y - a.y, 0))
                if richtung.length < 1 or z.random() < .45:
                    continue
                richtung.normalize()
                quer = Vector((-richtung.y, richtung.x, 0))
                m = Vector((a.x, a.y, 0)) + quer * 1.25
                if not teil.contains(Point(m.x, m.y).buffer(.9)):
                    m = Vector((a.x, a.y, 0)) - quer * 1.25
                if not teil.contains(Point(m.x, m.y).buffer(.9)) or frei.intersects(Point(m.x, m.y).buffer(2)):
                    continue

                def kasten(liste, lang, breit, z0, z1, vor=0.0):
                    c = m + richtung * vor
                    e = [c + richtung * (sx * lang / 2) + quer * (sy * breit / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    for p, q in zip(e, e[1:] + e[:1]):
                        liste.append([[(p.x, p.y, z0), (q.x, q.y, z0), (q.x, q.y, z1), (p.x, p.y, z1)]])
                    liste.append([[(p.x, p.y, z1) for p in e]])

                farbe_ = z.randrange(len(AUTOFARBEN))
                kasten(aus[farbe_], 4.3, 1.9, .35, 1.05)
                kasten(glas, 2.3, 1.75, 1.05, 1.6, -.25)
                kasten(aus[farbe_], 1.9, 1.7, 1.6, 1.7, -.25)
    return aus, glas
