#!/usr/bin/env python3
"""Weitere Videoformate (1080x1920, 9 s), schnelle Schnitte und harter Beat.
Aufruf: python3 marketing/hart.py ZIELORDNER format:nummer [format:nummer ...]
Formate: tempo, gutschein, quiz, farben, anfang. nummer = Ort wie in videos.py (1..60)."""
import pickle
import subprocess
import sys
import tempfile
import time
import wave
from argparse import Namespace
from pathlib import Path

import cairocffi as cairo
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import videos as V  # noqa: E402
from videos import B, H, FPS, DAUER, NACHT, CREME, GOLD, ROT, M, Z, R, text, weich  # noqa: E402

FETT = "Inter Display Black"
SCHWARZ, WEISS = (.04, .04, .05), (1, 1, 1)
SCHLAG = .4  # 150 Schlaege je Minute, alle Schnitte liegen darauf
ALLE = [(v, stadt) for v, stadt, _ in M.viertel()] + V.MEHR


def ort(nummer, cache):
    """Kartendaten eines Orts, einmal geladen und im Zielordner gemerkt."""
    datei = cache / f"ort-{nummer:02d}.pkl"
    if datei.exists():
        return pickle.loads(datei.read_bytes())
    v, stadt = ALLE[nummer - 1]
    for versuch in range(5):  # der Kartendienst bremst bei vielen Anfragen
        try:
            t = Z.karte.D._nominatim(f"{v}, {stadt}")[0]
            lat, lon = V.dichte_mitte(float(t["lat"]), float(t["lon"]))
            d, _, _ = Z.daten_holen(lat, lon, 450)
            break
        except (Exception, SystemExit):
            if versuch == 4:
                raise
            time.sleep(60 * (versuch + 1))
    strasse, teile, punkt = V.strasse_waehlen(d.roads)
    o = Namespace(nummer=nummer, stadt=stadt, viertel=v, lat=lat, lon=lon, d=d,
                  strasse=strasse, teile=teile, punkt=punkt)
    datei.write_bytes(pickle.dumps(o))
    return o


def raum(o, clip, farbe, tmp):
    a = Namespace(lat=o.lat, lon=o.lon, radius=450, titel=V.szenen.TITEL[o.nummer % len(V.szenen.TITEL)], namen=V.szenen.NAMEN[o.nummer % len(V.szenen.NAMEN)],
                  zeile=f"{o.strasse}  ·  {o.stadt}")
    Z.poster(o.d, a, farbe, f"{tmp}/{farbe}.pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile", f"{tmp}/{farbe}.pdf", f"{tmp}/{farbe}"], check=True)
    return V.clip_bilder(clip, f"{tmp}/{farbe}.png", o.nummer)


def fuellen(c, farbe):
    c.set_source_rgb(*farbe)
    c.paint()


def wucht(c, zeilen, s, farbe=WEISS, y=None, groesse=170, feld=None):
    """Grosse Zeilen, die mit einem Stoss hereinknallen (s = Sekunden seit Einsatz)."""
    k = 1 + .5 * (1 - weich(s / .14))
    y = H * .46 if y is None else y
    c.save()
    c.translate(B / 2, y)
    c.scale(k, k)
    c.translate(-B / 2, -y)
    for n, z in enumerate(zeilen):
        text(c, z, y + (n - (len(zeilen) - 1) / 2) * groesse * 1.12, groesse, farbe, FETT, feld=feld)
    c.restore()


def stadtkarte(c, o, s, zoom=1.25, herz=True, hervor=1.0, dunkler=.35):
    V.karte(c, o.d, o.teile, o.punkt, zoom + .06 * s, hervor)
    c.set_source_rgba(*NACHT, dunkler)
    c.paint()
    if herz:
        for r, ton in ((62, CREME), (48, ROT)):
            Z.herz(c, B / 2, H / 2, r)
            c.set_source_rgb(*ton)
            c.fill()


ENDE = ["DEIN ZUHAUSE.", "EURE STRASSE.", "DEIN KIEZ.", "EUER ANFANG.", "DEIN LIEBLINGSORT.", "DEINE STADT.",
        "EURE ADRESSE.", "DEINE HEIMAT."]
