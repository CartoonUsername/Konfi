"""Konzept 1, Schriftkarte: das Viertel nur aus seinen Straßennamen."""
import math

from basis import MAJ, MID, MIN, R, cairo, farbe, text

STILE = {
    "papier": ("#F3EDE1", "#1C1714", "#B4452F"),
    "nacht": ("#111A2B", "#EEE8D8", "#E9B95C"),
    "salbei": ("#E6EADB", "#2F3D2B", "#B5654A"),
    "tinte": ("#FFFFFF", "#111111", "#C2362B"),
    "terracotta": ("#F6E2D2", "#5A1F2B", "#C9604B"),
    "blaupause": ("#12356B", "#FFFFFF", "#FFD35C"),
}


def rang(hw):
    return 0 if hw in MAJ else 1 if hw in MID else 2 if hw in MIN else 3


def ketten(linien):
    """Straßenstücke zu möglichst langen Zügen verbinden (an Kreuzungen geradeaus weiter)."""
    offen = [[(round(x, 1), round(y, 1)) for x, y in l.coords] for l in linien]
    offen.sort(key=len, reverse=True)
    out = []

    def richtung(a, b):
        return math.atan2(b[1] - a[1], b[0] - a[0])

    while offen:
        k = offen.pop(0)
        for _ in range(2):
            while True:
                best = None
                for i, s in enumerate(offen):
                    for t in (s, s[::-1]):
                        if math.dist(k[-1], t[0]) < 2:
                            d = richtung(k[-2], k[-1]) - richtung(t[0], t[1])
                            d = abs(math.atan2(math.sin(d), math.cos(d)))
                            if d < 1.0 and (best is None or d < best[0]):
                                best = (d, i, t)
                if best is None:
                    break
                offen.pop(best[1])
                k = k + best[2][1:]
            k = k[::-1]
        out.append(k)
    return out


def zeichner(daten, titel, stadt, stil="papier", held=None, breite_m=1250):
    bg, ink, akz = (farbe(h) for h in STILE[stil])
    gruppen = {}
    for r in daten.roads:
        if r["name"] and rang(r["hw"]) < 3 or r["name"] and r["hw"] in ("footway", "service"):
            gruppen.setdefault((r["name"], rang(r["hw"])), []).append(r["line"])
    reihen = sorted(gruppen.items(), key=lambda kv: (kv[0][1], -sum(l.length for l in kv[1])))
    zuege = [(name, rg, ketten(ls)) for (name, rg), ls in reihen]
    if held is None:  # längste Hauptstraße nahe der Mitte bekommt die Akzentfarbe
        nah = [(sum(l.length for l in ls if l.distance(__import__("shapely").Point(0, 0)) < 300), n)
               for (n, rg), ls in reihen if rg < 2]
        held = max(nah)[1] if nah else None

    def zeichne(c, hv):
        c.set_source_rgb(*bg)
        c.paint()
        x0, y0, w, h = 26, 26, 448, hv - 152
        sc = w / breite_m
        c.save()
        c.rectangle(x0, y0, w, h)
        c.clip()
        belegt = set()

        def setzen(name, rg, zug, faktor):
            fs = max((11.5, 8.8, 6.3, 4.6)[rg] * faktor, 3.6)  # bei 30x40 etwa 6 pt
            pts = [(x0 + w / 2 + x * sc, y0 + h / 2 - y * sc) for x, y in zug]
            if pts[-1][0] < pts[0][0]:
                pts = pts[::-1]
            seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
            laenge = sum(seg)

            def at(t):
                for (a, b), n in zip(zip(pts, pts[1:]), seg):
                    if t <= n and n > 0:
                        return a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n
                    t -= n
                return pts[-1]

            wort = name.upper() if rg < 2 else name
            R.setfont(c, "Montserrat", fs, rg < 3)
            adv = [c.text_extents(ch)[4] + fs * 0.04 for ch in wort]
            ww, luecke = sum(adv), fs * 1.5
            if ww > laenge:
                return 0
            n = max(1, int((laenge + luecke) // (ww + luecke)))
            pos = (laenge - n * ww - (n - 1) * luecke) / 2
            gesetzt = 0
            while pos + ww <= laenge + 0.01:
                x, folge, zellen, winkel, ok = pos, [], set(), [], True
                for ch, av in zip(wort, adv):
                    p, q, m = at(x), at(x + av), at(x + av / 2)
                    ang = math.atan2(q[1] - p[1], q[0] - p[0])
                    winkel.append(ang)
                    if ch.strip():
                        fx, fy, rr = int(m[0] / 1.6), int(m[1] / 1.6), max(1, round(fs * 0.36 / 1.6))
                        z = {(fx + i, fy + j) for i in range(-rr, rr + 1) for j in range(-rr, rr + 1)}
                        if z & belegt:
                            ok = False
                            break
                        zellen |= z
                    folge.append((ch, p, ang))
                    x += av
                if ok and any(abs(math.atan2(math.sin(u - v), math.cos(u - v))) > 0.6 for u, v in zip(winkel, winkel[1:])):
                    ok = False
                if not ok:
                    pos += 3
                    continue
                belegt.update(zellen)
                c.set_source_rgb(*(akz if name == held else ink))
                for ch, p, ang in folge:
                    c.save()
                    c.translate(*p)
                    c.rotate(ang)
                    c.move_to(0, fs * 0.35)
                    c.show_text(ch)
                    c.restore()
                gesetzt += 1
                pos += ww + luecke
            return gesetzt

        for name, rg, zs in zuege:
            for zug in zs:
                if len(zug) > 1:
                    # passt der Name nicht, wird er schrittweise kleiner gesetzt
                    for faktor in (1.0, 0.8, 0.62):
                        if setzen(name, rg, zug, faktor):
                            break
        c.restore()
        c.set_source_rgb(*ink)
        c.set_line_width(0.6)
        c.rectangle(x0, y0, w, h)
        c.stroke()
        text(c, titel.upper(), 250, hv - 68, "Cormorant Garamond", 50, ink, True, 6)
        text(c, f"{stadt.upper()}  ·  NUR AUS SEINEN STRASSENNAMEN", 250, hv - 43, "Montserrat", 8.5, akz, True, 2.5)
        text(c, "Kartendaten © OpenStreetMap-Mitwirkende", 250, hv - 16, "Montserrat", 5, ink)

    return zeichne
