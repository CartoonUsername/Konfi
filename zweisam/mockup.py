#!/usr/bin/env python3
"""Produktbilder (gezeichnete Mockups mit Stoffschattierung) für den Shop: python3 mockup.py"""
import base64
import io
import json
import subprocess
import tempfile
from pathlib import Path


import motiv as M

ZIEL = Path(__file__).resolve().parent / "bilder"
PAAR = dict(datum="14.06.2021", ort="Köln, Rheinufer", koord="50.9413° N · 6.9583° O")

HOODIE = ("M222 118 C250 104 268 96 290 92 L390 92 C412 96 430 104 458 118 C505 135 535 148 548 180 "
          "C575 265 600 400 622 520 L548 540 C530 465 512 395 494 330 C492 430 494 540 498 640 "
          "C430 662 250 662 182 640 C186 540 188 430 186 330 C168 395 150 465 132 540 L58 520 "
          "C80 400 105 265 132 180 C145 148 175 135 222 118 Z")
SHIRT = ("M250 100 C290 135 390 135 430 100 L540 140 L610 260 L530 305 L495 255 C492 380 494 520 498 640 "
         "C400 655 280 655 182 640 C186 520 188 380 185 255 L150 305 L70 260 L140 140 Z")


def b64(bild):
    p = io.BytesIO()
    bild.save(p, "PNG")
    return "data:image/png;base64," + base64.b64encode(p.getvalue()).decode()


def teil(art, farbe, mot, nr):
    farbe = "#%02x%02x%02x" % farbe
    druck = M.druck(900, M.CREME, **mot)
    form = HOODIE if art == "hoodie" else SHIRT
    i = f"k{nr}"
    extra = ""
    if art == "hoodie":
        extra = f'''
<path d="M262 104 C236 40 290 14 340 14 C390 14 444 40 418 104 C396 152 366 172 340 172 C314 172 284 152 262 104Z" fill="{farbe}" stroke="#000" stroke-opacity=".18"/>
<path d="M280 100 C268 55 300 38 340 38 C380 38 412 55 400 100 C385 130 362 148 340 148 C318 148 295 130 280 100Z" fill="#000" opacity=".38"/>
<g stroke="#efe6d8" stroke-width="5" fill="none" stroke-linecap="round"><path d="M314 152 C310 185 312 205 308 240"/><path d="M366 152 C372 180 368 210 374 236"/></g>
<path d="M240 486 L440 486 L474 590 C390 602 290 602 206 590 Z" fill="#fff" fill-opacity=".03" stroke="#000" stroke-opacity=".25" stroke-width="2.5"/>
<path d="M183 612 C260 630 420 630 497 612 L498 640 C430 662 250 662 182 640Z" fill="#000" opacity=".16"/>
<path d="M62 497 L136 517 L132 540 L58 520ZM618 497 L544 517 L548 540 L622 520Z" fill="#000" opacity=".18"/>'''
    else:
        extra = '<path d="M250 100 C290 135 390 135 430 100" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="12"/>'
    return f'''<svg viewBox="40 0 600 690" xmlns="http://www.w3.org/2000/svg">
<defs><clipPath id="{i}c"><path d="{form}"/></clipPath>
<linearGradient id="{i}g" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity=".22"/><stop offset=".3" stop-color="#000" stop-opacity="0"/>
<stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset=".72" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></linearGradient>
<filter id="{i}n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="3"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 .55 0"/></filter>
<filter id="{i}w"><feGaussianBlur stdDeviation="7"/></filter></defs>
<path d="{form}" fill="{farbe}"/>
<g clip-path="url(#{i}c)"><rect x="0" y="0" width="680" height="690" fill="url(#{i}g)"/>
<g fill="none" stroke="#000" stroke-opacity=".28" stroke-width="12" filter="url(#{i}w)"><path d="M188 190 C192 260 186 300 186 345"/><path d="M492 190 C488 260 494 300 494 345"/>
<path d="M200 600 C240 570 250 530 245 500"/><path d="M470 420 C455 470 465 540 490 590"/><path d="M95 420 C120 430 135 450 148 470"/><path d="M585 420 C560 430 545 450 532 470"/></g></g>
{extra}
<image href="{b64(druck)}" x="262" y="{232 if art == "hoodie" else 215}" width="156" height="187.2"/>
<g clip-path="url(#{i}c)" style="mix-blend-mode:overlay"><rect x="0" y="0" width="680" height="690" filter="url(#{i}n)"/></g>
</svg>'''


BILDER = {
    "partner-hoodies": [("hoodie", M.WEIN, PAAR), ("hoodie", M.DUNKEL, PAAR)],
    "haustier-hoodie": [("hoodie", M.WEIN, dict(tier="Balu"))],
    "ort-hoodie": [("hoodie", M.DUNKEL, PAAR)],
    "partner-shirts": [("shirt", M.WEIN, PAAR), ("shirt", M.DUNKEL, PAAR)],
    "haustier-shirt": [("shirt", M.DUNKEL, dict(tier="Mila"))],
}
nr, seiten = 0, []
tmp = Path(tempfile.mkdtemp())
for name, teile in BILDER.items():
    svgs = ""
    for t in teile:
        nr += 1
        svgs += teil(*t, nr)
    breite = "49%" if len(teile) > 1 else "78%"
    (tmp / f"{name}.html").write_text(f'''<meta charset="utf-8"><style>body{{margin:0;width:1600px;height:1600px;display:flex;align-items:center;justify-content:center;gap:1%;
background:radial-gradient(circle at 50% 35%,#f6f0e7,#e7ddce)}}svg{{width:{breite};filter:drop-shadow(0 30px 34px rgba(50,35,25,.28))}}</style>{svgs}''')
    seiten.append([str(tmp / f"{name}.html"), str(ZIEL / f"{name}.jpg")])
subprocess.run(["node", "-e", """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:1600}});
for(const [q,z] of JSON.parse(process.argv[1])){await p.goto('file://'+q);await p.waitForTimeout(500);await p.screenshot({path:z,type:'jpeg',quality:90})}await b.close()})()""",
                json.dumps(seiten)], check=True)
