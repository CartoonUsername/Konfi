#!/usr/bin/env python3
"""Hochkant-Videos für Zweisam: Chat mit Tippgeräusch, dann der fertige Hoodie.  python3 video.py [NUMMER ...]"""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER), str(HIER.parent / "stadtplan" / "marketing")]
import chatui as U  # noqa: E402
import motiv as M  # noqa: E402
import musik_echt  # noqa: E402

B, H, FPS = 1080, 1920, 30
PAAR = dict(datum="14.06.2021", ort="Köln, Rheinufer", koord="50.9413° N · 6.9583° O")
# (Gegenüber, Verlauf [(von mir, Text)], Überschrift, Motiv)
VIDEOS = [
    ("Jule", [(False, "Jahrestag ist in 2 Wochen 😬"), (True, "und?"), (False, "er hat alles"),
              (True, "auch euren ersten Tag zum Anziehen?")], "Euer Tag. Euer Ort.", PAAR),
    ("Schatz", [(False, "weißt du noch unser erstes Treffen?"), (True, "14.06.2021"), (False, "WOW"),
                (True, "und ich weiß auch wo")], "Für euch zwei", PAAR),
    ("Bruder", [(False, "was schenken wir Mama?"), (True, "Blumen"), (False, "ernsthaft?"),
                (True, "ok. was mit Balu drauf")], "Balu kommt mit", dict(tier="Balu")),
    ("Mia", [(False, "mir ist kalt"), (True, "nimm meinen Hoodie"), (False, "ich will einen eigenen"),
             (True, "dann kriegen wir zwei 🥺")], "Nur zusammen komplett", PAAR),
    ("Lea", [(False, "mein Hund wird 10 🥺"), (True, "Torte?"), (False, "darf er nicht"),
             (True, "dann trag ihn einfach")], "Dein Tier auf dem Herzen", dict(tier="Mila")),
    ("Tom", [(False, "sie sagt ich vergesse jedes Datum"), (True, "stimmt ja auch"), (False, "hilf"),
             (True, "zieh es einfach an 😂")], "Nie wieder vergessen", PAAR),
]
PREIS = {"paar": "2er-Set 119,95 €", "tier": "59,95 €"}
HINWEIS = "Schemazeichnung"


def mitte(d, y, text, art, gr, farbe):
    d.text((B / 2, y), text, font=M.schrift(art, gr), fill=farbe, anchor="mm")


def produkt(ueberschrift, mot, t):
    b = Image.new("RGB", (B, H), (239, 231, 220))
    d = ImageDraw.Draw(b)
    mitte(d, 330, ueberschrift, "gross", 86, M.DUNKEL)
    z = min(1, t / .5)
    z = 1 - (1 - z) ** 3
    stoffe = [M.WEIN] if "tier" in mot else [M.WEIN, M.DUNKEL]
    breite = 620 if len(stoffe) == 1 else 520
    for i, stoff in enumerate(stoffe):
        h = M.hoodie(breite, stoff, **mot)
        x = (B - breite) // 2 if len(stoffe) == 1 else 10 + i * 540
        b.paste(h, (x, int(520 + (1 - z) * 220 + (0 if len(stoffe) > 1 else -40))), h)
    mitte(d, 1330, PREIS["tier" if "tier" in mot else "paar"], "klein", 66, M.WEIN)
    mitte(d, 1430, "Zweisam", "gross", 74, M.DUNKEL)
    mitte(d, 1510, HINWEIS, "klein", 30, (120, 110, 100))
    return b


def bauen(nr):
    wer, verlauf, titel, mot = VIDEOS[nr]
    stil = ["gruen", "insta", "gruen_dunkel"][nr % 3]
    s = U.STILE[stil]
    t, plan, anschlaege = 0.0, [], []
    for i, (ich, text) in enumerate(verlauf):
        if ich:
            schritt = min(.07, 1.4 / len(text))
            start = t + .25
            anschlaege += [start + k * schritt for k in range(len(text))]
            ende = start + len(text) * schritt + .2
            plan.append((ende, ich, text, start, schritt))
            t = ende
        else:
            t = t if i == 0 else t + 1.0
            plan.append((t, ich, text, None, None))
    wechsel = plan[-1][0] + .9
    dauer = wechsel + 3.5
    blasen = [U.blase(s, stil, ich, text, "21:14") for _, ich, text, _, _ in plan]

    def bild(zeit):
        if zeit >= wechsel:
            return produkt(titel, mot, zeit - wechsel)
        b = Image.new("RGB", (B, H), s["grund"])
        getippt, taste = "", ""
        for ende, ich, text, start, schritt in plan:
            if ich and start <= zeit < ende:
                n = min(len(text), int((zeit - start) / schritt) + 1)
                getippt, taste = text[:n], text[n - 1] if n < len(text) else ""
        y = U.OBEN + 60
        for (ende, ich, *_), bl in zip(plan, blasen):
            if zeit >= ende:
                b.paste(bl, (B - bl.width - 28 if ich else 28, y), bl)
                y += bl.height + 22
        U.kopf(b, s, stil, wer, False, (150, 96, 160))
        U.tastatur(b, s, stil, getippt, taste)
        return b

    return bild, dauer, anschlaege


def ton(pfad, dauer, anschlaege, nr):
    rate = 44100
    spur = np.zeros(int(dauer * rate) + rate, dtype=np.float32)
    klicks = [np.asarray(musik_echt._klick(k), dtype=np.float32) for k in range(1, 8)]
    zufall = np.random.default_rng(nr)
    for s in anschlaege:
        k = klicks[zufall.integers(len(klicks))]
        if k.ndim > 1:
            k = k.mean(axis=1)
        if np.abs(k).max() > 1.5:
            k = k / 32768
        i = int(s * rate)
        spur[i:i + len(k)] += .35 * k
    with wave.open(pfad, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(spur[:int(dauer * rate)], -1, 1) * 32767).astype("<i2").tobytes())


for nr in [int(x) for x in sys.argv[1:]] or range(len(VIDEOS)):
    bild, dauer, anschlaege = bauen(nr)
    ziel = HIER / "videos" / f"zweisam-{nr + 1:02d}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        ton(f"{tmp}/t.wav", dauer, anschlaege, nr)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}",
                               "-r", str(FPS), "-i", "-", "-i", f"{tmp}/t.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                               "-crf", "20", "-c:a", "aac", "-shortest", str(ziel)], stdin=subprocess.PIPE)
        for i in range(int(dauer * FPS)):
            ff.stdin.write(bild(i / FPS).tobytes())
        ff.stdin.close()
        assert ff.wait() == 0
    bild(dauer - .1).save(HIER / "videos" / f"zweisam-{nr + 1:02d}.jpg")
    print(ziel.name, round(dauer, 1), "s")
