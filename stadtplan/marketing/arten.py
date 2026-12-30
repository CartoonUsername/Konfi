"""Weitere Videoarten. Jede Funktion zeigt 0 bis 8,6 Sekunden, danach folgt das Schlussbild mit Preis.

Neue Art: eine Funktion mit @art(Schluessel, Ueberschrift, Aufforderung, Schlagworte, Hintergrund) anlegen;
sie bekommt den Kontext c und gibt zeichne(b, d, t) zurueck.
"""
import math
from argparse import Namespace

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import serie as S
from formate import poster, schluss_bild

B, H, W, D, R = S.B, S.H, S.W_, S.D_, S.ROT
CREME, NACHT, SALBEI, TANNE, BLAU = (245, 240, 230), (18, 20, 32), (214, 224, 208), (30, 66, 52), (28, 48, 92)
SENF, KORALLE, FLIEDER, HIMMEL, BRAUN = (240, 190, 50), (232, 108, 82), (196, 182, 224), (178, 210, 232), (110, 76, 52)
GRAU, GRUEN = (150, 150, 158), (34, 140, 80)
ARTEN = {}


def art(key, kopf, cta, tags, bg, ende="Deine Straße als Poster"):
    def merken(f):
        ARTEN[key] = (kopf, cta, tags, bg, ende, f)
        return f
    return merken


# ---------------------------------------------------------------- Werkzeuge
def ein(t, ab, dauer=.3):
    return S.weich((t - ab) / dauer)


def txt(d, x, y, s, gr, farbe, anker="mm", fett=True, breit=900):
    while gr > 14 and d.textlength(s, font=S.schrift(gr, fett)) > breit:
        gr -= 2
    d.text((x, y), s, font=S.schrift(gr, fett), fill=farbe, anchor=anker)


def box(d, x0, y0, x1, y1, fill=W, r=28, outline=None, width=4):
    if x1 - x0 > 2 and y1 - y0 > 2:
        d.rounded_rectangle([x0, y0, x1, y1], min(r, (x1 - x0) / 2, (y1 - y0) / 2), fill=fill, outline=outline,
                            width=width)


def herz(d, x, y, r, farbe=R):
    d.ellipse([x - r, y - r * .8, x, y + r * .2], fill=farbe)
    d.ellipse([x, y - r * .8, x + r, y + r * .2], fill=farbe)
    d.polygon([(x - r * .96, y - r * .1), (x + r * .96, y - r * .1), (x, y + r)], fill=farbe)


def stern(d, x, y, r, farbe=SENF):
    d.polygon([(x + math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * .45),
                y - math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * .45)) for i in range(10)], fill=farbe)


def haken(d, x, y, r, farbe=GRUEN, dick=12):
    d.line([(x - r, y), (x - r * .3, y + r * .65), (x + r, y - r * .7)], fill=farbe, width=dick, joint="curve")


def tippt(s, t, ab, tempo=14):
    return s[:max(0, int((t - ab) * tempo))]


def maske():
    return Image.new("L", (B, H), 0)


