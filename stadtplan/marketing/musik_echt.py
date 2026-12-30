"""Echte Musik statt selbst erzeugter Toene: Kevin MacLeod (incompetech.com), CC BY 4.0.

Die Lizenz erlaubt Werbung, verlangt aber die Namensnennung: nachweis() gehoert in jeden Beschreibungstext.
Die Dateien werden bei Bedarf geladen und nicht ins Repo gelegt.
"""
import subprocess
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

QUELLE = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/"
ABLAGE = Path.home() / ".cache" / "mellivo-musik"
SR = 44100

TITEL = [
    "Voxel Revolution", "Newer Wave", "Aerosol of my Love", "Paradise Found", "Realizer", "Raving Energy",
    "Laserpack", "Loopster", "Fantasia Fantasia", "Werq", "Street Party", "Verano Sensual", "Tech Live",
    "Island Meet and Greet", "Cheery Monday", "Android Sock Hop", "Space Jazz", "Backbay Lounge",
    "Samba Isobel", "Moonlight Beach", "Jazz Brunch", "Blippy Trance", "Funkorama", "Life of Riley",
    "Carefree", "Wallpaper", "Cipher", "Getting it Done", "Hep Cats", "Disco con Tutti",
]


def titel(saat):
    return TITEL[saat % len(TITEL)]


def nachweis(saat):
    return f"Musik: „{titel(saat)}“ – Kevin MacLeod (incompetech.com), CC BY 4.0"


def _laden(name):
    ziel = ABLAGE / f"{name}.mp3"
    if not ziel.exists():
        ABLAGE.mkdir(parents=True, exist_ok=True)
        anfrage = urllib.request.Request(QUELLE + urllib.parse.quote(f"{name}.mp3"),
                                         headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(anfrage, timeout=60) as antwort:
            daten = antwort.read()
        teil = ziel.with_suffix(".teil")
        teil.write_bytes(daten)
        teil.rename(ziel)
    roh = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ziel), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(roh, np.float32).astype(np.float64)


def _einstieg(ton, laenge):
    """Die lebendigste Stelle suchen, damit das Video nicht mit einem leisen Intro beginnt."""
    block = SR // 10
    kraft = np.sqrt(np.add.reduceat(ton ** 2, np.arange(0, len(ton) - block, block)) / block)
    fenster = int(laenge * 10)
    mittel = np.convolve(kraft, np.ones(fenster) / fenster, "valid")
    ziel = np.argmax(mittel >= np.percentile(mittel, 75))  # erste Stelle, die zum kraeftigen Viertel gehoert
    anstieg = np.diff(kraft, prepend=kraft[0])
    a, b = max(0, ziel - 15), min(len(kraft), ziel + 16)
    return int(a + np.argmax(anstieg[a:b])) * block  # auf einem Schlag einsetzen


def musik(pfad, saat, dauer, tippen=()):
    lied = _laden(titel(saat))
    n = int(SR * dauer)
    start = _einstieg(lied, dauer)
    ton = lied[start:start + n].copy()
    ton = np.pad(ton, (0, n - len(ton)))
    ton *= .9 / (np.abs(ton).max() or 1)
    x = np.arange(n) / SR
    if tippen:  # Musik leiser, solange getippt wird
        ton *= 1 - .7 * np.clip((x - .9) / .15, 0, 1) * np.clip((2.4 - x) / .15, 0, 1)
        z = np.random.default_rng(saat)
        kurz = np.arange(int(SR * .05)) / SR
        for s, stark in [(s, .5) for s in tippen] + [(2.23, .7)]:
            anschlag = np.convolve(z.uniform(-1, 1, len(kurz)), np.ones(4) / 4, "same") * np.exp(-kurz * 190)
            koerper = np.sin(2 * np.pi * z.uniform(170, 260) * kurz) * np.exp(-kurz * 110)
            i = int(s * SR)
            ton[i:i + len(kurz)] += (anschlag * 1.5 + koerper * .8)[:n - i] * stark
    ton *= np.minimum(1, x * 100) * np.minimum(1, (dauer - x) / .5)
    with wave.open(pfad, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((ton / max(1, np.abs(ton).max()) * 29000).astype(np.int16).tobytes())