NUMMER = 0  # Ort des laufenden Videos, fuer wechselnde Zeilen


def schluss(c, bilder, t):
    """Gemeinsames Ende: Poster im Raum, Stoss auf jedem Schlag, Preis und Adresse."""
    stoss = .035 * max(0.0, 1 - (t % (SCHLAG * 2)) / .18)
    V.clip_zeigen(c, bilder, t + .4, 1.02 + .012 * t + stoss)
    text(c, ENDE[NUMMER % len(ENDE)], 185, 88, SCHWARZ, FETT, feld=WEISS)
    text(c, "mit Straße, Stadt und Namen", 280, 40, SCHWARZ, "Jost", False, feld=WEISS)
    text(c, "ab 24 €  ·  mellivo.de", 1575, 66, WEISS, FETT, feld=ROT)
    text(c, "Beispielbild · Rahmen nicht enthalten", 1668, 28, SCHWARZ, "Jost", False, feld=WEISS)


# ---- Formate: jedes liefert eine Funktion bild(c, s) und die Schnittzeiten ----
def tempo(o, andere, tmp):
    ende = raum(o, "einzug", "weiss", tmp)
    reihe = andere + [o]

    def bild(c, s):
        if s < .8:
            fuellen(c, ROT)
            wucht(c, [["WARTE.", "KURZ.", "STOPP."][o.nummer % 3]], s, groesse=250)
        elif s < 4.4:
            n = int((s - .8) / (SCHLAG * 1.5))
            x = reihe[min(n, len(reihe) - 1)]
            t = (s - .8) % (SCHLAG * 1.5)
            stadtkarte(c, x, t * 4, 1.3)
            wucht(c, ["DEINE", "STRASSE?"], s - .8, y=430, groesse=150)
            text(c, x.strasse, 1360, 96, CREME, FETT)
            text(c, x.stadt.upper(), 1455, 54, GOLD, FETT)
        elif s < 5.2:
            fuellen(c, SCHWARZ)
            wucht(c, ["GIBT'S", "ALS POSTER."], s - 4.4, groesse=130)
        else:
            schluss(c, ende, s - 5.2)

    return bild, [0, .8, 1.4, 2.0, 2.6, 3.2, 3.8, 4.4, 5.2]


def gutschein(o, andere, tmp):
    wand, ende = raum(o, "wand", "schwarz", tmp), raum(o, "einzug", "schwarz", tmp)
    a, b, frage, antwort = [("NOCH EINE|VASE?", "WIEDER|SOCKEN?", "IM ERNST?", "SCHENK|IHR ZUHAUSE."),
                            ("NOCH EIN|GUTSCHEIN?", "NOCH EINE|KERZE?", "ERNSTHAFT?", "SCHENK|IHRE STRASSE."),
                            ("BROT UND|SALZ?", "SCHON|WIEDER?", "GEHT BESSER.", "EINZUG?|DAS HIER.")][o.nummer % 3]
    karten = [(0, SCHWARZ, a.split("|")), (1.2, ROT, b.split("|")), (2.4, SCHWARZ, [frage]),
              (3.2, WEISS, antwort.split("|"))]

    def bild(c, s):
        if s < 4.4:
            t0, grund, zeilen = [k for k in karten if k[0] <= s][-1]
            fuellen(c, grund)
            wucht(c, zeilen, s - t0, SCHWARZ if grund == WEISS else WEISS, groesse=140)
        elif s < 6.4:
            V.clip_zeigen(c, wand, s - 4.4, 1.12 - .06 * weich((s - 4.4) / 2))
            wucht(c, ["DAS VERGISST", "KEINER."], s - 4.4, SCHWARZ, y=250, groesse=80, feld=WEISS)
        else:
            schluss(c, ende, s - 6.4)

    return bild, [0, 1.2, 2.4, 3.2, 4.4, 6.4]


