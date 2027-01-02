#!/usr/bin/env python3
"""Logo-Entwürfe für Namensvorschläge: python3 logos.py ZIEL.png"""
import subprocess
import sys
import tempfile
from pathlib import Path

from retro import schriften

C, R, D = "#f1e6cf", "#c4343f", "#17181c"
HERZ_L = "M100 58 C82 20 22 22 22 78 C22 122 68 146 100 180 Z"
HERZ_R = "M100 58 C118 20 178 22 178 78 C178 122 132 146 100 180 Z"


def karte(grund, inhalt):
    return f'<svg width="800" height="800" viewBox="0 0 400 400"><rect width="400" height="400" fill="{grund}"/>{inhalt}</svg>'


def text(x, y, t, fam, gr, farbe, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{gr}" fill="{farbe}" text-anchor="middle" {extra}>{t}</text>'


duobande = karte(D, f'''<g fill="none" stroke-width="17"><circle cx="165" cy="135" r="58" stroke="{C}"/><circle cx="235" cy="135" r="58" stroke="{R}"/>
<path d="M200 89 A58 58 0 0 1 223 135" stroke="{C}"/></g>{text(200, 290, "DUOBANDE", "A", 72, C, 'letter-spacing="5"')}
{text(200, 332, "zu zweit unterwegs", "P", 23, R)}''')

haelfte = karte(C, f'''<g transform="translate(100 30)"><path d="{HERZ_L}" fill="{R}" transform="translate(-9 0)"/><path d="{HERZ_R}" fill="{D}" transform="translate(9 0)"/></g>
{text(200, 292, "Herzhälfte", "P", 60, D)}{text(200, 340, "PARTNERLOOK", "G", 21, R, 'letter-spacing="8"')}''')

team = karte(R, f'''<circle cx="200" cy="200" r="165" fill="none" stroke="{C}" stroke-width="7"/><circle cx="200" cy="200" r="148" fill="none" stroke="{C}" stroke-width="2"/>
<path id="o" d="M85 200 A115 115 0 0 1 315 200" fill="none"/><path id="u" d="M72 200 A128 128 0 0 0 328 200" fill="none"/>
<text font-family="G" font-size="38" letter-spacing="7" fill="{C}" text-anchor="middle"><textPath href="#o" startOffset="50%">TEAM</textPath></text>
{text(200, 258, "2", "G", 170, C, f'stroke="{D}" stroke-width="14" paint-order="stroke"')}
<text font-family="G" font-size="30" letter-spacing="7" fill="{C}" text-anchor="middle"><textPath href="#u" startOffset="50%">ZU ZWEIT</textPath></text>''')

ziel = Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp())
(tmp / "l.html").write_text(f'<meta charset="utf-8"><style>{schriften()}body{{margin:0;display:flex}}</style>' + duobande + haelfte + team)
subprocess.run(["node", "-e", "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:2400,height:800}});"
                "await p.goto('file://%s');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:'%s'});await b.close()})()" % (tmp / "l.html", ziel)], check=True)
