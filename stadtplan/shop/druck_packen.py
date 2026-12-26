#!/usr/bin/env python3
"""Verschluesselt die Druckdateien nach druck/ (das Repo ist oeffentlich) und schreibt druck/liste.json.
Neue Staedte: 30/50/70 aus katalog/neu. Die ersten 10 Viertel: nur die 50x70-Vorlage, der Worker rechnet
die anderen Groessen daraus. Deren Poster ohne Rahmen in 30/50/70 druckt die Gelato-App selbst (gelato=true).
Aufruf: DRUCK_SCHLUESSEL=<64 hex> python3 shop/druck_packen.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER)]
import neu_bilder  # noqa: E402

KAT = HIER.parent / "katalog"
ZIEL = HIER.parent / "druck"
ENC = """const fs=require('fs'),c=require('crypto');const [q,z]=process.argv.slice(1);
const iv=c.randomBytes(12),v=c.createCipheriv('aes-256-gcm',Buffer.from(process.env.DRUCK_SCHLUESSEL,'hex'),iv);
const d=Buffer.concat([v.update(fs.readFileSync(q)),v.final()]);fs.writeFileSync(z,Buffer.concat([iv,v.getAuthTag(),d]));"""
ALT = ["Ehrenfeld, Köln", "Nippes, Köln", "Kreuzberg, Berlin", "Prenzlauer Berg, Berlin", "Eppendorf, Hamburg",
       "Winterhude, Hamburg", "Haidhausen, München", "Schwabing, München", "Plagwitz, Leipzig", "Südvorstadt, Leipzig"]


def kurz(x):
    """Dateinamen der ersten Kartenserie: ohne Umlautpunkte (koln, sudvorstadt)."""
    return x.lower().translate(str.maketrans("äöü ", "aou-"))


def hintergrund(pdf):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-png", "-r", "10", "-singlefile", str(pdf), f"{t}/s"], check=True)
        return "#%02x%02x%02x" % Image.open(f"{t}/s.png").convert("RGB").getpixel((2, 2))


def packen(pdf, name):
    subprocess.run(["node", "-e", ENC, str(pdf), str(ZIEL / f"{name}.enc")], check=True)


def titel(art, viertel, stadt):
    return f"{'Stadtplan-Poster' if art == 'stadtplan' else 'Schriftkarte'} {viertel}, {stadt}"


ZIEL.mkdir(exist_ok=True)
liste = {}
for h, art, viertel, stadt, _, pdf in neu_bilder.posten():
    for breite in ("30", "50", "70"):
        format_ = {"30": "30x40", "50": "50x70", "70": "70x100"}[breite]
        packen(pdf.with_name(pdf.name.replace("50x70", format_)), f"{h}-{breite}")
    liste[titel(art, viertel, stadt)] = {"datei": h, "bg": hintergrund(pdf), "gelato": False}
for ort in ALT:
    viertel, stadt = ort.split(", ")
    s = neu_bilder.handle(viertel)
    for art, pdf in (("stadtplan", next(KAT.glob(f"{kurz(viertel)}_{kurz(stadt)}_*_rahmen_50x70.pdf"))),
                     ("schrift", KAT / "konzepte" / f"schrift_{s}_50x70.pdf")):
        h = ("stadtplan-poster-" if art == "stadtplan" else "schriftkarte-") + f"{s}-{neu_bilder.handle(stadt)}"
        packen(pdf, f"{h}-50")
        liste[titel(art, viertel, stadt)] = {"datei": h, "bg": hintergrund(pdf), "gelato": True}
(ZIEL / "liste.json").write_text(json.dumps(liste, ensure_ascii=False, indent=1))
print(len(liste), "Produkte,", len(list(ZIEL.glob("*.enc"))), "Dateien")
