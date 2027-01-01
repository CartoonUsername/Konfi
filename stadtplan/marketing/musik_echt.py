"""Ton der Videos: keine Musik, nur ganz leises Tippen mit echten iPhone-Klicks (Wunsch vom 1.1.).

Die Klicks liegen in ui/ (Quelle in ui/QUELLEN.txt). Videos ohne Tippen sind still.
"""
import wave
from pathlib import Path

import numpy as np

SR = 44100
LAUT = .16  # Spitze eines Klicks, etwa -16 dB


def nachweis(_):
    return ""


def _klick(nummer):
    with wave.open(str(Path(__file__).with_name("ui") / f"taste{nummer}.wav")) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64)
    return a / (np.abs(a).max() or 1)


def musik(pfad, saat, dauer, tippen=()):
    """Schreibt die Tonspur; tippen = Zeitpunkte der Anschlaege (Vibrationen ("brr", t) bleiben stumm)."""
    n = int(SR * dauer)
    ton = np.zeros(n)
    z = np.random.default_rng(saat)
    klicks = [_klick(k) for k in range(1, 8)]
    for s in tippen:
        if isinstance(s, tuple):
            continue
        t = klicks[z.integers(len(klicks))]
        i = int(s * SR)
        if 0 <= i < n:
            ton[i:i + len(t)] += t[:n - i] * LAUT * z.uniform(.85, 1)
    with wave.open(pfad, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(ton, -1, 1) * 32000).astype(np.int16).tobytes())
    return ""
