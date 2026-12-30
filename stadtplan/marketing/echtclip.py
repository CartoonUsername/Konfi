"""Videos mit echten Aufnahmen: freie Clips von mixkit.co (Mixkit Stock Video Free License, werblich nutzbar,
ohne Namensnennung) als Einstieg, danach das Poster. Die Menschen im Clip sind keine Kunden; nichts behaupten.

Aufruf: python3 -I echtclip.py ZIELORDNER clip:0 clip:1 ...
"""
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import serie as S  # noqa: E402
import arten as A  # noqa: E402
import musik_echt  # noqa: E402

B, H, FPS, DAUER, WECHSEL = S.B, S.H, S.FPS, S.DAUER, 6.6
ABLAGE = Path.home() / ".cache" / "mellivo-clips"
# Clip-Nummer, Thema, Bildmitte (Anteil der Breite) am Anfang und am Ende
CLIPS = [
    (144, "handy", .30, .34), (2305, "paar", .39, .66), (4858, "paar", .45, .50), (8753, "einzug", .55, .55),
    (40519, "paar", .53, .57), (4725, "geschenk", .40, .46), (2307, "einzug", .40, .46), (4949, "ruhe", .42, .50),
    (43270, "handy", .48, .52), (43247, "freunde", .42, .58), (2298, "einzug", .34, .40), 
    (42262, "paar", .50, .60), (31218, "einzug", .55, .55), (43474, "ruhe", .48, .52), (1711, "handy", .48, .55),
    (42130, "geschenk", .32, .40), (4905, "handy", .46, .56), (43248, "freunde", .36, .46),
    (236, "ruhe", .48, .52), (2302, "einzug", .36, .46), (10445, "handy", .55, .58), (41875, "freunde", .42, .54),
    (4548, "ruhe", .58, .70), (31155, "geschenk", .30, .40), (5254, "erinnerung", .36, .44), (52075, "einzug", .42, .58),
    (816, "ruhe", .48, .52), (223, "ruhe", .52, .58), 
    (4866, "ruhe", .55, .65), 
]
# je Thema: (Einstieg, zweiter Text)
TEXTE = {
    "geschenk": [("Das Geschenk, mit dem\nkeiner rechnet", "Kein Gutschein.\nKeine Socken."),
                 ("Zum Einzug\nnur Blumen?", "Schenk was,\ndas bleibt"),
                 ("Wenn das Paket\nnicht für dich ist", "Aber du genau weißt,\nwie sie gucken werden"),
                 ("Was schenkt man Leuten,\ndie alles haben?", "Etwas, das es\nnur einmal gibt")],
    "einzug": [("Neue Wohnung,\nnoch alles kahl?", "Fang mit dem an,\nwas euch gehört"),
               ("Streichen, schleppen,\nstreiten, lachen", "Diese Adresse\nhabt ihr euch verdient"),
               ("Tag 1 in der\nneuen Wohnung", "An die Wand kommt\nzuerst die Adresse"),
               ("Umzug geschafft.\nUnd jetzt?", "Jetzt darf es\nnach euch aussehen")],
    "paar": [("Unsere erste Wohnung.\nWeißt du noch?", "Die Adresse\nvergisst man nie"),
             ("Jahrestag\nund keine Idee?", "Da, wo alles\nangefangen hat"),
             ("Zusammengezogen.\nUnd jetzt?", "Ein Bild, das nur\nzu euch passt"),
             ("Wo habt ihr euch\nkennengelernt?", "Häng es auf")],
    "handy": [("„Was wünschst du dir?“\n„Nix.“", "Dann schenk was,\nwomit keiner rechnet"),
              ("POV: Ihr sucht seit\n2 Stunden ein Geschenk", "Dabei liegt es\nso nah"),
              ("Schick mir mal\ndeine alte Adresse", "Frag nicht, warum"),
              ("Schon wieder ein\nGeburtstag vergessen?", "Diesmal wird es\nwirklich gut")],
    "freunde": [("Die erste WG\nvergisst keiner", "Schenk euch\ndie Adresse"),
                ("Deine beste Freundin\nzieht weg?", "Gib ihr die alte\nStraße mit"),
                ("„Weißt du noch,\nunsere alte Straße?“", "Jetzt hängt sie\nbei mir"),
                ("Wer aus der Gruppe\nzieht als Nächstes um?", "Schick es\nder Person")],
    "ruhe": [("Endlich\nzu Hause", "Und so sieht\nman es auch"),
             ("Sonntagmorgen.\nNirgendwo sonst.", "Dein Ort\nan deiner Wand"),
             ("Wo fühlst du dich\nwirklich daheim?", "Genau diese\nStraße"),
             ("Kleine Wohnung,\ngroßes Gefühl", "Ein Poster,\ndas nach dir aussieht")],
    "erinnerung": [("Manche Orte\nbleiben für immer", "Auch wenn man\nlängst weg ist"),
                   ("Elternhaus.\nJeder Winkel.", "Zum Aufhängen"),
                   ("Für Mama und Papa:\ndort, wo ich groß wurde", "Das rührt\nanders"),
                   ("Alte Fotos angeschaut\nund Heimweh bekommen?", "Hol dir die\nStraße zurück")],
}


