#!/usr/bin/env python3
"""Werbevideos ohne KI-Bilder (1080x1920, 11 s), jedes mit anderer Zielgruppe, Stadt, Strasse, Namen, Farbe und Musik.
  zuhause:N  Zuhause-Poster: Adresse tippen, Strassen bauen sich auf, Poster mit Namen, vier Farben
  viertel:N  Stadtplan-Poster eines Viertels aus dem Shop
  schrift:N  Schriftkarte eines Viertels aus dem Shop
  quiz:N chat:N wahl:N  Stadt erraten, Nachrichtenverlauf, Farbe waehlen (formate.py)
Aufruf: python3 -I marketing/serie.py ZIELORDNER zuhause:0 viertel:3 ...
Neben jedem Video liegt eine .json mit Beschreibungstext. Nur Videos, die die Pruefung bestehen, werden abgelegt."""
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import wave
from argparse import Namespace
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import Point

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import videos as V  # noqa: E402
Z = V.Z

B, H, FPS, DAUER = 1080, 1920, 30, 11.0
SCHRIFTEN = HIER.parent / "generator" / "fonts"
W_, D_, ROT, CREME = (255, 255, 255), (16, 16, 18), (200, 16, 46), (232, 226, 216)
NICHT = ("footway", "path", "service", "cycleway", "steps", "track")