def quiz(o, andere, tmp):
    ende = raum(o, "einzug", "salbei", tmp)

    def bild(c, s):
        if s < 4.0:
            stadtkarte(c, o, s, 1.0, hervor=weich((s - .8) / .3))
            wucht(c, ["WELCHE STADT", "IST DAS?"], s, y=380, groesse=106)
            if s >= 1.6:
                n = 3 - int((s - 1.6) / .8)
                wucht(c, [str(max(n, 1))], (s - 1.6) % .8, GOLD, y=1420, groesse=300)
        elif s < 5.4:
            fuellen(c, ROT)
            wucht(c, [o.stadt.upper()], s - 4.0, y=H * .44, groesse=190)
            text(c, o.strasse, H * .44 + 180, 70, WEISS, FETT)
            text(c, "Gewusst? Schreib's in die Kommentare.", 1420, 42, WEISS, "Jost", False)
        else:
            schluss(c, ende, s - 5.4)

    return bild, [0, 1.6, 2.4, 3.2, 4.0, 5.4]


def farben(o, andere, tmp):
    stile = [("weiss", "HELL."), ("schwarz", "DUNKEL."), ("salbei", "SALBEI.")]
    waende = [raum(o, "wand", f, tmp) for f, _ in stile]
    ende = raum(o, "einzug", "schwarz", tmp)

    def bild(c, s):
        if s < .8:
            fuellen(c, SCHWARZ)
            wucht(c, ["WELCHER", "BIST DU?"], s, groesse=150)
        elif s < 6.0:
            # erst in Ruhe je Farbe, dann schneller Wechsel auf jedem Schlag
            n = int((s - .8) / 1.2) if s < 4.4 else int((s - 4.4) / SCHLAG) % 3
            t = (s - .8) % 1.2 if s < 4.4 else (s - 4.4) % SCHLAG
            V.clip_zeigen(c, waende[n], .5 + (s - .8) * .6, 1.14 + .03 * max(0, 1 - t / .2))
            wucht(c, [stile[n][1]], t, SCHWARZ, y=250, groesse=100, feld=WEISS)
        else:
            schluss(c, ende, s - 6.0)

    return bild, [0, .8, 2.0, 3.2, 4.4, 4.8, 5.2, 5.6, 6.0]


def anfang(o, andere, tmp):
    wand, ende = raum(o, "wand", "weiss", tmp), raum(o, "einzug", "weiss", tmp)

    def bild(c, s):
        if s < 4.4:
            # die Strassen wachsen vom Herz aus nach aussen
            fuellen(c, NACHT)
            r = 40 + 1150 * weich(s / 3.6)
            c.save()
            c.arc(B / 2, H / 2, r, 0, 2 * np.pi)
            c.clip()
            V.karte(c, o.d, o.teile, o.punkt, 1.2 + .04 * s, weich((s - 2.8) / .3))
            c.restore()
            puls = 1 + .25 * max(0, 1 - (s % .8) / .2)
            for groesse, ton in ((66, CREME), (51, ROT)):
                Z.herz(c, B / 2, H / 2, groesse * puls)
                c.set_source_rgb(*ton)
                c.fill()
            V.verlauf(c, 0, 640, .95)
            V.verlauf(c, H, 1200, .95)
            if s < 2.4:
                wucht(c, [["HIER HAT ALLES", "ANGEFANGEN."], ["EUER ERSTER", "SCHLÜSSEL."],
                          ["HIER FING", "ALLES AN."]][o.nummer % 3], s, y=360, groesse=92)
            else:
                wucht(c, ["UND BEI EUCH?"], s - 2.4, y=360, groesse=104)
                text(c, f"{o.strasse}, {o.stadt}", 1420, 62, CREME, FETT)
        elif s < 6.4:
            V.clip_zeigen(c, wand, s - 4.4, 1.12 - .06 * weich((s - 4.4) / 2))
            wucht(c, ["FÜR IMMER", "AN DER WAND."], s - 4.4, SCHWARZ, y=250, groesse=80, feld=WEISS)
        else:
            schluss(c, ende, s - 6.4)

    return bild, [0, 2.4, 4.4, 6.4]


FORMATE = {"tempo": tempo, "gutschein": gutschein, "quiz": quiz, "farben": farben, "anfang": anfang}


