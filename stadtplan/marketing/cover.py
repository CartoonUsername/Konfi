#!/usr/bin/env python3
"""Endfertigung vor dem Hochladen: Titelbild (0,4 s), Lautheit auf -14 LUFS, hohe Datenrate, Qualitaetspruefung.
Nur Videos, die die Pruefung bestehen, landen im Zielordner. Das erste Bild ist bei den Plattformen die Vorschau.
Alles Wichtige liegt zwischen y=240 und y=1680, weil das Profilraster oben und unten abschneidet.
Aufruf: python3 -I marketing/cover.py ZIELORDNER video.mp4 [video.mp4 ...]"""
import json
import shutil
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
TITEL = [("DEINE STRASSE", "ALS POSTER"), ("DAS GESCHENK", "ZUM EINZUG"), ("EUER ORT", "AN DER WAND"),
         ("WO ALLES", "ANFING"), ("KEIN", "GUTSCHEIN"), ("DEIN KIEZ", "ALS BILD"), ("NEUE ADRESSE?", "NEUES BILD"),
         ("FÜR MAMA", "UND PAPA"), ("EUER ERSTES", "ZUHAUSE"), ("DEINE STADT", "DEIN NAME")]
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
    ausschnitt = np.array(Image.open(ende).convert("RGBA").crop((0, 450, B, 1450)))[:, :, [2, 1, 0, 3]].copy()
    foto = cairo.ImageSurface.create_for_data(memoryview(ausschnitt).cast("B"), cairo.FORMAT_ARGB32, B, 1000)

    grund, schrift, preis = FARBEN[nummer % len(FARBEN)]
    bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, B, H)
    c = cairo.Context(bild)
    c.set_source_rgb(*grund)
    c.paint()
    c.set_source_surface(foto, 0, 520)
    c.rectangle(0, 520, B, 1000)
    c.fill()
    oben, unten = TITEL[nummer % len(TITEL)]
    zeile(c, oben, 370, 128, schrift)
    zeile(c, unten, 492, 128, schrift)
    c.set_source_rgb(*preis)
    c.rectangle(0, 1520, B, 150)
    c.fill()
    zeile(c, "ab 24 €  ·  Versand gratis", 1620, 68, WEISS)
    zeile(c, "mellivo.de  ·  Beispielbild, ohne Rahmen", 1740, 36, WEISS, "Jost")
    bild.write_to_png(f"{tmp}/cover.png")
    return f"{tmp}/cover.png"


def pruefen(video):
    """Gibt die Liste der Maengel zurueck (leer = darf hochgeladen werden)."""
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
                                      str(video)], capture_output=True, text=True, check=True).stdout)
    bild = next(x for x in info["streams"] if x["codec_type"] == "video")
    maengel = []
    if (bild["width"], bild["height"], bild["r_frame_rate"]) != (B, H, "30/1"):
        maengel.append("Format ist nicht 1080x1920 mit 30 Bildern")
    if bild.get("color_space") != "bt709":
        maengel.append("Farbraum ist nicht BT.709")
    if abs(float(info["format"]["duration"]) - 9) > .2:
        maengel.append("Dauer ist nicht 9 s")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128",
                          "-vf", "blackdetect=d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
    laut = float(log.rsplit("I:", 1)[1].split("LUFS")[0])
    if not -17 <= laut <= -11:
        maengel.append(f"Lautheit {laut} LUFS")
    if "black_start" in log:
        maengel.append("schwarze Stelle")
    with tempfile.TemporaryDirectory() as tmp:  # Schaerfe des Posters im Schlussbild
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "8.5", "-i", str(video), "-frames:v", "1", f"{tmp}/e.png"],
                       check=True)
        g = np.array(Image.open(f"{tmp}/e.png").convert("L").crop((220, 340, 860, 1220)), dtype=np.float32)
    schaerfe = float((4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).var())
    if schaerfe < 150:
        maengel.append(f"Poster unscharf ({schaerfe:.0f})")
    print(f"  Lautheit {laut} LUFS, Schaerfe {schaerfe:.0f}")
    return maengel


if __name__ == "__main__":
    ziel = Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    for video in map(Path, sys.argv[2:]):
        nummer = sum(int(x) for x in video.stem.split("-") if x.isdigit())
        with tempfile.TemporaryDirectory() as tmp:
            fertig = f"{tmp}/fertig.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", titelbild(video, nummer, tmp),
                            "-filter_complex",
                            "[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[t];"
                            "[0:v][t]overlay=enable='lt(t,0.4)',format=yuv420p[v];"
                            "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
                            "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high",
                            "-crf", "15", "-maxrate", "20M", "-bufsize", "40M", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", fertig], check=True)
            maengel = pruefen(fertig)
            if maengel:
                print("FEHLER", video.name, "; ".join(maengel), flush=True)
                continue
            shutil.move(fertig, ziel / video.name)
        print("OK", video.name, flush=True)
