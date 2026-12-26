#!/usr/bin/env python3
"""Setzt ein Titelbild an den Anfang fertiger Videos (0,4 s): Plattformen nehmen das erste Bild als Vorschau.
Alles Wichtige liegt zwischen y=240 und y=1680, weil das Profilraster oben und unten abschneidet.
Aufruf: python3 -I marketing/cover.py ZIELORDNER video.mp4 [video.mp4 ...]"""
import subprocess
import sys
import tempfile
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image

B, H = 1080, 1920
SCHRIFT = "Inter Display Black"
DUNKEL, WEISS, ROT = (.05, .05, .06), (1, 1, 1), (.90, .22, .24)
TITEL = [("DEINE STRASSE", "ALS POSTER"), ("DAS GESCHENK", "ZUM EINZUG"), ("EUER ZUHAUSE", "ALS POSTER")]
FARBEN = [(DUNKEL, WEISS, ROT), (ROT, WEISS, DUNKEL), (DUNKEL, WEISS, ROT)]  # Grund, Schrift, Preisfeld


def zeile(c, text, y, groesse, farbe, font=SCHRIFT):
    """Zentrierte Zeile, bei Bedarf verkleinert, damit links und rechts 70 px frei bleiben."""
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(groesse)
    breite = c.text_extents(text)[4]
    if breite > B - 140:
        c.set_font_size(groesse * (B - 140) / breite)
        breite = B - 140
    c.set_source_rgb(*farbe)
    c.move_to((B - breite) / 2, y)
    c.show_text(text)


def titelbild(video, nummer, tmp):
    """Titelbild aus dem Schlussbild (Poster im Raum), mit grosser Zeile und Preis."""
    ende = f"{tmp}/ende.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "8.5", "-i", str(video), "-frames:v", "1", ende], check=True)
    ausschnitt = np.array(Image.open(ende).convert("RGBA").crop((0, 305, B, 1305)))[:, :, [2, 1, 0, 3]].copy()
    foto = cairo.ImageSurface.create_for_data(memoryview(ausschnitt).cast("B"), cairo.FORMAT_ARGB32, B, 1000)

    grund, schrift, preis = FARBEN[nummer % 3]
    bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
    c = cairo.Context(bild)
    c.set_source_rgb(*grund)
    c.paint()
    c.set_source_surface(foto, 0, 520)
    c.rectangle(0, 520, B, 1000)
    c.fill()
    oben, unten = TITEL[nummer % 3]
    zeile(c, oben, 370, 128, schrift)
    zeile(c, unten, 492, 128, schrift)
    c.set_source_rgb(*preis)
    c.rectangle(0, 1520, B, 150)
    c.fill()
    zeile(c, "ab 24 €  ·  Versand gratis", 1620, 68, WEISS)
    zeile(c, "mellivo.de  ·  Beispielbild, ohne Rahmen", 1740, 36, WEISS, "Jost")
    bild.write_to_png(f"{tmp}/cover.png")
    return f"{tmp}/cover.png"


if __name__ == "__main__":
    ziel = Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    for video in map(Path, sys.argv[2:]):
        nummer = sum(int(x) for x in video.stem.split("-") if x.isdigit())
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", titelbild(video, nummer, tmp),
                            "-filter_complex", "[0:v][1:v]overlay=enable='lt(t,0.4)'", "-c:v", "libx264",
                            "-preset", "medium", "-crf", "19", "-maxrate", "10M", "-bufsize", "20M",
                            "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
                            str(ziel / video.name)], check=True)
        print("OK", video.name, flush=True)
