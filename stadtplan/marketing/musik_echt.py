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
"Voxel Revolution", "Newer Wave", "Aerosol of my Love", "Paradise Found", "Realizer", "Raving Energy", "Laserpack", "Loopster", "Fantasia Fantasia", "Werq", "Street Party", "Verano Sensual", "Tech Live", "Island Meet and Greet", "Cheery Monday", "Android Sock Hop", "Space Jazz", "Backbay Lounge", "Samba Isobel", "Moonlight Beach", "Jazz Brunch", "Blippy Trance", "Funkorama", "Life of Riley", "Carefree", "Wallpaper", "Cipher", "Getting it Done", "Hep Cats", "Disco con Tutti", "Evening", "Guzheng City", "On Hold for You", "Canon In D Interstellar Mix", "Adding the Sun", "Still Pickin", "Del Rio Bravo", "Aquarium", "Fuzzball Parade", "Almost Bliss", "Glitter Blast", "Onion Capers", "Derp Nugget", "Club Seamus", "Crinoline Dreams", "Industrious Ferret", "Balloon Game", "Zazie", "Bummin on Tremelo", "Angel Share", "Wepa", "Galway", "Doobly Doo", "Funin and Sunin", "Digital Lemonade", "Mischief Maker", "March of the Spoons", "Village Consort", "Pookatori and Friends", "Special Spotlight", "Shenyang", "Rainbows", "On My Way", "Delightful D", "Salty Ditty", "Nowhere Land", "Bit Shift", "Nonstop", "Super Power Cool Dude", "Fife and Drum", "Carpe Diem", "Inspired", "Blue Ska", "Mighty Like Us", "Christmas Rap", "Fretless", "Bit Quest", "Groundwork", "Kings of Tara", "The Show Must Be Go", "Kawai Kitsune", "Funky Chunk", "In Your Arms", "Disco Medusae", "Bumba Crossing", "Daily Beetle", "Destiny Day", "Zanzibar", "Two Finger Johnny", "Sunflower Dance Party", "Allada", "Electro Cabello", "Crunk Knight", "Master of the Feast", "Montauk Point", "Aurea Carmina", "Gonna Start v2", "Pamgaea", "River Valley Breakdown", "Move Forward", "Happy Bee - Surf", "Happy Bee", "Local Forecast", "New Friendly", "Batty McFaddin - Slower", "Sidewalk Shade - slower", "Sidewalk Shade", "Fig Leaf Times Two", "Americana", "Moon Lounge Omicron Prime", "Electrodoodle", "Who Likes to Party", "Reunited", "Brittle Rille", "Music to Delight", "Beachfront Celebration", "Got Funk", "Overcast", "Jingle Bells", "Bicycle", "Leblon", "Lagoa v2", "Lagoa v1", "Our Story Begins", "Chipper Doodle v2", "Heroic Age", "Presenterator", "Funk Game Loop", "Quasi Motion", "Pixel Peeker Polka - slower", "Arcane", "Super Friendly", "Melodie Victoria", "Comin Round the Mountain", "Airport Lounge", "Motivator", "Hustle", "Silly Fun", "Fluffing a Duck", "The Forest and the Trees", "Autumn Day", "Itty Bitty 8 Bit", "Aces High", "Honey Bee", "Sneaky", "Pinball Spring", "Merry Go Slower - Distressed", "Merry Go Slower", "Court of the Queen", "Thatched Villagers"
]


def titel(saat):
    return TITEL[saat % len(TITEL)]


def nachweis(name):
    return f"Musik: „{name}“ – Kevin MacLeod (incompetech.com), CC BY 4.0"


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
    for k in range(5):  # ein Lied, das gerade nicht laedt, wird uebersprungen
        name = titel(saat + k * 37)
        try:
            lied = _laden(name)
            break
        except (OSError, subprocess.CalledProcessError):
            if k == 4:
                raise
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
    return name
