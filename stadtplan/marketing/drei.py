#!/usr/bin/env python3
"""Hochkant-Video zum 3D-Viertel-Poster: Start am eigenen Haus, Zoom heraus, dann Fotoszenen.
  python3 drei.py POSTER.jpg ZIEL.mp4 [--haus 0.504,0.408] [--saat 3]
Das Poster kommt aus generator/konzepte/haus3d_real.py (--name "Unser Zuhause" --ohne-namen)."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER), str(HIER.parent / "shop")]
import musik_echt  # noqa: E402
import szenenfoto  # noqa: E402

W, H, FPS = 1080, 1920, 30
F = HIER.parent / "generator" / "fonts"
PAPIER, TINTE, ROT = (237, 230, 218), (46, 37, 33), (176, 46, 30)


def weich(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def kopf(bild, gross, klein):
    d = ImageDraw.Draw(bild)
    d.rectangle((0, 0, W, 330), fill=PAPIER)
    d.text((W / 2, 170), gross, font=ImageFont.truetype(str(F / "cormorant-garamond-600-normal.ttf"), 100), fill=TINTE, anchor="ms")
    d.text((W / 2, 260), klein, font=ImageFont.truetype(str(F / "jost-400-normal.ttf"), 46), fill=ROT, anchor="ms")


HAKEN = (("Welches ist euer Haus?", "Euer Viertel als 3D-Modell"),
         ("Hier wohnt ihr.", "und so sieht eure Straße aus"),
         ("Findet ihr euch wieder?", "euer Viertel in 3D"),
         ("Da hat alles angefangen", "eure Straße als 3D-Poster"),
         ("Ein Herz über eurem Dach", "das 3D-Viertel-Poster"),
         ("Kennt ihr diese Straße?", "Häuser aus amtlichen Daten"),
         ("Oma, guck mal!", "dein Haus als 3D-Poster"),
         ("Unser Haus. Unsere Straße.", "als 3D-Poster"))


def bilder(poster, haus, haken=HAKEN[0]):
    pw, ph = poster.size
    hx, hy = haus[0] * pw, haus[1] * ph
    feld_h = H - 330
    ganz = min(W * 0.94 / pw, (feld_h - 90) / ph)

    def ansicht(t):
        """t=0: nah am Haus, t=1: ganzes Poster."""
        z = (W / (pw * 0.22)) ** (1 - t) * ganz ** t
        cx, cy = hx + (pw / 2 - hx) * t, hy + (ph / 2 - hy) * t
        bild = Image.new("RGB", (W, H), PAPIER)
        teil = poster.transform((W, feld_h), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - feld_h / 2 / z),
                                resample=Image.BICUBIC, fillcolor=PAPIER)
        bild.paste(teil, (0, 330))
        return bild

    for i in range(int(6.5 * FPS)):
        s = i / FPS
        bild = ansicht(weich((s - 1.2) / 3.8))
        if s < 3.2:
            kopf(bild, *haken)
        else:
            kopf(bild, "Euer Viertel in 3D", "nach amtlichen Gebäudedaten")
        yield bild
    rand = poster.copy()
    ImageDraw.Draw(rand).rectangle((0, 0, pw - 1, ph - 1), outline=PAPIER, width=14)
    with tempfile.TemporaryDirectory() as tmp:
        rand.save(f"{tmp}/p.jpg", quality=95)
        for n, (gross, klein) in ((0, ("Für eure Wand", "mit eurem Haus markiert")),
                                  (1, ("Zum Einzug", "das Geschenk mit eurer Adresse")),
                                  (3, ("Euer Zuhause in 3D", "mellivo.de"))):
            foto = szenenfoto.setze(f"{tmp}/p.jpg", n, hinweis=False)
            for i in range(int(1.6 * FPS)):
                z = W / foto.width
                hoch = round(foto.height * z)
                zoom = z * (1 + 0.04 * i / (1.6 * FPS))
                bild = Image.new("RGB", (W, H), PAPIER)
                teil = foto.transform((W, hoch), Image.AFFINE, (1 / zoom, 0, foto.width / 2 - W / 2 / zoom, 0, 1 / zoom,
                                                                   foto.height / 2 - hoch / 2 / zoom), resample=Image.BICUBIC)
                bild.paste(teil, (0, 330 + (H - 330 - hoch) // 2))
                kopf(bild, gross, klein)
                ImageDraw.Draw(bild).text((W / 2, 330 + (H - 330 + hoch) // 2 + 60), "Beispielbild · Rahmen nicht enthalten",
                                          font=ImageFont.truetype(str(F / "jost-400-normal.ttf"), 34), fill=TINTE, anchor="ms")
                yield bild


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("poster")
    p.add_argument("ziel")
    p.add_argument("--haus", default="0.504,0.408")
    p.add_argument("--saat", type=int, default=3)
    a = p.parse_args()
    poster = Image.open(a.poster).convert("RGB")
    dauer = 6.5 + 3 * 1.6
    with tempfile.TemporaryDirectory() as tmp:
        lied = musik_echt.musik(f"{tmp}/m.wav", a.saat, dauer)
        f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-i", f"{tmp}/m.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                              "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.ziel],
                             stdin=subprocess.PIPE)
        for bild in bilder(poster, [float(v) for v in a.haus.split(",")], HAKEN[a.saat % len(HAKEN)]):
            f.stdin.write(bild.tobytes())
        f.stdin.close()
        assert f.wait() == 0
    print(a.ziel)
    print(musik_echt.nachweis(lied))
