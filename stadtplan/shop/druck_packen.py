#!/usr/bin/env python3
"""Verschluesselt die Druckdateien der neuen Staedte nach druck/ (das Repo ist oeffentlich).
Aufruf: DRUCK_SCHLUESSEL=<64 hex> python3 shop/druck_packen.py"""
import json
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER)]
import neu_bilder  # noqa: E402

ZIEL = HIER.parent / "druck"
ENC = """const fs=require('fs'),c=require('crypto');const [q,z]=process.argv.slice(1);
const iv=c.randomBytes(12),v=c.createCipheriv('aes-256-gcm',Buffer.from(process.env.DRUCK_SCHLUESSEL,'hex'),iv);
const d=Buffer.concat([v.update(fs.readFileSync(q)),v.final()]);fs.writeFileSync(z,Buffer.concat([iv,v.getAuthTag(),d]));"""

ZIEL.mkdir(exist_ok=True)
liste = {}
for h, art, viertel, stadt, vorschau, pdf in neu_bilder.posten():
    titel = f"{'Stadtplan-Poster' if art == 'stadtplan' else 'Schriftkarte'} {viertel}, {stadt}"
    liste[titel] = h
    for breite, format_ in (("30", "30x40"), ("50", "50x70"), ("70", "70x100")):
        quelle = pdf.with_name(pdf.name.replace("50x70", format_))
        subprocess.run(["node", "-e", ENC, str(quelle), str(ZIEL / f"{h}-{breite}.enc")], check=True)
(ZIEL / "liste.json").write_text(json.dumps(liste, ensure_ascii=False, indent=1))
print(len(liste), "Produkte,", len(list(ZIEL.glob("*.enc"))), "Dateien")
