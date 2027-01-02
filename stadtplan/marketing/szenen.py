"""Raumszenen im Handyfoto-Stil: findet das leere Blatt im Rahmen, setzt das Poster perspektivisch hinein
und bewegt das Bild leicht wie eine Handyaufnahme. Fotos liegen in medien/szenen/ (wand-*.jpg, hand-*.jpg)."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ORDNER = Path(__file__).resolve().parent / "medien" / "szenen"
B, H = 1080, 1920
# ein Punkt auf dem leeren Blatt je Foto (x, y)
PUNKT = {"hand-1": (540, 975), "hand-2": (510, 900), "hand-3": (528, 1020), "hand-4": (540, 900),
         "hand-5": (540, 960), "wand-1": (540, 510), "wand-2": (411, 780), "wand-4": (540, 660),
         "wand-5": (570, 705), "wand-6": (540, 1170), "wand-7": (540, 750)}
NAMEN = ["Lena & Tim", "Familie Yilmaz", "Sara & Paul", "Mia, Ben & Noah", "Julia & Deniz", "Familie Becker",
         "Anna & Jonas", "Familie Nguyen", "Laura & Felix", "Oma Ingrid & Opa Karl", "Familie Schmidt",
         "Marie & Luca", "Familie Kaya", "Nina & Max", "Familie Hoffmann", "Elif & David", "WG Sonnenschein",
         "Familie Wagner", "Sophie & Leon", "Familie Novak", "Hanna & Emil", "Familie Weber", "Clara & Ole",
         "Familie Rossi", "Kim & Alex", "Familie Schulz", "Ella & Finn", "Familie Kowalski", "Pia & Moritz",
         "Familie Fischer", "Leyla & Jan", "Familie Braun", "Theo, Ida & Frieda", "Familie Petrov",
         "Lisa & Tom", "Familie Richter", "Amira & Yusuf", "Familie Wolf", "Carla & Ben", "Familie Lange"]
# Ueberschriften auf dem Poster
TITEL = ["Zuhause", "Daheim", "Unser Nest", "Lieblingsort", "Unser Anfang", "Hier fing alles an", "Unsere Stadt",
         "Heimat", "Unser Kiez", "Angekommen", "Wir zwei", "Hier wohnt das Glück", "Unsere erste Wohnung",
         "Mein Viertel", "Unser Happy Place", "Schlüsselmoment"]
# Videotexte: (ueber dem Poster an der Wand, Schlusszeile)
ZEILEN = [("Deine Straße an der Wand", "Dein Zuhause als Poster"), ("Euer erster gemeinsamer Ort", "Eure Straße als Poster"),
          ("Frisch eingezogen?", "Das Geschenk zum Einzug"), ("Kein Gutschein. Versprochen.", "Ein Geschenk mit Adresse"),
          ("Da, wo alles anfing", "Euer Ort an der Wand"), ("Für Mama und Papa", "Ihre Straße als Poster"),
          ("Dein Kiez, dein Bild", "Deine Stadt als Poster"), ("Neue Adresse, neues Bild", "Zum Einzug verschenken"),
          ("Wo wohnt dein Herz?", "Als Poster für die Wand"), ("Besser als die nächste Vase", "Verschenk ihre Straße")]


def ecken(maske):
    y, x = np.nonzero(maske)
    s, d = x + y, x - y
    return [(x[i], y[i]) for i in (s.argmin(), d.argmax(), s.argmax(), d.argmin())]


def blatt_finden(a, punkt):
    """Maske des weissen Blatts: zusammenhaengende helle, nicht hautfarbene Flaeche um den Punkt."""
    hell = (a.mean(axis=2) > 66) & (a[..., 0] - a[..., 2] < 44)
    hell = ndimage.binary_opening(hell, iterations=2)
    marken, _ = ndimage.label(hell)
    nummer = marken[punkt[1], punkt[0]]
    assert nummer, "kein Blatt am Punkt"
    maske = ndimage.binary_fill_holes(marken == nummer)
    assert .04 < maske.mean() < .45, f"Blatt nicht sauber getrennt ({maske.mean():.2f})"
    return maske


def koeff(ziel, quelle):
    a = []
    for (x, y), (u, v) in zip(ziel, quelle):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(a, float), np.array(quelle, float).ravel())


def setzen(name, poster):
    foto = np.array(Image.open(ORDNER / f"{name}.jpg").convert("RGB")).astype(np.float32)
    maske = blatt_finden(foto, PUNKT[name])
    q = ecken(maske)
    tl, tr, br, bl = (np.array(p, float) for p in q)
    w = int(1.5 * (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)))
    h = int(1.5 * (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)))
    p = Image.open(poster).convert("RGB")
    blatt = Image.new("RGB", (w, h), p.getpixel((4, 4)))
    f = min(w / p.width, h / p.height)
    klein = p.resize((round(p.width * f), round(p.height * f)), Image.LANCZOS)
    blatt.paste(klein, ((w - klein.width) // 2, (h - klein.height) // 2))
    # doppelt so gross entzerren und verkleinern, damit Kanten und feine Strassen glatt bleiben
    c = koeff([(x * 2, y * 2) for x, y in q], [(0, 0), (w, 0), (w, h), (0, h)])
    warp = np.array(blatt.transform((B * 2, H * 2), Image.PERSPECTIVE, c, Image.BICUBIC, fillcolor=p.getpixel((4, 4)))
                    .resize((B, H), Image.LANCZOS)).astype(np.float32)
    rand = Image.fromarray((ndimage.binary_dilation(maske, iterations=1) * 255).astype(np.uint8))
    m = np.array(rand.filter(ImageFilter.GaussianBlur(.9))).astype(np.float32)[..., None] / 255
    licht = np.clip(foto / np.percentile(foto[maske], 90, axis=0), 0, 1.05)
    return Image.fromarray((foto * (1 - m) + np.clip(warp * licht, 0, 255) * m).astype(np.uint8))


def bewegt(bild, saat, bilder=120):
    """Einzelbilder mit ruhigem Handwackeln, langsamem Naeherkommen und feinem Sensorrauschen."""
    r = np.random.default_rng(saat)
    phase = r.uniform(0, 6.28, 6)
    korn = [r.normal(0, 2.0, (H, B, 1)).astype(np.float32) for _ in range(5)]
    for i in range(bilder):
        t = i / 30
        dx = 7 * np.sin(1.7 * t + phase[0]) + 3 * np.sin(4.3 * t + phase[1])
        dy = 8 * np.sin(1.3 * t + phase[2]) + 3 * np.sin(5.1 * t + phase[3])
        dreh = .35 * np.sin(1.1 * t + phase[4])
        z = 1.045 + .012 * t
        k = bild.rotate(dreh, Image.BICUBIC, center=(B / 2, H / 2), translate=(dx, dy))
        k = k.transform((B, H), Image.AFFINE, (1 / z, 0, B / 2 * (1 - 1 / z), 0, 1 / z, H / 2 * (1 - 1 / z)),
                        Image.BICUBIC)
        yield Image.fromarray(np.clip(np.asarray(k, np.float32) + korn[i % 5], 0, 255).astype(np.uint8))


def waehlen(art, nummer):
    namen = sorted(n for n in PUNKT if n.startswith(art))
    return namen[nummer % len(namen)]  # 6 Waende und 5 Haende: 30 verschiedene Paare