# (Kennung, Zeile im Eingabefeld, drei Zeilen beim Aufbau, Ueberschrift aufs Poster, Namen, Satz unterm Poster,
#  Schlusszeile, Titelbild, Beschreibung, Schlagworte)
THEMEN = [
    ("einzug", "Wo wohnt ihr jetzt?", ("NEUE WOHNUNG.", "NEUE STRASSE."), "Angekommen", ["Lena & Tim", "Sara & Ben", "Mia & Jonas"],
     "Das Bild zum Einzug", "Verschenk ihre neue Adresse.", ("ZUM EINZUG", "KEINE PFLANZE"),
     "Wer ist gerade umgezogen? Markier die Person 👇", "#einzug #neuewohnung #einzugsgeschenk"),
    ("paar", "Wo fing alles an?", ("ERSTES DATE.", "ERSTER KUSS."), "Unser Anfang", ["Jana & Elif", "Marie & Paul", "Aylin & Can"],
     "Euer Ort, eure Namen", "Verschenk euren Anfang.", ("WO ALLES", "ANFING"),
     "Wo habt ihr euch kennengelernt? 👇", "#paargeschenk #jahrestag #liebe"),
    ("eltern", "Wo bist du aufgewachsen?", ("DEIN SCHULWEG.", "DEIN SPIELPLATZ."), "Daheim", ["Familie Becker", "Familie Yildiz", "Familie Nowak"],
     "Für die, die dort noch wohnen", "Verschenk ihre Straße.", ("FÜR MAMA", "UND PAPA"),
     "In welcher Straße bist du groß geworden? 👇", "#geschenkfüreltern #elternhaus #heimat"),
    ("grosseltern", "Wo wohnen Oma und Opa?", ("SONNTAGSKUCHEN.", "OFFENE TÜR."), "Bei Oma und Opa", ["Oma Ingrid & Opa Werner", "Oma Renate & Opa Klaus"],
     "Ein Geschenk mit Erinnerung", "Für Oma und Opa.", ("FÜR OMA", "UND OPA"),
     "Wie hieß die Straße von deiner Oma? 👇", "#omaundopa #geschenkidee #erinnerung"),
    ("wg", "Wo war eure WG?", ("KÜCHENPARTYS.", "KEIN ABWASCH."), "Unsere WG", ["Alex, Noah & Pia", "Kim, Leon & Ida"],
     "Das Abschiedsgeschenk zum Auszug", "Für die beste WG.", ("BESTE WG", "ALLER ZEITEN"),
     "Markier deine alte Mitbewohnerin oder deinen alten Mitbewohner 👇", "#wgleben #studium #abschiedsgeschenk"),
    ("ersteswohnung", "Deine erste eigene Wohnung?", ("ERSTER SCHLÜSSEL.", "ERSTE MIETE."), "Meine erste Wohnung", ["Lea", "Luca", "Emily", "Deniz"],
     "Damit die Wand nicht leer bleibt", "Für den ersten Schlüssel.", ("ERSTE EIGENE", "WOHNUNG"),
     "Weißt du noch deine erste Adresse? 👇", "#ersteWohnung #wohnideen #wanddeko"),
    ("familie", "Wo ist euer Zuhause?", ("ERSTE SCHRITTE.", "ERSTE FAHRRADRUNDE."), "Unser Nest", ["Familie Schneider", "Familie Kaya", "Familie Weber"],
     "Mit eurem Familiennamen", "Euer Zuhause an der Wand.", ("EUER NEST", "ALS POSTER"),
     "Seit wann wohnt ihr in eurer Straße? 👇", "#familie #zuhause #flurdeko"),
    ("hochzeit", "Wo habt ihr Ja gesagt?", ("EIN JA.", "EIN ORT."), "Hier sagten wir Ja", ["Anna & Felix", "Selin & Marco", "Julia & Sophie"],
     "Mit euren Namen", "Das Hochzeitsgeschenk mit Ort.", ("HOCHZEITS-", "GESCHENK"),
     "Wer heiratet bald? Markieren 👇", "#hochzeitsgeschenk #hochzeit #brautpaar"),
    ("heimweh", "Wo ist deine Heimat?", ("WEIT WEG.", "NIE VERGESSEN."), "Heimat", ["Tom", "Zeynep", "Niklas", "Laura"],
     "Für alle, die weggezogen sind", "Ein Stück Heimat.", ("HEIMWEH?", "HÄNG ES AUF"),
     "Welche Straße vermisst du? 👇", "#heimweh #heimat #weggezogen"),
    ("haus", "Wo steht euer Haus?", ("EIGENES HAUS.", "EIGENE HAUSNUMMER."), "Unser Haus", ["Familie Hoffmann", "Familie Arslan", "Familie Wolf"],
     "Zur Einweihung", "Das Geschenk zum Richtfest.", ("HAUS GEKAUFT?", "DAS FEHLT NOCH"),
     "Wer hat gerade gebaut oder gekauft? 👇", "#hausbau #eigenheim #einweihung"),
    ("lieblingsort", "Dein Lieblingsort?", ("EINE ECKE.", "TAUSEND MOMENTE."), "Lieblingsort", ["Mila & Ben", "Nele & Jan", "Familie Braun"],
     "Mit deinen eigenen Worten", "Häng deinen Ort auf.", ("DEIN ORT", "DEIN BILD"),
     "Was ist dein Lieblingsort? 👇", "#lieblingsort #wandgestaltung #wohnzimmer"),
    ("kollege", "Wo wohnt der Jubilar?", ("RUNDER GEBURTSTAG.", "KEINE IDEE?"), "Seit Jahren hier", ["Stefan", "Sabine", "Familie Krüger", "Thomas"],
     "Das Geschenk, das keiner doppelt hat", "Zum Geburtstag: ihre Straße.", ("RUNDER", "GEBURTSTAG?"),
     "Wer hat bald Geburtstag? 👇", "#geburtstagsgeschenk #geschenkefürmänner #geschenkefürfrauen"),
]
ORTE = [(v, s) for v, s in V.MEHR] + [
    ("Innenstadt", "Osnabrück"), ("Innenstadt", "Oldenburg"), ("Mitte", "Paderborn"), ("Altstadt", "Regensburg"),
    ("Innenstadt", "Würzburg"), ("Mitte", "Kassel"), ("Innenstadt", "Göttingen"), ("Altstadt", "Lübeck"),
    ("Innenstadt", "Ulm"), ("Innenstadt", "Trier"), ("Innenstadt", "Koblenz"), ("Mitte", "Bielefeld"),
    ("Innenstadt", "Braunschweig"), ("Sudenburg", "Magdeburg"), ("Babelsberg", "Potsdam"), ("Innenstadt", "Konstanz"),
    ("Innenstadt", "Bamberg"), ("Mitte", "Meppen"), ("Innenstadt", "Lingen (Ems)"), ("Innenstadt", "Cloppenburg")]
FARBEN = [("weiss", "Weiß", ROT, W_), ("schwarz", "Schwarz", (214, 201, 178), D_),
          ("salbei", "Salbei", (36, 54, 42), W_), ("haeuser", "Mit Häusern", (27, 42, 70), W_)]
GRUENDE = [CREME, (222, 230, 224), (236, 222, 214), (219, 226, 236), (238, 232, 205)]


