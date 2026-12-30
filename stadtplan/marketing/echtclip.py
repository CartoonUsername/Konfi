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
# Clip-Nummer, Startsekunde, Bildmitte (Anteil der Breite) am Anfang und am Ende, erster Text, zweiter Text
CLIPS = [
    (144, 2.0, .30, .34, "„Was wünschst du dir?“\n„Nix.“", "Dann schenk was,\nwomit keiner rechnet"),
    (2305, 1.0, .39, .66, "Unsere erste Wohnung.\nWeißt du noch?", "Die Adresse\nvergisst man nie"),
    (4858, 1.0, .45, .50, "POV: Ihr sucht seit\n2 Stunden ein Geschenk", "Dabei liegt es\nso nah"),
    (8753, 1.0, .55, .55, "Neue Wohnung,\nnoch alles kahl?", "Fang mit dem an,\nwas euch gehört"),
    (40519, 1.0, .53, .57, "Zusammengezogen.\nUnd jetzt?", "Ein Bild, das nur\nzu euch passt"),
]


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
    """Weisse Schrift mit dunklem Rand, wie in der App getippt."""
    d = ImageDraw.Draw(b)
    for i, zeile in enumerate(text.split("\n")):
        g = gr
        while d.textlength(zeile, font=S.schrift(g)) > 940:
            g -= 2
        d.text((B / 2, y + i * gr * 1.28), zeile, font=S.schrift(g), fill="white", anchor="mm", stroke_width=5,
               stroke_fill=(0, 0, 0))


def video(auftrag, ziel):
    nummer = int(auftrag.split(":")[1])
    nr, start, x0, x1, erster, zweiter = CLIPS[nummer % len(CLIPS)]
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