def holen(nr):
    ABLAGE.mkdir(parents=True, exist_ok=True)
    ziel = ABLAGE / f"{nr}.mp4"
    if not ziel.exists():
        for guete in (2160, 1080):
            try:
                anfrage = urllib.request.Request(f"https://assets.mixkit.co/videos/{nr}/{nr}-{guete}.mp4",
                                                 headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(anfrage, timeout=180) as r, open(f"{ziel}.teil", "wb") as f:
                    shutil.copyfileobj(r, f)
                Path(f"{ziel}.teil").rename(ziel)
                break
            except OSError:
                if guete == 1080:
                    raise
    return ziel


def schreiben(b, text, y, gr):
    """Weisse Serifenschrift mit weichem Schatten, ohne harten Rand."""
    d = ImageDraw.Draw(b)
    zeilen = text.split("\n")
    g = int(gr * 1.2)
    while max(d.textlength(z, font=S.serif(g)) for z in zeilen) > 940:
        g -= 2
    orte = [(B / 2, y + i * g * 1.16) for i in range(len(zeilen))]
    schatten = Image.new("L", b.size, 0)
    s = ImageDraw.Draw(schatten)
    for ort, z in zip(orte, zeilen):
        s.text(ort, z, font=S.serif(g), fill=255, anchor="mm", stroke_width=10, stroke_fill=255)
    schatten = schatten.filter(ImageFilter.GaussianBlur(22)).point(lambda v: v * 165 // 255)
    b.paste((0, 0, 0), (0, 0), schatten)
    for ort, z in zip(orte, zeilen):
        d.text(ort, z, font=S.serif(g), fill=(255, 253, 248), anchor="mm")


def video(auftrag, ziel):
    nummer = int(auftrag.split(":")[1])
    nr, thema, x0, x1 = CLIPS[nummer % len(CLIPS)]
    paare = TEXTE[thema]
    erster, zweiter = paare[(nummer + nummer // len(CLIPS)) % len(paare)]
    start = 1.0
    quelle = holen(nr)
    with tempfile.TemporaryDirectory() as tmp:
        c = A.Kontext(nummer, tmp, 600)
        poster = c.poster()
        lied = musik_echt.musik(f"{tmp}/m.wav", nummer * 53 + 7, DAUER, ())
        x = f"min(max(({x0}+({x1}-{x0})*min(t/{WECHSEL},1))*iw-540,0),iw-1080)"
        ein = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(quelle), "-t", str(WECHSEL), "-an", "-vf",
             f"fps={FPS},scale=-2:{H}:flags=lanczos,crop={B}:{H}:x='{x}':y=0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE)
        roh = f"{tmp}/v.mp4"
        aus = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}", "-r", str(FPS),
             "-i", "-", "-i", f"{tmp}/m.wav", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", "20M", "-bufsize", "40M",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-shortest",
             "-movflags", "+faststart", roh], stdin=subprocess.PIPE)
        zeile = S.link_zeile()
        hinten = bild = None
        for i in range(int(DAUER * FPS)):
            t = i / FPS
            daten = ein.stdout.read(B * H * 3) if t < WECHSEL else b""
            if len(daten) == B * H * 3:
                bild = Image.frombytes("RGB", (B, H), daten)
            if t < WECHSEL:
                b = bild.copy()
                schreiben(b, erster if t < 3.6 else zweiter, 400, 70)
            else:  # das letzte Bild weich und dunkel, davor das Poster
                if hinten is None:
                    hinten = ImageEnhance.Brightness(bild.filter(ImageFilter.GaussianBlur(28))).enhance(.45)
                b = hinten.copy()
                s = t - WECHSEL
                S.karte(b, poster, int(640 + 14 * s), B / 2, 850)
                schreiben(b, "Eure Straße als Poster", 310, 68)
                if s > .5:
                    schreiben(b, "ab 24 € · Versand gratis", 1400, 56)
            b.paste(zeile, ((B - zeile.width) // 2, 1512), zeile)
            aus.stdin.write(b.tobytes())
        ein.stdout.close()
        ein.wait()
        aus.stdin.close()
        if aus.wait():
            raise RuntimeError("ffmpeg ist gescheitert")
        maengel, laut = S.pruefen(roh)
        if maengel:
            print(f"FEHLER {auftrag}: {'; '.join(maengel)}")
            return
        name = f"clip-{nummer:03d}"
        shutil.move(roh, ziel / f"{name}.mp4")
        kopf = " ".join(erster.split())
        text = (f"{kopf} 👇 Dein Zuhause als Poster mit eurer Adresse.\n\n#stadtplanposter #geschenkidee #zuhause "
                f"#{S.stadt_tag(c.stadt)}\n\nLink im Profil: mellivo.de\n" + musik_echt.nachweis(lied))
        (ziel / f"{name}.json").write_text(json.dumps({"text": text, "info": f"clip {nr}: {c.stadt}"}, ensure_ascii=False))
        print(f"OK|{name}|clip {nr}|{laut} LUFS", flush=True)


if __name__ == "__main__":
    ordner = Path(sys.argv[1])
    ordner.mkdir(parents=True, exist_ok=True)
    for auftrag in sys.argv[2:]:
        try:
            video(auftrag, ordner)
        except Exception as e:
            print(f"FEHLER {auftrag}: {e}", flush=True)