def weich(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def schrift(gr, fett=True):
    return ImageFont.truetype(str(SCHRIFTEN / f"montserrat-{700 if fett else 400}-normal.ttf"), max(8, int(gr)))


def wort(b, text, y, gr, farbe, seit=1.0, grund=None, fett=True):
    """Zeile, die beim Erscheinen kurz groesser ist und sich setzt; bleibt immer innerhalb des Bildes."""
    if seit <= 0:
        return
    d = ImageDraw.Draw(b)
    breite = d.textlength(text, font=schrift(gr, fett))
    gr = gr * min(1.0, (B - 150) / breite)
    k = 1 + .08 * (1 - weich(seit / .16))
    f = schrift(gr * k, fett)
    w = d.textlength(text, font=f)
    if grund:
        d.rounded_rectangle([B / 2 - w / 2 - 34, y - gr * k * .82, B / 2 + w / 2 + 34, y + gr * k * .82], 16, fill=grund)
    d.text((B / 2, y), text, font=f, fill=farbe, anchor="mm")


def karte(b, bild, breite, mx, my, winkel=0):
    """Poster flach und unverzerrt mit weichem Schatten."""
    hoehe = round(breite * bild.height / bild.width)
    k = bild.resize((breite, hoehe), Image.LANCZOS, reducing_gap=3).convert("RGBA")
    if winkel:
        k = k.rotate(winkel, Image.BICUBIC, expand=True)
    x, y = int(mx - k.width / 2), int(my - k.height / 2)
    schatten = Image.new("L", (B, H), 0)
    schatten.paste(k.getchannel("A").point(lambda v: v * 115 // 255), (x + 10, y + 30))
    b.paste((0, 0, 0), (0, 0), schatten.filter(ImageFilter.GaussianBlur(30)))
    b.paste(k, (x, y), k)


def hell(farbe):
    return sum(farbe) > 450


# ---------------------------------------------------------------- Musik (selbst erzeugt, keine fremden Rechte)
def musik(pfad, saat, schnitte, tippen=()):
    sr = 44100
    z = np.random.default_rng(saat + 7)
    ton = np.zeros(int(sr * DAUER) + sr)
    schlag = 60 / [104, 110, 116, 100, 122][saat % 5]
    grund = [261.63, 293.66, 329.63, 349.23, 392.0, 440.0][saat % 6] / 2
    folge = [[(0, 4, 7), (7, 11, 14), (9, 12, 16), (5, 9, 12)], [(0, 4, 7), (9, 12, 16), (5, 9, 12), (7, 11, 14)],
             [(5, 9, 12), (7, 11, 14), (4, 7, 11), (9, 12, 16)], [(0, 4, 7), (5, 9, 12), (9, 12, 16), (7, 11, 14)]][saat % 4]

    def rein(start, welle, stark=1.0):
        i = int(start * sr)
        if 0 <= i < len(ton):
            ton[i:i + len(welle)] += welle[:len(ton) - i] * stark

    def t(dauer):
        return np.arange(int(sr * dauer)) / sr

    def zupf(f, dauer=.42):  # weicher Holzklang
        x = t(dauer)
        return (np.sin(2 * np.pi * f * x) + .45 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 9)
                + .2 * np.sin(2 * np.pi * 3.01 * f * x) * np.exp(-x * 16)) * np.exp(-x * 7.5) * np.minimum(1, x * 300)

    x = t(.24)
    kick = np.sin(2 * np.pi * np.cumsum(48 + 95 * np.exp(-x * 30)) / sr) * np.exp(-x * 13)
    x = t(.16)
    rausch = np.diff(z.uniform(-1, 1, len(x) + 1))
    klatsch = rausch * (np.exp(-x * 28) + .6 * np.exp(-((x - .018) * 180) ** 2))
    x = t(.06)
    shaker = np.diff(np.diff(z.uniform(-1, 1, len(x) + 2))) * np.exp(-((x - .018) * 110) ** 2)
    rap = os.environ.get("BEAT") == "rap"
    if rap:  # eigener Trap-Beat: 808-Bass, schnelle Hi-Hats, Klatscher auf der Drei, dunkle Zupfmelodie
        viertel_ = 60 / [140, 144, 148][saat % 3]
        tief = [41.2, 43.65, 36.71, 38.89][saat % 4]
        laeufe = [(0, 0, -4, -2), (0, 3, -2, -4), (0, -4, 3, -2)][saat % 3]
        melodie = [(12, None, 15, None, 19, None, 18, 15), (19, None, None, 15, 12, None, 14, 15),
                   (12, 12, None, 19, None, 17, 15, None)][saat % 3]
        x = t(.09)
        hat = np.diff(np.diff(z.uniform(-1, 1, len(x) + 2))) * np.exp(-x * 90)
        x = t(.22)
        knall = np.diff(z.uniform(-1, 1, len(x) + 1)) * (np.exp(-x * 20) + .7 * np.exp(-((x - .014) * 200) ** 2))

        def bass(start, f, dauer, gleit=1.0):
            x = t(dauer)
            freq = f * gleit ** np.clip((x - dauer * .55) / (dauer * .4), 0, 1) + 90 * np.exp(-x * 45)
            phase = 2 * np.pi * np.cumsum(freq) / sr
            huelle = np.exp(-x * 1.6) * np.minimum(1, x * 500) * np.minimum(1, (dauer - x) * 30)
            rein(start, np.tanh(2.6 * np.sin(phase)) * huelle, .5)

        for takt in range(int(DAUER / (viertel_ * 4)) + 1):
            a = takt * viertel_ * 4
            stufe = 2 ** (laeufe[takt % 4] / 12)
            bass(a, tief * stufe, viertel_ * 1.4)
            bass(a + viertel_ * 1.5, tief * stufe, viertel_ * .5)
            bass(a + viertel_ * 2.5, tief * stufe, viertel_ * 1.5, 2 ** (([0, 5, -2, 3][takt % 4]) / 12))
            rein(a + viertel_ * 2, knall, .5)
            for n in range(8):
                rein(a + n * viertel_ / 2, hat, .13 if n % 2 == 0 else .08)
                if melodie[n] is not None:
                    rein(a + n * viertel_ / 2, zupf(tief * 4 * stufe * 2 ** (melodie[n] / 12), .5), .13)
            roll = 6 if takt % 2 else 4  # Hi-Hat-Wirbel am Taktende
            for n in range(roll):
                rein(a + viertel_ * 3.5 + n * viertel_ / 2 / roll, hat, .07 + .012 * n)
    muster = [[0, 1, 2, 1, 3, 1, 2, 1], [0, 2, 1, 2, 3, 2, 1, 2], [3, 2, 1, 0, 1, 2, 3, 2]][saat % 3]
    for n in range(0 if rap else int(DAUER / (schlag / 2)) + 1):
        start, takt = n * schlag / 2, (n // 8) % 4
        akkord = folge[takt]
        toene = [grund * 2 ** (h / 12) for h in (*akkord, akkord[0] + 12)]
        if start >= .4:
            rein(start, zupf(toene[muster[n % 8]] * 2), .20)
        if n % 8 == 0:
            for f in toene[:3]:
                x = t(schlag * 4)
                rein(start, np.sin(2 * np.pi * f * x) * np.minimum(1, x * 4) * np.minimum(1, (x[-1] - x) * 4), .045)
        if start >= 0:  # Schlagzeug ab dem ersten Takt
            if n % 4 == 0 or n % 8 == 5:
                rein(start, kick, .55)
            if n % 4 == 2:
                rein(start, klatsch, .30)
            rein(start, shaker, .10 if n % 2 else .06)
            if n % 2 == 0:
                x = t(schlag * .8)
                f = toene[0] / 2
                rein(start, (np.sin(2 * np.pi * f * x) + .25 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 3) * np.minimum(1, x * 90), .22)
    for s in schnitte:  # heller Anschlag auf jedem Schnitt
        rein(s, zupf(grund * 8, .7), .12)
    if not rap:
        echo = int(sr * schlag * .75)
        ton[echo:] += ton[:-echo] * .16
    ton = ton[:int(sr * DAUER)]
    if tippen:  # Tastatur: Musik solange leiser, damit jeder Anschlag zu hoeren ist
        x = t(DAUER)
        ton *= 1 - .7 * np.clip((x - .9) / .15, 0, 1) * np.clip((2.4 - x) / .15, 0, 1)

        def taste(start, stark):
            x = t(.05)
            anschlag = np.convolve(z.uniform(-1, 1, len(x)), np.ones(4) / 4, "same") * np.exp(-x * 190)
            koerper = np.sin(2 * np.pi * z.uniform(170, 260) * x) * np.exp(-x * 110)
            rein(start, anschlag * 1.5 + koerper * .8, stark * z.uniform(.8, 1.1))
            rein(start + .032, anschlag[:int(sr * .012)], stark * .35)  # Loslassen

        for s in tippen:
            taste(s, .75)
        taste(2.23, 1.0)  # Klick auf "Poster erstellen"
    ton *= np.minimum(1, (DAUER - t(DAUER)) / .5)
    ton = np.tanh(ton * 1.1)
    with wave.open(pfad, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((ton / np.abs(ton).max() * 29000).astype(np.int16).tobytes())


# ---------------------------------------------------------------- Zuhause-Poster
def ort_laden(nummer, tmp):
    for versuch in range(8):
        v, stadt = ORTE[(nummer * 7 + versuch * 13) % len(ORTE)]
        try:
            for pause in (0, 20, 45, 90):
                time.sleep(pause)
                try:
                    t = Z.karte.D._nominatim(f"{v}, {stadt}")[0]
                    lat, lon = V.dichte_mitte(float(t["lat"]), float(t["lon"]))
                    d, _, _ = Z.daten_holen(lat, lon, 450)
                    break
                except OSError:
                    if pause == 90:
                        raise
            haus = Z.haus_finden(d).centroid
            strasse = min((r for r in d.roads if r["name"] and r["hw"] not in NICHT),
                          key=lambda r: r["line"].distance(haus))["name"]
            return d, lat, lon, stadt, strasse, haus
        except (SystemExit, Exception) as e:  # Ort ohne passende Daten: naechsten nehmen
            print(f"  {v}, {stadt} uebersprungen: {e}", file=sys.stderr, flush=True)
    raise RuntimeError("Kein Ort mit Kartendaten gefunden")


def zuhause(nummer, tmp):
    th = THEMEN[nummer % len(THEMEN)]
    kennung, frage, zeilen, titel, namen_liste, satz, schluss, cover, text, tags = th
    namen = namen_liste[(nummer // len(THEMEN)) % len(namen_liste)]
    d, lat, lon, stadt, strasse, haus = ort_laden(nummer, tmp)
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    reihenfolge = [FARBEN[(nummer + i * (1 if nummer % 2 else 3)) % 4] for i in range(4)]
    bilder = {}
    for f in FARBEN:
        Z.poster(d, a, f[0], f"{tmp}/{f[0]}.pdf")
        subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", f"{tmp}/{f[0]}.pdf", f"{tmp}/{f[0]}"], check=True)
        bilder[f[0]] = Image.open(f"{tmp}/{f[0]}.png").convert("RGB")
    erste = reihenfolge[0][0]
    grund = GRUENDE[nummer % len(GRUENDE)]

    wege = []
    for r in d.roads:
        pts = np.array([(x - haus.x, -(y - haus.y)) for x, y in r["line"].coords])
        lang = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        start = math.hypot(*pts.mean(axis=0))
        if math.hypot(*pts[-1]) < math.hypot(*pts[0]):
            pts, lang = pts[::-1], (lang[-1] - lang)[::-1]
        wege.append((start, Z.BREITE.get(r["hw"], .6), pts, lang, r["name"] == strasse))
    wege.sort(key=lambda w: w[4])
    nacht = [(34, 34, 40), (28, 42, 66), (34, 52, 42), (60, 32, 38)][nummer % 4]

    def netz(t, rot_t, zoom=None, winkel=0):
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
        c = cairo.Context(fl)
        c.set_source_rgb(*(x / 255 for x in nacht))
        c.paint()
        mass = 1.35 * (4.2 - 2.9 * weich(t / 3.0))
        weit = 180 + 1000 * (t / 2.7) ** 1.25
        if zoom:  # Einstieg: ganzes Netz steht schon, die Kamera faellt heraus
            mass, weit = zoom, 2000
        c.translate(B / 2, H * .55)
        c.rotate(winkel)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for start, br, pts, lang, mein in wege:
            rest = weit - start
            if rest <= 0:
                continue
            n = int(np.searchsorted(lang, rest, "right"))
            p = pts[:n]
            if n < len(pts):
                q = (rest - lang[n - 1]) / max(lang[n] - lang[n - 1], 1e-6)
                p = np.vstack([p, pts[n - 1] + q * (pts[n] - pts[n - 1])])
            neu = max(0, 1 - rest / 160)
            c.set_source_rgb(.95, .93 - .62 * neu, .89 - .65 * neu)
            c.set_line_width(max(1.6, br * mass * .75))
            if mein and rot_t > 0:
                c.set_source_rgb(.88, .12, .22)
                c.set_line_width(max(1.6, br * mass * .75) + 12 * weich(rot_t / .3))
            c.move_to(p[0][0] * mass, p[0][1] * mass)
            for x, y in p[1:]:
                c.line_to(x * mass, y * mass)
            c.stroke()
        puls = (t % .8) / .8
        c.set_source_rgba(.88, .2, .25, .7 * (1 - puls))
        c.set_line_width(6)
        c.arc(0, 0, 40 + 130 * puls, 0, 2 * math.pi)
        c.stroke()
        s = 46 + 8 * math.sin(t * 9)
        c.move_to(0, s)
        c.curve_to(-1.6 * s, -.1 * s, -.9 * s, -1.25 * s, 0, -.45 * s)
        c.curve_to(.9 * s, -1.25 * s, 1.6 * s, -.1 * s, 0, s)
        c.set_source_rgb(.88, .12, .22)
        c.fill()
        fl.flush()
        return Image.frombuffer("RGBA", (B, H), bytes(fl.get_data()), "raw", "BGRA", 0, 1).convert("RGB")

    tippen = [1.15 + (i + 1) * .9 / len(strasse) for i in range(len(strasse))]

    def bild(t):
        if t < 1.0:  # sofort Bewegung: schneller Zoom ueber die Karte, Schlagzeile ab dem ersten Bild
            k = 1 - (1 - t) ** 3
            b = netz(.3 + t, 1, zoom=6.5 - 4.9 * k, winkel=(.35 if nummer % 2 else -.35) * (1 - k))
            wort(b, cover[0], 260, 116, W_, t + .2, grund=D_)
            wort(b, cover[1], 420, 116, W_, t + .2, grund=ROT)
            return b
        if t < 2.4:
            b = Image.new("RGB", (B, H), nacht)
            d_ = ImageDraw.Draw(b)
            wort(b, frage, 640, 84, W_)
            d_.rounded_rectangle([90, 790, B - 90, 940], 75, fill=W_)
            tipp = strasse[:int(len(strasse) * min(1, max(0, (t - 1.15) / .9)))]
            f = schrift(58, False)
            f = schrift(58 * min(1, 800 / d_.textlength(strasse, font=f)), False)
            d_.text((150, 865), tipp, font=f, fill=D_, anchor="lm")
            if int(t * 4) % 2 == 0:
                x = 156 + d_.textlength(tipp, font=f)
                d_.rectangle([x, 830, x + 5, 900], fill=ROT)
            if t > 2.15:
                d_.rounded_rectangle([B / 2 - 250, 1020, B / 2 + 250, 1150], 65, fill=ROT)
                d_.text((B / 2, 1085), "Poster erstellen", font=schrift(46), fill=W_, anchor="mm")
            return b
        if t < 5.0:
            s = t - 2.4
            b = netz(s * 1.27, s - 1.45)
            wort(b, zeilen[0], 250, 86, W_, s - .1, grund=D_)
            wort(b, zeilen[1], 380, 86, W_, s - .8, grund=D_)
            wort(b, strasse.upper(), 510, 76, W_, s - 1.5, grund=ROT)
            return b
        if t < 6.6:
            s = t - 5.0
            b = Image.new("RGB", (B, H), grund)
            karte(b, bilder[erste], int((870 + 26 * s) * (1 + .9 * (1 - weich(s / .35)))), B / 2, H * .545)
            wort(b, titel, 170, 92, D_, s - .3)
            wort(b, satz, 290, 46, D_, s - .6, fett=False)
            if s < .3:
                b = Image.blend(netz(3.3, 2), b, weich(s / .3))
            return b
        if t < 9.0:
            i = min(3, int((t - 6.6) / .6))
            s = (t - 6.6) - i * .6
            f, name, hinten, _ = reihenfolge[i]
            b = Image.new("RGB", (B, H), hinten)
            karte(b, bilder[f], int(860 * (1 + .07 * (1 - weich(s / .15)))), B / 2, H * .545)
            wort(b, name, 190, 96, D_ if hell(hinten) else W_, s + .001)
            return b
        s = t - 9.0
        b = Image.new("RGB", (B, H), nacht)
        k = weich(s / .4)
        karte(b, bilder[reihenfolge[1][0]], 520, B / 2 - 270 * k, H * .50, 9 * k)
        karte(b, bilder[reihenfolge[2][0]], 520, B / 2 + 270 * k, H * .50, -9 * k)
        karte(b, bilder[erste], 620, B / 2, H * .50)
        wort(b, schluss, 290, 72, W_, s - .1)
        wort(b, "ab 24 €", 1530, 128, W_, s - .3, grund=ROT)
        wort(b, "Versand gratis · mellivo.de", 1710, 52, W_, s - .5)
        return b

    beschreibung = f"{text} Dein Zuhause als Poster mit Straße und Namen: mellivo.de\n\n#stadtplanposter {tags} #{stadt_tag(stadt)}"
    return bild, beschreibung, [1.0, 2.4, 5.0, 6.6, 7.2, 7.8, 8.4, 9.0], tippen, f"{kennung}: {strasse}, {stadt}"


def stadt_tag(stadt):
    return "".join(x for x in stadt.split(" (")[0].lower() if x.isalnum())


# ---------------------------------------------------------------- Viertel-Poster aus dem Shop
def shop_bild(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "poster-video"}), timeout=60) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def nur_poster(bild):
    """Schneidet den grauen Rand der Produktansicht ab."""
    rand = Image.new("RGB", bild.size, bild.getpixel((5, 5)))
    maske = ImageChops.difference(bild, rand).convert("L").point(lambda v: 255 if v > 6 else 0)
    x0, y0, x1, y1 = maske.getbbox()
    return bild.crop((x0 + 6, y0 + 6, x1 - 30, y1 - 30))  # rechts/unten liegt der Schatten


HAKEN = {
    "viertel": [("Wohnst du in {v}?", "{v}"), ("Wer kommt aus {v}?", "{v}"), ("{v}: findest du deine Straße?", "DEIN KIEZ"),
                ("Vermisst du {v}?", "HEIMWEH?"), ("Nur echte Leute aus {v} …", "ECHT {v}")],
    "schrift": [("Kein Strich. Nur Straßennamen.", "NUR WÖRTER"), ("Lies mal genau hin …", "LIES GENAU"),
                ("{v}, geschrieben in Straßen", "{v}"), ("Findest du deine Straße?", "DEINE STRASSE?"),
                ("Das ist keine Karte.", "KEINE KARTE")],
}


def viertel(art, nummer, tmp):
    liste = [p for p in json.loads((HIER / "serie_produkte.json").read_text()) if p["art"] == art]
    p = liste[(nummer * 7) % len(liste)]
    v, stadt = p["viertel"], p["stadt"]
    poster = nur_poster(shop_bild(p["titel"]))
    nah = shop_bild(p["nah"])
    hook, cover = HAKEN[art][nummer % len(HAKEN[art])]
    hook, cover = hook.format(v=v), cover.format(v=v).upper()
    hinten = [(24, 26, 34), (36, 54, 42), (27, 42, 70), (120, 24, 40), (52, 40, 32)][nummer % 5]
    grund = GRUENDE[(nummer + 2) % len(GRUENDE)]
    name = "Stadtplan-Poster" if art == "viertel" else "Schriftkarte"
    unter = "Mit Geschichten zu den Straßennamen" if art == "viertel" else "Nur aus den Straßennamen"

    def ausschnitt(quelle, mx, my, breite):
        hoehe = breite * H / B
        x0 = min(max(mx * quelle.width - breite / 2, 0), quelle.width - breite)
        y0 = min(max(my * quelle.height - hoehe / 2, 0), quelle.height - hoehe)
        return quelle.resize((B, H), Image.LANCZOS, box=(x0, y0, x0 + breite, y0 + hoehe), reducing_gap=3)

    nah_breit = min(nah.width, nah.height * B / H)

    def bild(t):
        if t < 4.0:  # sofort Bewegung: schneller Zoom heraus, danach ruhige Fahrt
            r = 1 if nummer % 2 else -1
            k = 1 - (1 - min(1, t / 1.2)) ** 3
            s = t / 4.0
            b = ausschnitt(nah, .5 + r * (.16 * (1 - k) + .08 * (s - .5)), .5 + .05 * (s - .5),
                           nah_breit * (.24 + .50 * k + .24 * weich((t - 1.0) / 3.0)))
            if t < 1.3:
                wort(b, cover, 270, 130, W_, t + .2, grund=D_)
                wort(b, "ALS POSTER", 440, 110, W_, t + .2, grund=ROT)
            else:
                wort(b, hook, 300, 70, W_, t - 1.3, grund=D_)
            return b
        if t < 6.0:
            s = t - 4.0
            b = Image.new("RGB", (B, H), grund)
            karte(b, poster, int((880 + 24 * s) * (1 + .8 * (1 - weich(s / .35)))), B / 2, H * .545)
            wort(b, v, 180, 100, D_, s - .3)
            wort(b, stadt, 300, 50, D_, s - .55, fett=False)
            return b
        if t < 9.0:
            s = (t - 6.0) / 3.0
            b = ausschnitt(poster, .34 + .32 * weich(s), .40, poster.width * .42) if art == "schrift" else ausschnitt(
                poster, .5, .35 + .5 * weich(s * 1.4), poster.width * (.62 - .06 * s))
            wort(b, unter, 1580, 54, W_, t - 6.1, grund=D_)
            return b
        s = t - 9.0
        b = Image.new("RGB", (B, H), hinten)
        karte(b, poster, int(760 + 20 * s), B / 2, H * .46)
        wort(b, f"{name} {v}", 180, 68, W_, s + .001)
        wort(b, "ab 24 €", 1560, 128, W_, s - .25, grund=ROT)
        wort(b, "Versand gratis · mellivo.de", 1740, 52, W_, s - .45)
        return b

    beschreibung = (f"{hook} {name} {v} ({stadt}) auf mellivo.de\n\n"
                    f"#stadtplanposter #{stadt_tag(stadt)} #{stadt_tag(v)} #wanddeko #geschenkidee")
    return bild, beschreibung, [1.3, 4.0, 6.0, 9.0], (), f"{art}: {v}, {stadt}"


# ---------------------------------------------------------------- Ausgabe und Pruefung
def pruefen(video):
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
                                      str(video)], capture_output=True, text=True, check=True).stdout)
    v = next(x for x in info["streams"] if x["codec_type"] == "video")
    maengel = []
    if (v["width"], v["height"], v["r_frame_rate"], v.get("color_space")) != (B, H, "30/1", "bt709"):
        maengel.append("Format ist nicht 1080x1920, 30 Bilder, BT.709")
    if abs(float(info["format"]["duration"]) - DAUER) > .2:
        maengel.append("falsche Dauer")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128",
                          "-vf", "blackdetect=d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
    laut = float(log.rsplit("I:", 1)[1].split("LUFS")[0])
    if not -17 <= laut <= -11:
        maengel.append(f"Lautheit {laut} LUFS")
    if "black_start" in log:
        maengel.append("schwarze Stelle")
    return maengel, laut


def video(auftrag, ziel):
    art, nummer = auftrag.split(":")
    nummer = int(nummer)
    with tempfile.TemporaryDirectory() as tmp:
        import formate
        bauen = {"zuhause": zuhause, **formate.FORMATE}.get(art)
        bild, beschreibung, schnitte, tippen, info = bauen(nummer, tmp) if bauen else viertel(art, nummer, tmp)
        # Musik im Wechsel: Trap-Beat und die bisherige, warme Musik
        os.environ["BEAT"] = "rap" if (nummer + len(art)) % 2 else ""
        musik(f"{tmp}/m.wav", nummer + len(art), schnitte, tippen)
        roh = f"{tmp}/v.mp4"
        p = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}", "-r", str(FPS),
             "-i", "-", "-i", f"{tmp}/m.wav", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
             "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", "15", "-maxrate", "20M",
             "-bufsize", "40M", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-shortest",
             "-movflags", "+faststart", roh], stdin=subprocess.PIPE)
        for i in range(int(DAUER * FPS)):
            p.stdin.write(bild(i / FPS).tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError("ffmpeg ist gescheitert")
        maengel, laut = pruefen(roh)
        if maengel:
            print(f"FEHLER {auftrag}: {'; '.join(maengel)}", flush=True)
            return
        name = f"{art}-{nummer:03d}"
        shutil.move(roh, ziel / f"{name}.mp4")
        (ziel / f"{name}.json").write_text(json.dumps({"text": beschreibung, "info": info}, ensure_ascii=False, indent=1))
        print(f"OK|{name}|{info}|{laut} LUFS", flush=True)


if __name__ == "__main__":
    ordner = Path(sys.argv[1])
    ordner.mkdir(parents=True, exist_ok=True)
    for auftrag in sys.argv[2:]:
        try:
            video(auftrag, ordner)
        except Exception as e:
            print(f"FEHLER {auftrag}: {e}", flush=True)