class Kontext:
    def __init__(self, nummer, tmp, versatz):
        self.n, self.tmp = nummer, tmp
        self.d, self.lat, self.lon, self.stadt, self.strasse, _ = S.ort_laden(nummer + versatz, tmp)
        self.rng = np.random.default_rng(nummer * 101 + versatz)
        self.name = ["Mia", "Noah", "Lea", "Ben", "Emma", "Paul", "Lina", "Jonas", "Sara", "Elias", "Aylin",
                     "Finn", "Nele", "Can", "Ida", "Luis"][(nummer + versatz) % 16]
        self.farbe = ["weiss", "schwarz", "salbei", "haeuser"][(nummer + versatz) % 4]
        self._poster = {}

    def poster(self, farbe=None):
        farbe = farbe or self.farbe
        if farbe not in self._poster:
            a = Namespace(lat=self.lat, lon=self.lon, radius=450, titel="Zuhause", namen=f"Für {self.name}",
                          zeile=f"{self.strasse}  ·  {self.stadt}")
            self._poster[farbe] = poster(self.d, a, farbe, self.tmp).copy()
        return self._poster[farbe]

    def klein(self, breit, farbe=None):
        farbe = farbe or self.farbe
        key = (farbe, breit)
        if key not in self._poster:
            p = self.poster(farbe)
            self._poster[key] = p.resize((breit, round(breit * p.height / p.width)), Image.LANCZOS, reducing_gap=3)
        return self._poster[key]

    def lege(self, b, breit, x, y, winkel=0, farbe=None):
        S.karte(b, self.poster(farbe), max(20, int(breit)), x, y, winkel)

    def voll(self, grund, breit=640, x=B // 2, y=960, farbe=None):
        """Ebene in Bildgroesse mit dem Poster: Vorlage fuer alle Enthuellungen."""
        ebene = Image.new("RGB", (B, H), grund)
        self.lege(ebene, breit, x, y, farbe=farbe)
        return ebene

    def wege(self, cx, cy, mass):
        linien = [list(r["line"].coords) for r in self.d.roads]
        alle = np.array([p for l in linien for p in l])
        mx, my = np.median(alle[:, 0]), np.median(alle[:, 1])
        f = mass / 450
        out = [[(cx + (x - mx) * f, cy - (y - my) * f) for x, y in l] for l in linien]
        out.sort(key=lambda l: math.hypot(l[0][0] - cx, l[0][1] - cy))
        return out


# ================================================================ Enthuellungen
def _enthuellung(key, kopf, cta, tags, bg, deckel, form):
    """form(d, t, k, c) malt in die Maske, was vom Poster schon zu sehen ist (k laeuft von 0 bis 1)."""
    @art(key, kopf, cta, tags, bg)
    def f(c):
        unten = c.voll(bg)

        def z(b, d, t):
            oben = b.copy()
            box(ImageDraw.Draw(oben), 220, 510, 860, 1415, fill=deckel, r=10)
            txt(ImageDraw.Draw(oben), 540, 962, "?", 300, W if not S.hell(deckel) else D)
            m = maske()
            k = ein(t, .8, 5.0)
            form(ImageDraw.Draw(m), t, k, c)
            b.paste(Image.composite(unten, oben, m), (0, 0))
        return z


def _rubbeln(d, t, k, c):
    n = int(k * 46)
    for i in range(n):
        y = 500 + (i % 16) * 62 + (i // 16) * 21
        d.line([(190 + (i * 53) % 90, y), (890 - (i * 31) % 90, y + 40)], fill=255, width=58)
    if k >= 1:
        d.rectangle([0, 0, B, H], fill=255)


def _lampe(d, t, k, c):
    x = 540 + 260 * math.sin(t * 1.9)
    y = 960 + 340 * math.sin(t * 1.3 + 1)
    r = 170 + max(0, t - 5.5) * 500
    d.ellipse([x - r, y - r, x + r, y + r], fill=255)


def _kacheln(d, t, k, c):
    folge = np.random.default_rng(c.n).permutation(48)
    for i in folge[:int(k * 48)]:
        x, y = 210 + (i % 6) * 110, 500 + (i // 6) * 116
        d.rectangle([x, y, x + 111, y + 117], fill=255)


def _radar(d, t, k, c):
    d.pieslice([-200, 220, 1280, 1700], -90, -90 + 360 * k + .1, fill=255)


def _regen(d, t, k, c):
    r = np.random.default_rng(c.n + 5)
    for i in range(int(k * 420)):
        x, y = r.uniform(200, 880), r.uniform(480, 1440)
        d.ellipse([x - 48, y - 48, x + 48, y + 48], fill=255)
    if k >= 1:
        d.rectangle([0, 0, B, H], fill=255)


_enthuellung("rubbellos", "Rubbel dein Geschenk frei", "Wem schenkst du es?", "#rubbellos #geschenkidee", KORALLE, GRAU, _rubbeln)
_enthuellung("taschenlampe", "Stromausfall. Was hängt da?", "Errätst du es?", "#nachts #wanddeko", NACHT, (8, 8, 12), _lampe)
_enthuellung("puzzle", "Erkennst du es, bevor es fertig ist?", "Schreib stopp, wenn du es weißt", "#puzzle #rätsel", BLAU, FLIEDER, _kacheln)
_enthuellung("radar", "Suche läuft: dein Zuhause", "Gefunden? Markier jemanden", "#radar #heimat", NACHT, TANNE, _radar)
_enthuellung("regen", "Jeder Tropfen verrät mehr", "Was siehst du zuerst?", "#regentag #gemütlich", (90, 104, 124), (60, 70, 90), _regen)
@art("pixel", "Erst verpixelt, dann verliebt", "Wann hast du es erkannt?", "#pixel #rätsel", FLIEDER)
def _pixel(c):
    voll = c.voll(FLIEDER)

    def z(b, d, t):
        stufe = [60, 40, 28, 20, 12, 8, 4, 1][min(7, int(t / .8))]
        teil = voll.crop((160, 460, 920, 1470))
        klein = teil.resize((760 // stufe, 1010 // stufe), Image.BILINEAR)
        b.paste(klein.resize((760, 1010), Image.NEAREST), (160, 460))
    return z


@art("schaerfe", "Brille auf oder ab?", "Wer braucht bei euch eine Brille?", "#brille #scharfsehen", HIMMEL)
def _schaerfe(c):
    voll = c.voll(HIMMEL)

    def z(b, d, t):
        r = 26 * (1 - ein(t, 1.0, 5.0))
        teil = voll.crop((160, 460, 920, 1470))
        b.paste(teil.filter(ImageFilter.GaussianBlur(r)) if r > .4 else teil, (160, 460))
    return z


@art("foto", "Ein Foto, das sich entwickelt", "Welche Erinnerung wäre deins?", "#polaroid #erinnerung", BRAUN)
def _foto(c):
    bild_ = c.klein(560)

    def z(b, d, t):
        x, y = 540, 520 - 500 * (1 - ein(t, 0, .7))
        box(d, x - 320, y, x + 320, y + 960, fill=W, r=8)
        d.rectangle([x - 280, y + 40, x + 280, y + 40 + bild_.height], fill=(60, 52, 44))
        k = ein(t, 1.2, 5.0)
        grau = Image.new("RGB", bild_.size, (60, 52, 44))
        b.paste(Image.blend(grau, bild_, k), (x - 280, int(y + 40)))
        txt(d, x, y + 900, tippt(c.strasse, t, 5.0), 40, D, fett=False, breit=580)
    return z


@art("lupe", "Unter der Lupe", "Findest du deinen Lieblingsort?", "#lupe #details", SALBEI)
def _lupe(c):
    voll = c.voll(SALBEI)
    gross = c.klein(1500)

    def z(b, d, t):
        b.paste(voll.crop((0, 460, B, 1470)), (0, 460))
        x = 540 + 190 * math.sin(t * 1.4)
        y = 830 + 210 * math.sin(t * .9)
        fx, fy = (x - 220) / 640, (y - 507) / 905
        teil = gross.crop((int(fx * 1500 - 190), int(fy * gross.height - 190), int(fx * 1500 + 190), int(fy * gross.height + 190)))
        m = Image.new("L", (380, 380), 0)
        ImageDraw.Draw(m).ellipse([0, 0, 379, 379], fill=255)
        b.paste(teil, (int(x - 190), int(y - 190)), m)
        d.ellipse([x - 196, y - 196, x + 196, y + 196], outline=D, width=16)
        d.line([(x + 140, y + 140), (x + 270, y + 270)], fill=D, width=40)
    return z


@art("schieber", "Vorher leer. Nachher ihr.", "Vorher oder nachher?", "#vorhernachher #wohnzimmer", CREME)
def _schieber(c):
    nachher = c.voll((228, 216, 196))

    def z(b, d, t):
        vorher = Image.new("RGB", (B, H), (190, 190, 190))
        x = int(980 - 880 * (.5 - .5 * math.cos(math.pi * ein(t, .6, 6.5) * 1)))
        b.paste(vorher.crop((0, 500, x, 1430)), (0, 500))
        b.paste(nachher.crop((x, 500, B, 1430)), (x, 500))
        if x > 760:
            txt(d, 480, 900, "Leere Wand.", 66, D)
        d.line([(x, 480), (x, 1450)], fill=W, width=12)
        d.ellipse([x - 48, 917, x + 48, 1013], fill=R, outline=W, width=8)
        if x > 420:
            txt(d, 130, 1390, "VORHER", 44, D, "lm")
    return z


@art("zoomraus", "Weiter raus. Noch weiter.", "Ab wann erkennst du es?", "#zoom #rätsel", NACHT)
def _zoomraus(c):
    gross = c.klein(2000)

    def z(b, d, t):
        k = ein(t, .3, 5.5)
        breit = 260 + 1740 * k ** 2
        cx, cy = 1000, 1100 + (gross.height / 2 - 1100) * k
        teil = gross.crop((int(cx - breit / 2), int(cy - breit * .707), int(cx + breit / 2), int(cy + breit * .707)))
        b.paste(teil.resize((640, 905), Image.BILINEAR), (220, 510))
    return z


@art("kratzspur", "Dein Viertel zeichnet sich selbst", "Welche Linie ist dein Schulweg?", "#zeichnen #linien", (24, 28, 44))
def _zeichnen(c):
    linien = c.wege(540, 960, 520)
    fl = Image.new("RGB", (B, H), (24, 28, 44))
    fd = ImageDraw.Draw(fl)
    stand = [0]

    def z(b, d, t):
        n = int(len(linien) * ein(t, .2, 6.5))
        for l in linien[stand[0]:n]:
            fd.line(l, fill=CREME, width=4)
        stand[0] = max(stand[0], n)
        b.paste(fl.crop((0, 450, B, 1480)), (0, 450))
        if t > 6.8:
            herz(d, 540, 960, 46 * ein(t, 6.8, .3))
    return z


@art("neon", "Leuchtreklame für euer Zuhause", "In welcher Farbe würde eure Straße leuchten?", "#neon #nachtleben", (10, 8, 20))
def _neon(c):
    linien = c.wege(540, 1000, 520)
    fl = Image.new("RGB", (B, H), (0, 0, 0))
    fd = ImageDraw.Draw(fl)
    farbe = [(255, 60, 180), (60, 230, 255), (170, 255, 80)][c.n % 3]
    for l in linien:
        fd.line([p for p in l], fill=farbe, width=5)
    glimm = ImageChops.add(fl, fl.filter(ImageFilter.GaussianBlur(14)))
    grund = Image.new("RGB", (B, H), (10, 8, 20))
    hell = ImageChops.add(grund, glimm)

    def z(b, d, t):
        an = t > 1.6 or int(t * 9) % 3 == 0
        if t > .5 and an:
            m = maske()
            ImageDraw.Draw(m).ellipse([60, 520, 1020, 1480], fill=255)
            b.paste(hell, (0, 0), m)
        txt(d, 540, 520, c.strasse, 56, farbe if an else GRAU)
    return z


# ================================================================ Handy und Apps
def _handy(d, farbe=W):
    box(d, 170, 440, 910, 1490, fill=D, r=80)
    box(d, 190, 462, 890, 1468, fill=farbe, r=62)
    box(d, 430, 480, 650, 512, fill=D, r=16)


@art("suche", "Du suchst noch ein Geschenk?", "Was hast du zuletzt gegoogelt?", "#suchen #geschenksuche", BLAU)
def _suche(c):
    def z(b, d, t):
        _handy(d)
        box(d, 220, 550, 860, 650, fill=(240, 240, 244), r=50)
        txt(d, 250, 600, tippt("geschenk das keiner hat", t, .4, 11) + ("|" if int(t * 3) % 2 else ""), 40, D, "lm", False)
        for i, s in enumerate(["Socken (hat er)", "Tasse (hat sie)", "Gutschein (einfallslos)", "Eure Straße als Poster"]):
            if t > 2.9 + i * .6:
                y = 700 + i * 110
                box(d, 220, y, 860, y + 92, fill=R if i == 3 else (246, 246, 248), r=20)
                txt(d, 250, y + 46, s, 36, W if i == 3 else GRAU, "lm", i == 3, 590)
    return z


@art("navi", "Route nach Hause wird berechnet", "Wie lange brauchst du heim?", "#navi #heimfahrt", (36, 40, 52))
def _navi(c):
    linien = c.wege(540, 900, 620)
    weg = [(180, 1300), (330, 1300), (330, 1100), (520, 1100), (520, 960), (700, 960), (700, 780), (640, 780)]

    def z(b, d, t):
        for l in linien:
            d.line(l, fill=(78, 86, 108), width=7)
        d.rectangle([0, 0, B, 440], fill=(36, 40, 52))
        k = ein(t, .5, 5.5) * (len(weg) - 1)
        i = min(int(k), len(weg) - 2)
        (x0, y0), (x1, y1) = weg[i], weg[i + 1]
        x, y = x0 + (x1 - x0) * (k - i), y0 + (y1 - y0) * (k - i)
        d.line(weg[:i + 1] + [(x, y)], fill=(60, 150, 255), width=26, joint="curve")
        d.ellipse([x - 30, y - 30, x + 30, y + 30], fill=(60, 150, 255), outline=W, width=8)
        box(d, 90, 440, 990, 570, fill=GRUEN)
        txt(d, 540, 505, "Du hast dein Ziel erreicht" if t > 6 else f"Noch {max(1, int(900 - t * 150))} m bis zuhause", 46, W)
        if t > 6.2:
            herz(d, 640, 760, 50 * ein(t, 6.2, .3))
            box(d, 90, 1340, 990, 1470, fill=W)
            txt(d, 540, 1405, c.strasse, 52, D)
    return z


@art("mitteilungen", "Dein Handy um 0:00 Uhr", "Wessen Geburtstag vergisst du fast?", "#geburtstag #erinnerung", (40, 30, 70))
def _mitteilungen(c):
    def z(b, d, t):
        _handy(d, (60, 48, 100))
        txt(d, 540, 640, "00:00", 130, W)
        for i, (wer, s) in enumerate([("Kalender", f"Heute: {c.name} hat Geburtstag!"), ("Gehirn", "Geschenk: keins."),
                                      ("Mama", "Du denkst doch dran?"), ("Mellivo", "Ihre Straße als Poster.")]):
            k = ein(t, .6 + i * 1.3, .3)
            if k:
                y = 760 + i * 165 + (1 - k) * 80
                box(d, 215, y, 865, y + 145, fill=R if i == 3 else W)
                txt(d, 245, y + 42, wer, 30, W if i == 3 else GRAU, "lm")
                txt(d, 245, y + 100, s, 38, W if i == 3 else D, "lm", breit=590)
    return z


@art("swipe", "Geschenk-Dating: links oder rechts?", "Links oder rechts?", "#dating #match", KORALLE)
def _swipe(c):
    karten = ["Duftkerze", "Socken-Abo", "Grillzange", "Eure Straße"]

    def z(b, d, t):
        i = min(3, int(t / 1.6))
        s = t - i * 1.6
        x = 540 - (ein(s, .9, .5) * 1100 if i < 3 else 0)
        box(d, x - 340, 500, x + 340, 1330, fill=W, r=40)
        if i < 3:
            txt(d, x, 860, karten[i], 76, D, breit=600)
            txt(d, x, 980, "0 km Persönlichkeit", 36, GRAU, fett=False)
            if s > .8:
                box(d, x - 130, 560, x + 130, 660, fill=None, outline=R, width=10)
                txt(d, x, 610, "NOPE", 60, R)
        else:
            c.lege(b, 470, 540, 890)
            if s > 1.0:
                box(d, 280, 1140, 800, 1260, fill=GRUEN)
                txt(d, 540, 1200, "IT'S A MATCH", 58, W, breit=480)
        d.ellipse([300, 1360, 420, 1480], fill=W)
        txt(d, 360, 1420, "X", 60, R)
        d.ellipse([660, 1360, 780, 1480], fill=W)
        herz(d, 720, 1418, 36, GRUEN)
    return z


@art("player", "Der Soundtrack eurer Straße", "Welches Lied gehört zu deiner Straße?", "#playlist #lieblingslied", (20, 22, 24))
def _player(c):
    def z(b, d, t):
        c.lege(b, 470, 540, 840)
        txt(d, 540, 1240, c.strasse, 50, W)
        txt(d, 540, 1305, f"{c.name} & die Nachbarn", 36, GRAU, fett=False)
        d.line([(160, 1370), (920, 1370)], fill=(70, 70, 76), width=10)
        x = 160 + 760 * t / 11
        d.line([(160, 1370), (x, 1370)], fill=(30, 215, 96), width=10)
        d.ellipse([x - 18, 1352, x + 18, 1388], fill=W)
        for i in range(24):
            h = 14 + 44 * abs(math.sin(t * 6 + i * 1.7))
            d.rectangle([168 + i * 31, 1440 - h / 2, 186 + i * 31, 1440 + h / 2], fill=(30, 215, 96))
    return z


@art("anruf", "Eingehender Anruf", "Wen solltest du mal wieder anrufen?", "#mama #heimweh", (16, 50, 60))
def _anruf(c):
    def z(b, d, t):
        _handy(d, (26, 40, 52))
        if t < 3.2:
            txt(d, 540, 640, "Mama", 90, W)
            txt(d, 540, 730, "ruft an …", 40, GRAU, fett=False)
            r = 20 * abs(math.sin(t * 7))
            d.ellipse([420 - r, 870 - r, 660 + r, 1110 + r], fill=R)
            txt(d, 540, 990, "M", 130, W)
            d.ellipse([280, 1260, 420, 1400], fill=R)
            d.ellipse([660, 1260, 800, 1400], fill=GRUEN)
        else:
            for i, s in enumerate(["„Wann kommst du heim?“", "„Dein Zimmer ist noch da.“", "„Die Straße auch.“"]):
                if t > 3.2 + i * 1.3:
                    txt(d, 540, 640 + i * 95, s, 40, W, fett=False, breit=640)
    return z


@art("sterne", "Bewertung für diese Straße", "Wie viele Sterne hat deine?", "#bewertung #nachbarschaft", W)
def _sterne(c):
    def z(b, d, t):
        txt(d, 540, 530, c.strasse, 60, D)
        for i in range(5):
            stern(d, 240 + i * 150, 660, 68, SENF if t > .8 + i * .35 else (226, 226, 226))
        for i, (s, wer) in enumerate([("„Bäcker um die Ecke. Unschlagbar.“", c.name), ("„Parkplatz? Nie. Liebe ich trotzdem.“", "Ali"),
                                      ("„Hier bin ich groß geworden.“", "Jule")]):
            if t > 2.8 + i * 1.3:
                y = 780 + i * 210
                box(d, 90, y, 990, y + 185, fill=(244, 242, 236))
                txt(d, 130, y + 70, s, 40, D, "lm", False, 820)
                txt(d, 130, y + 135, wer, 32, GRAU, "lm")
    return z


@art("umfrage", "Kurze Umfrage", "Stimm in den Kommentaren ab", "#umfrage #abstimmen", (80, 50, 160))
def _umfrage(c):
    def z(b, d, t):
        txt(d, 540, 520, "Wo wohnt dein Herz?", 60, W)
        for i, (s, p) in enumerate([("Wo ich aufgewachsen bin", 46), ("Wo ich jetzt wohne", 31), ("Bei Oma", 18), ("Im Urlaub", 5)]):
            y = 620 + i * 190
            box(d, 100, y, 980, y + 150, fill=(120, 92, 196))
            k = ein(t, 2.2, 1.6)
            box(d, 100, y, 100 + 880 * p / 50 * k + 2, y + 150, fill=R if i == 0 else FLIEDER)
            txt(d, 140, y + 75, s, 40, W if i == 0 else D, "lm", breit=620)
            if t > 3.6:
                txt(d, 950, y + 75, f"{p} %", 44, W, "rm")
    return z


@art("kassenbon", "Die ehrliche Quittung", "Was war dein teuerster Fehlkauf?", "#sparen #quittung", (70, 80, 90))
def _bon(c):
    posten = [("Deko vom Flohmarkt", "14,00"), ("Kunstdruck, hat jeder", "29,00"), ("Rahmen, falsche Größe", "18,00"),
              ("Blumen, verwelkt", "25,00"), ("Kerze Nr. 12", "12,00")]

    def z(b, d, t):
        unten = 560 + int(880 * ein(t, 0, 4.5))
        box(d, 200, 480, 880, max(500, unten), fill=W, r=4)
        txt(d, 540, 540, "QUITTUNG", 50, D)
        for i, (s, p) in enumerate(posten):
            y = 650 + i * 90
            if y < unten - 40:
                txt(d, 240, y, s, 32, D, "lm", False, 450)
                txt(d, 840, y, p, 32, D, "rm", False)
                if t > 4.8:
                    d.line([(235, y), (845, y)], fill=R, width=5)
        if unten > 1200:
            txt(d, 240, 1140, "SUMME: 98,00", 42, D, "lm")
        if t > 5.4:
            txt(d, 540, 1240, "Oder einmal richtig:", 40, R)
            txt(d, 540, 1310, "Eure Straße, ab 24 €", 46, D, breit=620)
    return z


@art("boarding", "Boarding: Nächster Halt Zuhause", "Wohin würdest du sofort fliegen?", "#reisen #fernweh", BLAU)
def _boarding(c):
    def z(b, d, t):
        x = (1 - ein(t, 0, .6)) * 1000
        box(d, 70 + x, 560, 1010 + x, 1180, fill=W)
        box(d, 70 + x, 560, 1010 + x, 680, fill=R)
        txt(d, 540 + x, 620, "BORDKARTE", 50, W)
        for i, (k, v) in enumerate([("PASSAGIER", c.name), ("VON", "Fernweh"), ("NACH", c.strasse), ("ORT", c.stadt), ("SITZ", "Sofa 1A")]):
            if t > .8 + i * .7:
                txt(d, 120 + x, 740 + i * 90, k, 30, GRAU, "lm")
                txt(d, 420 + x, 740 + i * 90, v, 46, D, "lm", breit=560)
        for i in range(52):
            d.rectangle([120 + i * 16 + x, 1210, 120 + i * 16 + x + (4 if i % 3 else 11), 1330], fill=W)
    return z


@art("anzeigetafel", "Abfahrten: dein Leben", "Wohin ging dein letzter Umzug?", "#bahnhof #umzug", (12, 14, 20))
def _tafel(c):
    reihen = ["ELTERNHAUS", "ERSTE WG", "EIGENE BUDE", "ZUSAMMEN", "ZUHAUSE"]
    abc = "ABCDEFGHIJKLMNOPRSTUW"

    def z(b, d, t):
        for i, s in enumerate(reihen):
            y = 560 + i * 165
            fertig = max(0, int((t - .5 - i * .8) * 12))
            for j in range(12):
                x = 96 + j * 74
                box(d, x, y, x + 68, y + 110, fill=(40, 42, 50), r=8)
                ziel = s[j] if j < len(s) else " "
                zeichen = ziel if j < fertig else abc[(int(t * 20) + i * 3 + j * 7) % len(abc)]
                txt(d, x + 34, y + 55, zeichen, 54, SENF if i == 4 else W)
                d.line([(x, y + 55), (x + 68, y + 55)], fill=(12, 14, 20), width=3)
    return z


# ================================================================ Papier und Gedrucktes
@art("postkarte", "Grüße von zuhause", "Wem würdest du diese Karte schicken?", "#postkarte #grüße", (120, 170, 190))
def _postkarte(c):
    def z(b, d, t):
        if t < 4.6:
            box(d, 80, 620, 1000, 1240, fill=CREME, r=8)
            d.line([(560, 670), (560, 1190)], fill=GRAU, width=4)
            box(d, 830, 660, 960, 820, fill=R, r=4)
            herz(d, 895, 738, 34, W)
            for i, s in enumerate(["Hallo " + c.name + "!", "Die Straße", "steht noch.", "Du fehlst.", "Komm bald."]):
                txt(d, 120, 730 + i * 100, tippt(s, t, .3 + i * .8), 42, D, "lm", False, 420)
            for i in range(3):
                d.line([(600, 940 + i * 90), (960, 940 + i * 90)], fill=GRAU, width=3)
            txt(d, 610, 910, c.strasse, 34, D, "lm", False, 350)
            txt(d, 610, 1000, c.stadt, 34, D, "lm", False, 350)
        else:
            c.lege(b, 600, 540, 960, 3 * (1 - ein(t, 4.6, 1)) * 8)
    return z


@art("zeitung", "Eilmeldung aus eurer Straße", "Was wäre deine Schlagzeile?", "#news #nachbarschaft", (60, 60, 66))
def _zeitung(c):
    fl = Image.new("RGB", (800, 960), (236, 230, 214))
    d0 = ImageDraw.Draw(fl)
    txt(d0, 400, 70, "STRASSENBLATT", 70, D)
    d0.line([(40, 130), (760, 130)], fill=D, width=8)
    txt(d0, 400, 200, "GESCHENK GEFUNDEN!", 56, D, breit=720)
    txt(d0, 400, 270, f"Anwohner der {c.strasse} begeistert", 30, D, fett=False, breit=720)
    fl.paste(c.klein(360), (40, 320))
    for i in range(20):
        d0.line([(430, 340 + i * 28), (760 - (i * 37) % 90, 340 + i * 28)], fill=(150, 146, 136), width=9)
    txt(d0, 400, 895, f"{c.stadt}: „Endlich keine Socken“", 34, R, breit=720)

    def z(b, d, t):
        k = ein(t, 0, 1.4)
        s = .1 + .9 * k + .03 * ein(t, 1.4, 6)
        g = fl.convert("RGBA").resize((int(800 * s), int(960 * s))).rotate((1 - k) * 720, Image.BICUBIC, expand=True)
        b.paste(g, (540 - g.width // 2, 960 - g.height // 2), g)
    return z


@art("kinoposter", "Ab heute im Wohnzimmer", "Wie hieße der Film eures Lebens?", "#kino #film", (8, 8, 10))
def _kino(c):
    def z(b, d, t):
        c.lege(b, 430 + 30 * t / 8.6, 540, 830)
        for i, (s, g) in enumerate([("EINE STRASSE.", 66), (f"EIN {c.name.upper()}.", 50), ("KEIN DRAMA.", 50)]):
            if t > 1 + i * 1.2:
                txt(d, 540, 1220 + i * 80, s, g, (232, 200, 120))
        if t > 5:
            for i in range(5):
                stern(d, 350 + i * 95, 1470, 34)
    return z


@art("lexikon", "Ein Wort, das jeder kennt", "Wie würdest du „Zuhause“ erklären?", "#zuhause #wörter", (250, 248, 242))
def _lexikon(c):
    def z(b, d, t):
        txt(d, 100, 570, "Zu·hau·se", 100, D, "lm")
        txt(d, 100, 660, "Substantiv, das", 38, GRAU, "lm", False)
        for i, s in enumerate(["1. Ort, an dem das WLAN", "    sich von selbst verbindet.", "2. Wo niemand fragt,",
                               "    warum du in Jogginghose bist.", f"3. Siehe: {c.strasse}."]):
            txt(d, 100, 770 + i * 80, tippt(s, t, .5 + i * 1.0, 28), 42, D, "lm", False, 880)
    return z


@art("brief", "Ein Brief an dein altes Ich", "Was würdest du dir schreiben?", "#brief #kindheit", (90, 60, 50))
def _brief(c):
    zeilen = [f"Liebes {c.name} von damals,", "", "du wolltest unbedingt weg.", "Jetzt vermisst du", "jeden Bordstein.",
              "", "Häng sie dir auf.", "Deine " + c.strasse + "."]

    def z(b, d, t):
        box(d, 110, 470, 970, 1480, fill=CREME, r=8)
        for i, s in enumerate(zeilen):
            txt(d, 170, 580 + i * 95, tippt(s, t, .3 + i * .75, 24), 44, D, "lm", False, 750)
    return z


@art("film", "Filmstreifen eurer Jahre", "Welches Jahr war das beste?", "#analog #erinnerungen", (30, 26, 22))
def _filmstreifen(c):
    farben = ["weiss", "schwarz", "salbei", "haeuser"]
    jahre = ["2019", "2021", "2023", "heute"]

    def z(b, d, t):
        verschiebung = min(3, t / 2.0)
        for i in range(4):
            x = 540 + (i - verschiebung) * 620
            if -320 < x < 1400:
                box(d, x - 300, 520, x + 300, 1440, fill=(8, 8, 8), r=4)
                for j in range(8):
                    for y in (540, 1390):
                        box(d, x - 280 + j * 72, y, x - 240 + j * 72, y + 30, fill=CREME, r=6)
                b.paste(c.klein(490, farben[i]), (int(x - 245), 600))
                txt(d, x, 1330, jahre[i], 40, SENF)
    return z


@art("galerie", "Aus einem werden sechs", "Wie viele hängen bei dir?", "#galerywall #wandgestaltung", (222, 214, 200))
def _galerie(c):
    farben = ["weiss", "schwarz", "salbei", "haeuser", "schwarz", "weiss"]

    def z(b, d, t):
        for i, farbe in enumerate(farben):
            if t > .4 + i * .9:
                x, y = 250 + (i % 3) * 290, 720 + (i // 3) * 480
                k = ein(t, .4 + i * .9, .3)
                c.lege(b, 260 * (1.5 - .5 * k), x, y - 120 * (1 - k), farbe=farbe)
    return z


@art("stapel", "Zieh eine Karte", "Welche hättest du genommen?", "#kartenspiel #auswahl", (20, 90, 70))
def _stapel(c):
    farben = ["haeuser", "salbei", "schwarz", "weiss"]

    def z(b, d, t):
        for i, farbe in enumerate(farben):
            weg = ein(t, 1.2 + i * 1.6, .6) if i < 3 else 0
            oben = farben[::-1]
        for i in range(3, -1, -1):
            weg = ein(t, 1.2 + i * 1.6, .6) if i < 3 else 0
            if weg < 1:
                c.lege(b, 560, 540 + weg * 900 * (-1) ** i + (i * 14), 960 - i * 14, weg * 30 * (-1) ** (i + 1) + (i - 1) * 3,
                       farbe=farben[i])
    return z


# ================================================================ Spiele
@art("gluecksrad", "Dreh am Geschenke-Rad", "Was hat das Rad dir gegeben?", "#glücksrad #spiel", (50, 30, 90))
def _rad(c):
    felder = ["Socken", "Tasse", "Kerze", "Seife", "Schal", "DEINE STRASSE", "Buch", "Pralinen"]
    scheibe = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scheibe)
    for i, s in enumerate(felder):
        farbe = R if i == 5 else [SENF, HIMMEL, SALBEI, KORALLE][i % 4]
        sd.pieslice([0, 0, 799, 799], i * 45 - 22.5, i * 45 + 22.5, fill=farbe + (255,), outline=W + (255,), width=6)
        k = Image.new("RGBA", (300, 70), (0, 0, 0, 0))
        txt(ImageDraw.Draw(k), 150, 35, s, 34, W if i == 5 else D, breit=280)
        k = k.rotate(-i * 45, Image.BICUBIC, expand=True)
        a = math.radians(i * 45)
        scheibe.paste(k, (int(400 + 240 * math.cos(a) - k.width / 2), int(400 + 240 * math.sin(a) - k.height / 2)), k)

    def z(b, d, t):
        k = 1 - (1 - min(1, t / 5.5)) ** 3
        winkel = k * (360 * 5 + 45)  # endet mit Feld 5 oben
        g = scheibe.rotate(-winkel, Image.BICUBIC)
        b.paste(g, (140, 560), g)
        d.ellipse([480, 900, 600, 1020], fill=W, outline=D, width=8)
        d.polygon([(495, 510), (585, 510), (540, 610)], fill=D)
        if t > 5.8:
            box(d, 200, 1390, 880, 1480, fill=R)
            txt(d, 540, 1435, "Gewonnen!", 52, W)
    return z


@art("memory", "Memory: finde das Paar", "Welche Karten hättest du zuerst gedreht?", "#memory #spiel", (30, 60, 90))
def _memory(c):
    belegung = ["a", "b", "c", "a", "c", "b"]
    farben = {"a": "schwarz", "b": "salbei", "c": "weiss"}
    zuege = [(0, .6), (1, 1.3), (0, -2.3), (1, -2.3), (0, 3.0), (3, 3.7), (2, 4.6), (4, 5.3), (1, 6.2), (5, 6.9)]

    def z(b, d, t):
        offen = set()
        for i, wann in zuege:
            if wann > 0 and t > wann:
                offen.add(i)
            if wann < 0 and t > -wann:
                offen.discard(i)
        for i, k in enumerate(belegung):
            x, y = 110 + (i % 3) * 300, 500 + (i // 3) * 500
            if i in offen:
                box(d, x, y, x + 260, y + 450, fill=W)
                b.paste(c.klein(230, farben[k]), (x + 15, y + 62))
            else:
                box(d, x, y, x + 260, y + 450, fill=R, outline=W, width=8)
                txt(d, x + 130, y + 225, "?", 110, W)
    return z


@art("findefehler", "Finde das Poster, das anders ist", "Schreib die Nummer", "#suchbild #augentest", (250, 236, 200))
def _anders(c):
    andere = c.n % 9

    def z(b, d, t):
        haupt, fremd = c.klein(230, "weiss"), c.klein(230, "salbei")
        for i in range(9):
            x, y = 130 + (i % 3) * 295, 480 + (i // 3) * 335
            if t > .2 + i * .1:
                b.paste((fremd if i == andere else haupt).crop((0, 0, 230, 300)), (x, y))
                txt(d, x + 20, y + 24, str(i + 1), 34, R)
        if t > 5.5:
            x, y = 130 + (andere % 3) * 295, 480 + (andere // 3) * 335
            box(d, x - 14, y - 14, x + 244, y + 314, fill=None, outline=R, width=14)
        elif t > 2.5:
            d.ellipse([890, 390, 1010, 510], fill=R)
            txt(d, 950, 450, str(int(5.5 - t) + 1), 70, W)
    return z


# ================================================================ Zahlen und Grafiken
@art("koordinaten", "Diese Zahlen kennt nur ihr", "Kennst du die Koordinaten deines Zuhauses?", "#koordinaten #gps", (6, 30, 46))
def _koord(c):
    def z(b, d, t):
        k = ein(t, .3, 4.5)
        for i in range(9):
            d.line([(90 + i * 112, 500), (90 + i * 112, 1460)], fill=(30, 70, 90), width=3)
            d.line([(90, 500 + i * 120), (986, 500 + i * 120)], fill=(30, 70, 90), width=3)
        x, y = 90 + 450 * k, 500 + 480 * k
        d.line([(x, 500), (x, 1460)], fill=R, width=5)
        d.line([(90, y), (986, y)], fill=R, width=5)
        d.ellipse([x - 40, y - 40, x + 40, y + 40], outline=R, width=8)
        box(d, 200, 1180, 880, 1360, fill=(6, 30, 46), outline=W)
        txt(d, 540, 1235, f"{c.lat * k:.5f}° N", 56, W)
        txt(d, 540, 1310, f"{c.lon * k:.5f}° O", 56, W)
    return z


# ================================================================ Raeume und Dinge
@art("tuer", "Mach mal die Tür auf", "Was wartet hinter deiner Tür?", "#tür #ankommen", (228, 208, 180))
def _tuer(c):
    def z(b, d, t):
        box(d, 250, 500, 830, 1440, fill=(255, 236, 190), r=6)
        c.lege(b, 420, 540, 950)
        k = ein(t, 2.0, 2.2)
        breit = 580 * (1 - k * .88)
        d.polygon([(250, 500), (250 + breit, 500 - 40 * k), (250 + breit, 1440 + 40 * k), (250, 1440)], fill=TANNE)
        d.ellipse([250 + breit - 70, 960, 250 + breit - 34, 996], fill=SENF)
        if k < .4:
            txt(d, 250 + breit / 2, 700, str(3 + c.n % 40), 90, SENF, breit=breit - 20)
        d.rectangle([180, 1440, 900, 1480], fill=BRAUN)
    return z


@art("geschenk", "Pack mal aus", "Wen würdest du damit überraschen?", "#auspacken #unboxing", FLIEDER)
def _auspacken(c):
    def z(b, d, t):
        wackel = 14 * math.sin(t * 25) * (ein(t, .8, .2) - ein(t, 2.4, .2))
        auf = ein(t, 2.6, .8)
        if auf > 0:
            c.lege(b, 100 + 440 * auf, 540, 1100 - 250 * auf)
        box(d, 280 + wackel, 1080, 800 + wackel, 1440, fill=R, r=14)
        d.rectangle([510 + wackel, 1080, 570 + wackel, 1440], fill=SENF)
        if auf < 1:
            y = 1010 - auf * 700
            box(d, 250 + wackel + auf * 700, y, 830 + wackel + auf * 700, y + 110, fill=R, r=14)
            for seite in (-1, 1):
                d.ellipse([540 + seite * 70 - 60 + wackel + auf * 700, y - 80, 540 + seite * 70 + 60 + wackel + auf * 700, y + 10], outline=SENF, width=22)
    return z


@art("umschlag", "Post für dich", "Wem schickst du diesen Umschlag?", "#post #überraschung", (170, 40, 60))
def _umschlag(c):
    def z(b, d, t):
        auf = ein(t, 1.4, .8)
        box(d, 140, 900, 940, 1430, fill=(236, 224, 196), r=10)
        hoch = ein(t, 2.6, 1.6)
        if hoch:
            c.lege(b, 480, 540, 1200 - 430 * hoch)
        d.polygon([(140, 900), (540, 1200), (140, 1430)], fill=(224, 208, 176))
        d.polygon([(940, 900), (540, 1200), (940, 1430)], fill=(224, 208, 176))
        d.polygon([(140, 1430), (540, 1140), (940, 1430)], fill=(214, 196, 162))
        if auf < 1:
            d.polygon([(140, 900), (540, 1200 - 600 * auf), (940, 900)], fill=(200, 180, 146))
        if t < 1.4:
            herz(d, 540, 1170, 60)
    return z


@art("fenster", "Blick aus dem Fenster", "Was siehst du aus deinem Fenster?", "#fensterblick #abends", (150, 90, 80))
def _fenster(c):
    linien = c.wege(540, 900, 450)
    r = np.random.default_rng(c.n)
    lichter = [(r.uniform(180, 900), r.uniform(560, 1240)) for _ in range(90)]

    def z(b, d, t):
        nacht = ein(t, 1.0, 4.0)
        himmel = tuple(int(a + (z_ - a) * nacht) for a, z_ in zip((250, 170, 110), (16, 20, 46)))
        box(d, 160, 520, 920, 1300, fill=himmel, r=6)
        strasse = tuple(int(a + (z_ - a) * nacht) for a, z_ in zip((120, 60, 60), (110, 110, 150)))
        for l in linien:
            pts = [(x, y) for x, y in l if 170 < x < 910 and 530 < y < 1290]
            if len(pts) > 1:
                d.line(pts, fill=strasse, width=4)
        for x, y in lichter[:int(90 * nacht)]:
            d.rectangle([x - 6, y - 6, x + 6, y + 6], fill=(255, 220, 120))
        box(d, 160, 520, 920, 1300, fill=None, outline=W, width=24, r=6)
        d.line([(540, 520), (540, 1300)], fill=W, width=16)
        d.line([(160, 910), (920, 910)], fill=W, width=16)
        box(d, 120, 1300, 960, 1350, fill=W, r=10)
        txt(d, 540, 1420, c.strasse, 52, W)
    return z


@art("dreisekunden", "3 Sekunden: merk dir die Straße", "Hast du es dir gemerkt?", "#gedächtnis #test", (255, 244, 214))
def _merken2(c):
    def z(b, d, t):
        if t < 3.0:
            c.lege(b, 640, 540, 960)
            d.ellipse([870, 390, 1000, 520], fill=R)
            txt(d, 935, 455, str(3 - int(t)), 76, W)
        else:
            txt(d, 540, 560, "Wie hieß die Straße?", 62, D)
            namen = ["Lindenweg", c.strasse, "Bahnhofstraße"]
            namen = namen[c.n % 3:] + namen[:c.n % 3]
            for i, s in enumerate(namen):
                y = 700 + i * 180
                ok = t > 5.8 and s == c.strasse
                box(d, 110, y, 970, y + 140, fill=GRUEN if ok else W, outline=D)
                txt(d, 540, y + 70, f"{'ABC'[i]}   {s}", 46, W if ok else D, breit=820)
    return z


# Ab dieser Sekunde kommt das Poster gross vor die abgedunkelte Szene
FINALE = {"suche": 5.9, "sterne": 6.9, "umfrage": 5.8, "kassenbon": 6.6, "boarding": 5.2, "anzeigetafel": 6.3,
          "lexikon": 5.8, "brief": 7.0, "gluecksrad": 6.8, "koordinaten": 5.4, "dreisekunden": 6.8, "navi": 7.0,
          "kratzspur": 7.3, "neon": 6.6, "fenster": 6.5, "mitteilungen": 6.6, "memory": 7.6, "findefehler": 7.0, "anruf": 6.9}


# ---------------------------------------------------------------- Anschluss an serie.py
def _bauen(key, versatz):
    kopf, cta, tags, bg, ende, f = ARTEN[key]

    def bauen(nummer, tmp):
        c = Kontext(nummer, tmp, versatz)
        zeichne = f(c)
        schluss = c.poster()
        # weiches Licht von oben, Raender etwas dunkler
        y, x = np.mgrid[0:H, 0:B].astype(np.float32)
        rand = ((x - B / 2) / B) ** 2 + ((y - H * .42) / H) ** 2
        licht = Image.fromarray((255 * np.clip(1.04 - .55 * rand, .72, 1)).astype(np.uint8)).convert("RGB")
        ab = FINALE.get(key)
        tinte = D if S.hell(bg) else W

        def bild(t):
            if t >= 8.6:
                return schluss_bild(schluss, ende, t - 8.6, bg)
            b = Image.new("RGB", (B, H), bg)
            zeichne(b, ImageDraw.Draw(b), t)
            b = ImageChops.multiply(b, licht)
            if ab and t > ab:
                k = ein(t, ab, .5)
                b = Image.blend(b, Image.new("RGB", (B, H), (10, 10, 14)), .72 * k)
                c.lege(b, 470 + 150 * k + 8 * (t - ab), B // 2, 960)
            S.wort(b, kopf, 340, 70, W if bg != W else W, t + .2, grund=D if bg != D else R)
            return b

        text = (f"{kopf} {cta} 👇 Dein Zuhause als Poster: mellivo.de\n\n#stadtplanposter {tags} #{S.stadt_tag(c.stadt)}")
        return bild, text, [2.0, 4.0, 6.0, 8.6], (), f"{key}: {c.strasse}, {c.stadt}"
    return bauen


FORMATE = {key: _bauen(key, 150 + i * 3) for i, key in enumerate(ARTEN)}
