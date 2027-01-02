#!/usr/bin/env python3
"""Neue Städte: je Viertel Stadtplan (drei Größen) und Schriftkarte nach katalog/neu/."""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "konzepte")]
import kollektion as K  # noqa: E402
import basis  # noqa: E402
import bauen  # noqa: E402

K.ZIEL = os.path.join(HIER, "..", "katalog", "neu")
basis.ZIEL = K.ZIEL
K.STADT = bauen.STADTDATEI = {"Frankfurt am Main": "Frankfurt", "Stuttgart": "Stuttgart", "Düsseldorf": "Duesseldorf",
                              "Dresden": "Dresden", "Hannover": "Hannover"}
K.VIERTEL = bauen.VIERTEL = [
    ("Bornheim, Frankfurt am Main", "salbei"), ("Sachsenhausen-Nord, Frankfurt am Main", "tinte"),
    ("Stuttgart-Mitte, Stuttgart", "papier"), ("Bad Cannstatt, Stuttgart", "terracotta"),
    ("Flingern-Nord, Düsseldorf", "nacht"), ("Pempelfort, Düsseldorf", "salbei"),
    ("Äußere Neustadt, Dresden", "terracotta"), ("Blasewitz, Dresden", "blaupause"),
    ("Linden-Nord, Hannover", "tinte"), ("List, Hannover", "papier")]

if __name__ == "__main__":
    os.makedirs(K.ZIEL, exist_ok=True)
    K.main()
    bauen.schriftkarten()
