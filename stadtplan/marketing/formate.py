"""Weitere Videoarten fuer serie.py, damit nicht alles gleich aussieht: quiz (Stadt erraten),
chat (Geschenkidee als Nachrichtenverlauf) und wahl (vier Farben zum Abstimmen)."""
import math
import subprocess
from argparse import Namespace

from PIL import Image, ImageDraw

import serie as S

B, H, W_, D_, ROT = S.B, S.H, S.W_, S.D_, S.ROT


def poster(d, a, farbe, tmp):
    S.Z.poster(d, a, farbe, f"{tmp}/{farbe}.pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", f"{tmp}/{farbe}.pdf", f"{tmp}/{farbe}"], check=True)
    return Image.open(f"{tmp}/{farbe}.png").convert("RGB")


def schluss_bild(bild_, zeile, s, hinten):
    b = Image.new("RGB", (B, H), hinten)
    S.karte(b, bild_, int(600 + 16 * s), B / 2, 820)
    S.wort(b, zeile, 310, 66, D_ if S.hell(hinten) else W_, s + .001)
    S.wort(b, "ab 24 €", 1340, 118, W_, s - .2, grund=ROT)
    S.wort(b, "Versand gratis · mellivo.de", 1465, 50, D_ if S.hell(hinten) else W_, s - .4)
    return b


# ---------------------------------------------------------------- Quiz
STAEDTE = ["Hamburg", "München", "Köln", "Berlin", "Frankfurt am Main", "Leipzig", "Dresden", "Münster",
           "Freiburg im Breisgau", "Bremen", "Nürnberg", "Stuttgart", "Hannover", "Heidelberg", "Lübeck", "Erfurt"]


