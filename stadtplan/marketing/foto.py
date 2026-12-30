"""Foto-Beitraege (1080x1350) fuer Instagram: fuenf Layouts im Wechsel.

Aufruf: python3 -I foto.py ZIELORDNER NUMMER...  -> foto-NNN.jpg und foto-NNN.json {"text","info"}
"""
import json
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import serie as S  # noqa: E402
import arten as A  # noqa: E402

B, H = 1080, 1350
GRUENDE = [A.CREME, A.SALBEI, A.BLAU, A.KORALLE, A.TANNE, A.SENF, A.FLIEDER, A.HIMMEL, A.BRAUN, A.NACHT]
KOEPFE = ["Wo alles angefangen hat", "Eure erste gemeinsame Adresse", "Das Geschenk mit Heimweh", "Ein Ort, ein Poster",
          "Für alle, die umgezogen sind", "Diese Straße kennt euch", "Zuhause zum Aufhängen"]
FRAGEN = ["Welche Straße wäre deine?", "Wem würdest du das schenken?", "Welche Farbe passt zu dir?",
          "Wo bist du aufgewachsen?", "Markier jemanden, der gerade umzieht."]


def motiv(nummer, tmp):
    c = A.Kontext(nummer, tmp, 400)
    layout = nummer % 5
    bg = GRUENDE[nummer % len(GRUENDE)]
    tinte = A.D if S.hell(bg) else A.W
    b = Image.new("RGB", (B, H), bg)
    if layout == 0:  # ein grosses Poster
        c.lege(b, 660, 540, 700)
    elif layout == 1:  # drei Farben
        for farbe, x, y, w in (("schwarz", 285, 720, 7), ("salbei", 795, 720, -7), ("weiss", 540, 700, 0)):
            S.karte(b, c.poster(farbe), 440, x, y, w)
    elif layout == 2:  # an der Wand ueber dem Sofa
        d = ImageDraw.Draw(b)
        c.lege(b, 560, 540, 620)
        sofa = A.TANNE if bg != A.TANNE else A.SENF
        A.box(d, 130, 1060, 950, 1170, fill=sofa, r=60)
        A.box(d, 90, 1100, 990, 1210, fill=sofa, r=50)
        for x in (160, 900):
            d.rectangle([x, 1205, x + 24, 1240], fill=A.BRAUN)
    elif layout == 3:  # Ausschnitt ganz nah
        gross = c.klein(1900)
        cx, cy = 950, 1100
        b.paste(gross.crop((cx - 450, cy - 460, cx + 450, cy + 460)), (90, 240))
    else:  # zwei nebeneinander
        S.karte(b, c.poster("weiss"), 480, 290, 700, 4)
        S.karte(b, c.poster("schwarz"), 480, 790, 740, -4)
    d = ImageDraw.Draw(b)
    A.txt(d, 540, 115, KOEPFE[nummer % len(KOEPFE)], 72, tinte, breit=960)
    A.txt(d, 540, 1285, f"Mit eurer Adresse · ab 24 € · mellivo.de", 40, tinte, fett=False, breit=960)
    text = (f"{KOEPFE[nummer % len(KOEPFE)]}. {FRAGEN[nummer % len(FRAGEN)]} 👇\n\nDein Zuhause als Poster: Link im Profil "
            f"(mellivo.de)\n\n#stadtplanposter #geschenkidee #wanddeko #zuhause #{S.stadt_tag(c.stadt)}")
    return b, text, f"foto {nummer}: {c.strasse}, {c.stadt}"


def main():
    ziel = Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    for n in map(int, sys.argv[2:]):
        with tempfile.TemporaryDirectory() as tmp:
            try:
                bild, text, info = motiv(n, tmp)
            except Exception as e:  # ein Ort ohne Daten soll die anderen nicht aufhalten
                print(f"FEHLER|foto-{n:03d}|{e}")
                continue
            bild.save(ziel / f"foto-{n:03d}.jpg", quality=92)
            (ziel / f"foto-{n:03d}.json").write_text(json.dumps({"text": text, "info": info}, ensure_ascii=False))
            print(f"OK|foto-{n:03d}|{info}")


if __name__ == "__main__":
    main()