def beat(ziel, schnitte, nummer):
    """Selbst erzeugter harter Beat (keine fremden Rechte): Kick, Clap, Bass, Einschlag auf jedem Schnitt."""
    sr = 44100
    ton = np.zeros(int(sr * DAUER))
    zufall = np.random.default_rng(nummer)

    def rein(start, welle):
        a = int(start * sr)
        b = min(len(ton), a + len(welle))
        if a < b:
            ton[a:b] += welle[:b - a]

    def zeit(dauer):
        return np.arange(int(sr * dauer)) / sr

    t = zeit(.3)
    kick = np.tanh(3 * np.sin(2 * np.pi * (46 * t + 4 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11))
    t = zeit(.16)
    clap = zufall.standard_normal(len(t)) * np.exp(-t * 28) * .5
    hut = np.diff(zufall.standard_normal(int(sr * .04) + 1)) * np.exp(-zeit(.04) * 110) * .22
    grund = [41, 41, 44, 39][nummer % 4]
    for k in range(int(DAUER / SCHLAG)):
        s = k * SCHLAG
        rein(s, kick)
        rein(s + SCHLAG / 2, hut)
        if k % 2:
            rein(s, clap)
        f = 440 * 2 ** ((grund + [0, 0, 3, -2][(k // 4) % 4] - 69) / 12)
        t = zeit(SCHLAG / 2)
        saege = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 9))
        rein(s + SCHLAG / 2, saege * np.minimum(1, t / .01) * np.minimum(1, (SCHLAG / 2 - t) / .02) * .4)
    t = zeit(.7)
    einschlag = np.sin(2 * np.pi * 34 * t) * np.exp(-t * 5) * 1.2 + zufall.standard_normal(len(t)) * np.exp(-t * 9) * .35
    for n, s in enumerate(schnitte):
        rein(s, einschlag)
        if n:  # Anlauf vor dem Schnitt
            t = zeit(.3)
            rein(s - .3, zufall.standard_normal(len(t)) * (t / .3) ** 3 * .35)
    ton = np.tanh(ton * .8)
    ton *= np.minimum(1, np.linspace(DAUER, 0, len(ton)) / .5)
    ton = (ton / np.abs(ton).max() * .8 * 32767).astype(np.int16)
    with wave.open(ziel, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(ton.tobytes())


def video(name, nummer, aus, cache):
    global NUMMER
    NUMMER = nummer
    o = ort(nummer, cache)
    andere = []
    if name == "tempo":  # fuenf weitere Staedte fuer den schnellen Durchlauf
        staedte = {o.stadt}
        for n in [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]:
            x = ort(n, cache)
            if x.stadt not in staedte and len(andere) < 5:
                andere.append(x)
                staedte.add(x.stadt)
    ziel = aus / f"{name}-{nummer:02d}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        malen, schnitte = FORMATE[name](o, andere, tmp)
        beat(f"{tmp}/m.wav", schnitte, nummer)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{B}x{H}",
                               "-r", str(FPS), "-i", "-", "-i", f"{tmp}/m.wav", *V.MASTER, "-shortest", "-movflags", "+faststart", str(ziel)],
                              stdin=subprocess.PIPE)
        bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
        c = cairo.Context(bild)
        for f in range(int(DAUER * FPS)):
            s = f / FPS
            malen(c, s)
            blitz = max([1 - (s - t) / .12 for t in schnitte[1:] if 0 <= s - t < .12], default=0)
            if blitz:
                c.set_source_rgba(1, 1, 1, .55 * blitz)
                c.paint()
            bild.flush()
            ff.stdin.write(bytes(bild.get_data()))
        ff.stdin.close()
        assert ff.wait() == 0
    return o, ziel


if __name__ == "__main__":
    aus = Path(sys.argv[1])
    cache = aus / "orte"
    cache.mkdir(parents=True, exist_ok=True)
    Z.karte.D.holen = M.HOLEN
    for auftrag in sys.argv[2:]:
        name, nummer = auftrag.split(":")
        try:
            o, ziel = video(name, int(nummer), aus, cache)
        except (Exception, SystemExit) as e:
            print("FEHLER", auftrag, repr(e), flush=True)
            continue
        print(f"OK|{name}|{nummer}|{ziel.name}|{o.strasse}|{o.stadt}|{o.viertel}", flush=True)