def quiz(nummer, tmp):
    stadt = STAEDTE[(nummer * 5) % len(STAEDTE)]
    t = S.Z.karte.D._nominatim(stadt)[0]
    lat, lon = float(t["lat"]), float(t["lon"])
    d, _, _ = S.Z.daten_holen(lat, lon, 900)
    mitte = d.roads[0]["line"].centroid
    xs = [p for r in d.roads for p in r["line"].coords]
    mitte_x = sorted(p[0] for p in xs)[len(xs) // 2]
    mitte_y = sorted(p[1] for p in xs)[len(xs) // 2]
    wege = [(S.Z.BREITE.get(r["hw"], .6), [(x - mitte_x, mitte_y - y) for x, y in r["line"].coords]) for r in d.roads]
    wege.sort(key=lambda w: math.hypot(*w[1][0]))
    falsch = [STAEDTE[(nummer * 5 + k) % len(STAEDTE)] for k in (3, 7)]
    wahl = [falsch[0], falsch[1]]
    wahl.insert(nummer % 3, stadt)
    papier, tinte = [((246, 241, 230), (25, 28, 40)), ((20, 34, 60), (240, 232, 210)), ((238, 226, 220), (90, 20, 34))][nummer % 3]

    def karte_(anteil, zoom):
        fl = S.cairo.ImageSurface(S.cairo.FORMAT_ARGB32, B, H)
        c = S.cairo.Context(fl)
        c.set_source_rgb(*(x / 255 for x in papier))
        c.paint()
        c.arc(B / 2, 780, 370, 0, 2 * math.pi)
        c.clip()
        c.translate(B / 2, 780)
        zoom *= .74
        c.scale(zoom, zoom)
        c.set_source_rgb(*(x / 255 for x in tinte))
        c.set_line_cap(S.cairo.LINE_CAP_ROUND)
        for br, pts in wege[:int(len(wege) * anteil)]:
            c.set_line_width(max(1.2, br * .9) / zoom * .9)
            c.move_to(*pts[0])
            for p in pts[1:]:
                c.line_to(*p)
            c.stroke()
        fl.flush()
        return Image.frombuffer("RGBA", (B, H), bytes(fl.get_data()), "raw", "BGRA", 0, 1).convert("RGB")

    a = Namespace(lat=lat, lon=lon, radius=900, titel=stadt.split(" ")[0], namen="Deine Stadt", zeile=stadt)
    bild_ = poster(d, a, "weiss", tmp)

    def bild(zeit):
        if zeit < 8.0:
            geloest = zeit >= 5.6
            b = karte_(S.weich((zeit + .5) / 3.0), .95 - .34 * S.weich(zeit / 5.0))
            S.wort(b, "Erkennst du die Stadt?", 320, 76, W_, zeit + .2, grund=D_)
            d_ = ImageDraw.Draw(b)
            for i, name in enumerate(wahl):
                y = 1180 + i * 112
                if zeit < .5 + i * .25:
                    continue
                richtig = geloest and name == stadt
                d_.rounded_rectangle([200, y, B - 200, y + 96], 48, fill=(34, 140, 80) if richtig else W_,
                                     outline=D_, width=4)
                d_.text((B / 2, y + 48), f"{'ABC'[i]}   {name}", font=S.schrift(46), fill=W_ if richtig else D_, anchor="mm")
            if 2.6 <= zeit < 5.6:
                rest = 5.6 - zeit
                d_.ellipse([810, 390, 970, 550], fill=ROT, outline=W_, width=6)  # neben der Karte, nicht darauf
                d_.text((890, 470), str(int(rest) + 1), font=S.schrift(96), fill=W_, anchor="mm")
            if geloest:
                S.wort(b, "Richtig geraten?", 430, 58, W_, zeit - 5.7, grund=ROT)
            return b
        return schluss_bild(bild_, "Und deine Stadt?", zeit - 8.0, ROT)

    text = (f"Erkennst du die Stadt? Schreib A, B oder C, bevor die Zeit um ist 👇 Deine Stadt als Poster: mellivo.de\n\n"
            f"#stadtquiz #errätstdu #stadtplanposter #wanddeko")
    return bild, text, [2.6, 3.6, 4.6, 5.6, 8.0], (), f"quiz: {stadt}"


# ---------------------------------------------------------------- Chat
# (Gegenueber, [(von mir?, Text)], Ueberschrift aufs Poster, Namen, Beschreibung, Schlagworte)
CHATS = [
    ("Jule", [(False, "Lisa zieht Samstag ein 😬"), (True, "und wir haben NICHTS"), (False, "Pflanze?"),
              (True, "sie hat 14"), (False, "Gutschein?"), (True, "bitte nicht")],
     "Angekommen", "Lisa", "Die Gruppe fünf Tage vor jedem Einzug 👇", "#einzugsgeschenk #freundinnen"),
    ("Bruder", [(False, "Mama wird 60"), (True, "ich weiß"), (False, "sie will „nichts“"), (True, "also Blumen?"),
                (False, "wie letztes Jahr? und davor?"), (True, "ok ok")],
     "Daheim", "Familie Becker", "Schick das deinem Bruder oder deiner Schwester 👇", "#geschenkfürmama #geschwister"),
    ("Schatz", [(False, "weißt du noch, wo wir uns getroffen haben?"), (True, "klar"), (False, "welche Straße?"),
                (True, "äh"), (False, "…"), (True, "warte")],
     "Unser Anfang", "Jana & Tim", "Markier die Person, die die Straße vergessen hat 👇", "#jahrestag #paare"),
    ("WG-Gruppe", [(False, "Max zieht aus 😢"), (True, "Abschiedsgeschenk?"), (False, "Bierkasten"),
                   (True, "der ist Sonntag leer"), (False, "stimmt"), (True, "ich hab was")],
     "Unsere WG", "Max, Ben & Ida", "Für die Person, die aus eurer WG auszieht 👇", "#wgleben #abschied"),
]


def chat(nummer, tmp):
    wer, verlauf, titel, namen, text, tags = CHATS[nummer % len(CHATS)]
    d, lat, lon, stadt, strasse, _ = S.ort_laden(nummer + 31, tmp)
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    bild_ = poster(d, a, ["weiss", "schwarz", "salbei", "haeuser"][nummer % 4], tmp)
    mini = bild_.resize((400, round(400 * bild_.height / bild_.width)), Image.LANCZOS)
    dunkel = nummer % 2 == 0
    grund, grau, schwarz = ((16, 18, 24), (44, 48, 58), W_) if dunkel else ((242, 240, 236), W_, D_)
    zeiten = [0.0] + [.75 + i * .85 for i in range(len(verlauf) - 1)]  # erste Nachricht steht sofort da
    antwort = zeiten[-1] + .9  # danach kommt das Posterbild
    f = S.schrift(48, False)

    def umbrechen(s):
        d_ = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        zeilen = [""]
        for w in s.split(" "):
            probe = (zeilen[-1] + " " + w).strip()
            if d_.textlength(probe.replace("😬", "").replace("😢", ""), font=f) > 640 and zeilen[-1]:
                zeilen.append(w)
            else:
                zeilen[-1] = probe
        return [z.replace("😬", "").replace("😢", "").strip() for z in zeilen]

    blasen = [(z, ich, umbrechen(s)) for z, (ich, s) in zip(zeiten, verlauf)]

    def bild(t):
        if t >= 8.6:
            return schluss_bild(bild_, f"{strasse}, {stadt}", t - 8.6, grund)
        b = Image.new("RGB", (B, H), grund)
        d_ = ImageDraw.Draw(b)
        sicht = []
        for z, ich, zeilen in blasen:
            if t >= z:
                breit = max(d_.textlength(x, font=f) for x in zeilen) + 76
                sicht.append(("text", z, ich, zeilen, breit, 62 * len(zeilen) + 46))
        if t >= antwort:
            sicht.append(("bild", antwort, True, None, mini.width + 32, mini.height + 32))
        if t >= antwort + 1.1:
            sicht.append(("text", antwort + 1.1, False, ["WO hast du das her"], d_.textlength("WO hast du das her", font=f) + 76, 108))
        hoch = sum(s[5] + 26 for s in sicht)
        y = 440 - max(0, hoch - 1040)
        for art, z, ich, zeilen, breit, h in sicht:
            k = S.weich((t - z) / .18) if z else 1
            x = B - 160 - breit if ich else 50
            yy = y + (1 - k) * 40
            d_.rounded_rectangle([x, yy, x + breit, yy + h], 40, fill=ROT if ich else grau)
            if art == "bild":
                b.paste(mini, (int(x + 16), int(yy + 16)))
            else:
                for i, zeile in enumerate(zeilen):
                    d_.text((x + 38, yy + 54 + i * 62), zeile, font=f, fill=W_ if ich else schwarz, anchor="lm")
            y += h + 26
        naechste = next(((z, ich) for z, ich, _ in blasen if z > t), None)
        if naechste and not naechste[1] and naechste[0] - t < .5:  # Gegenueber tippt
            d_.rounded_rectangle([50, y, 230, y + 90], 40, fill=grau)
            for i in range(3):
                r = 12 + 4 * math.sin(t * 14 - i)
                d_.ellipse([90 + i * 45 - r, y + 45 - r, 90 + i * 45 + r, y + 45 + r], fill=(140, 140, 150))
        d_.rectangle([0, 0, B, 400], fill=grau)
        d_.ellipse([60, 245, 180, 365], fill=ROT)
        d_.text((120, 305), wer[0], font=S.schrift(60), fill=W_, anchor="mm")
        d_.text((215, 305), wer, font=S.schrift(56), fill=schwarz, anchor="lm")
        return b

    beschreibung = f"{text} Zuhause-Poster mit Straße und Namen: mellivo.de\n\n#stadtplanposter #chatstory {tags}"
    return bild, beschreibung, zeiten[1:] + [antwort, antwort + 1.1, 8.6], (), f"chat {wer}: {strasse}, {stadt}"


# ---------------------------------------------------------------- Farbwahl
def wahl(nummer, tmp):
    d, lat, lon, stadt, strasse, _ = S.ort_laden(nummer + 57, tmp)
    titel, namen = [("Zuhause", "Mara & Jan"), ("Unser Nest", "Familie Kaya"), ("Angekommen", "Noah"),
                    ("Lieblingsort", "Mila & Ben")][nummer % 4]
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    bilder = [poster(d, a, f, tmp) for f in ("weiss", "schwarz", "salbei", "haeuser")]
    grund = [(222, 214, 200), (36, 54, 42), (120, 24, 40), (214, 222, 232)][nummer % 4]
    tinte = D_ if S.hell(grund) else W_
    orte = [(320, 660), (740, 660), (320, 1180), (740, 1180)]

    def nummer_(b, i, x, y, r=54):
        d_ = ImageDraw.Draw(b)
        d_.ellipse([x - r, y - r, x + r, y + r], fill=ROT, outline=W_, width=6)
        d_.text((x, y), str(i + 1), font=S.schrift(r), fill=W_, anchor="mm")

    def bild(t):
        b = Image.new("RGB", (B, H), grund)
        if t < 3.0 or t >= 8.6:
            s = t if t < 3.0 else t - 8.6
            for i, (x, y) in enumerate(orte):
                k = S.weich((s + .25 - i * .12) / .25) if t < 3.0 else 1
                if k > .05:
                    S.karte(b, bilder[i], int(340 * (.6 + .4 * k)), x, y)
                    nummer_(b, i, x - 150, y - 210)
            S.wort(b, "Welches nimmst du?" if t < 3.0 else "Schreib 1, 2, 3 oder 4 👇".replace(" 👇", ""), 320, 74, tinte, s + .2)
            if t >= 8.6:
                S.wort(b, "ab 24 € · mellivo.de", 1475, 56, W_, s - .3, grund=ROT)
            return b
        i = min(3, int((t - 3.0) / 1.4))
        s = (t - 3.0) - i * 1.4
        k = 1 - (1 - min(1, s / .35)) ** 3
        S.karte(b, bilder[i], int(670 + 22 * s), B / 2 + (1 - k) * 900, 990)
        nummer_(b, i, 150, 340, 68)
        S.wort(b, ["Weiß", "Schwarz", "Salbei", "Mit Häusern"][i], 340, 86, tinte, s + .001)
        return b

    text = (f"1, 2, 3 oder 4? Schreib deine Farbe in die Kommentare 👇 Deine Straße als Poster: mellivo.de\n\n"
            f"#stadtplanposter #wohnideen #wanddeko #{S.stadt_tag(stadt)}")
    return bild, text, [3.0, 4.4, 5.8, 7.2, 8.6], (), f"wahl: {strasse}, {stadt}"


FORMATE = {"quiz": quiz, "chat": chat, "wahl": wahl}
