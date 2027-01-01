"""Bausteine, die sich am echten iPhone orientieren (1080 px breit = 440 pt, also 2,45 px je Punkt):
TikTok-Textkasten, Statusleiste, Sperrbildschirm-Mitteilung, Anrufbildschirm, Tastatur, Notizen."""
import functools
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import chatui as U

B, H = 1080, 1920
UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui")
WEISS = (255, 255, 255)


@functools.lru_cache(None)
def tt(gr, fett=700):
    """TikToks eigene Schrift."""
    font = ImageFont.truetype(os.path.join(UI, "TikTokSans.ttf"), gr)
    font.set_variation_by_axes([36, 100, fett, 0])
    return font


@functools.lru_cache(None)
def symbol(name, gr, farbe=WEISS):
    a = Image.open(os.path.join(UI, name + ".png")).convert("RGBA").resize((gr, gr), Image.LANCZOS).getchannel("A")
    e = Image.new("RGBA", (gr, gr), farbe + (0,))
    e.putalpha(a)
    return e


def setze(b, name, x, y, gr, farbe=WEISS):
    e = symbol(name, gr, farbe)
    b.paste(e, (int(x - gr / 2), int(y - gr / 2)), e)


@functools.lru_cache(None)
def kasten(text, gr):
    """Textkasten wie im TikTok-Editor: eine zusammenhaengende weisse Flaeche, jede Ecke rund,
    auch die inneren zwischen unterschiedlich langen Zeilen."""
    zeilen = text.split("\n")
    while max(U.laenge(z, tt(gr)) for z in zeilen) > 900:
        gr -= 2
    font = tt(gr)
    r = gr * .34
    zh, rand = int(gr * 1.34), int(gr * .42)
    breiten = [U.laenge(z, font) + 2 * rand for z in zeilen]
    for _ in zeilen:  # fast gleich lange Zeilen buendig machen, sonst entstehen Zacken
        for i in range(len(breiten) - 1):
            if abs(breiten[i] - breiten[i + 1]) < 4 * r:
                breiten[i] = breiten[i + 1] = max(breiten[i], breiten[i + 1])
    oben = int(gr * .14)
    hoehe = zh * len(zeilen) + 2 * oben
    m = 3
    maske = Image.new("L", (B * m, (hoehe + 40) * m))
    d = ImageDraw.Draw(maske)
    for i, w in enumerate(breiten):
        y0 = 20 + oben + i * zh - (oben if i == 0 else 1)
        y1 = 20 + oben + (i + 1) * zh + (oben if i == len(zeilen) - 1 else 1)
        d.rectangle([(B - w) / 2 * m, y0 * m, (B + w) / 2 * m, y1 * m], fill=255)
    maske = maske.filter(ImageFilter.GaussianBlur(r * m * .5)).point(lambda v: 255 if v > 127 else 0)
    maske = maske.resize((B, hoehe + 40), Image.LANCZOS)
    e = Image.new("RGBA", maske.size, WEISS + (0,))
    e.putalpha(maske)
    for i, z in enumerate(zeilen):
        U.schreibe(e, (B - U.laenge(z, font)) / 2, 20 + oben + i * zh + zh / 2, z, font, (0, 0, 0))
    return e


def statusleiste(b, uhr, farbe=WEISS, akku=59):
    d = ImageDraw.Draw(b)
    y = 74
    d.text((178, y), uhr, font=U.f(46, "SemiBold"), fill=farbe, anchor="mm")
    for i, h in enumerate((13, 19, 25, 31)):  # Empfang
        d.rounded_rectangle([768 + i * 14, y + 16 - h, 777 + i * 14, y + 16], 3, fill=farbe)
    for ra, ri in ((38, 28), (23, 13), (9, 0)):  # WLAN als Faecher
        d.pieslice([862 - ra, y + 17 - ra, 862 + ra, y + 17 + ra], 227, 313, fill=farbe)
        if ri:
            under = b.getpixel((862, y + 17 - (ri + ra) // 2 - 7))
            d.pieslice([862 - ri - 3, y + 17 - ri - 3, 862 + ri + 3, y + 17 + ri + 3], 225, 315, fill=under)
    d.rounded_rectangle([906, y - 18, 972, y + 18], 11, fill=farbe)
    d.pieslice([966, y - 8, 980, y + 8], 270, 90, fill=farbe)
    dunkel = (0, 0, 0) if sum(farbe) > 380 else WEISS
    d.text((939, y), str(akku), font=U.f(28, "Bold"), fill=dunkel, anchor="mm")


def glas(b, box, radius, ton=(255, 255, 255), staerke=.22):
    """Milchglas: der Hintergrund darunter weichgezeichnet und aufgehellt."""
    box = [int(v) for v in box]
    a = b.crop(box).filter(ImageFilter.GaussianBlur(30))
    a = Image.blend(a, Image.new("RGB", a.size, ton), staerke)
    m = 3
    maske = Image.new("L", (a.width * m, a.height * m))
    ImageDraw.Draw(maske).rounded_rectangle([0, 0, a.width * m - 1, a.height * m - 1], radius * m, fill=255)
    b.paste(a, (box[0], box[1]), maske.resize(a.size, Image.LANCZOS))


@functools.lru_cache(None)
def app_nachrichten(gr=94):
    m = 4
    g = gr * m
    e = Image.new("RGB", (1, g))
    for y in range(g):
        v = y / g
        e.putpixel((0, y), (int(95 - 83 * v), int(247 - 60 * v), int(119 - 85 * v)))
    e = e.resize((g, g)).convert("RGBA")
    d = ImageDraw.Draw(e)
    d.ellipse([g * .18, g * .21, g * .82, g * .72], fill=WEISS)
    d.polygon([(g * .27, g * .62), (g * .22, g * .80), (g * .43, g * .70)], fill=WEISS)
    maske = Image.new("L", (g, g))
    ImageDraw.Draw(maske).rounded_rectangle([0, 0, g - 1, g - 1], g * .23, fill=255)
    e.putalpha(maske)
    return e.resize((gr, gr), Image.LANCZOS)


def mitteilung(b, y, wer, text, wann="jetzt"):
    glas(b, [22, y, 1058, y + 158], 58, (200, 200, 205), .26)
    i = app_nachrichten()
    b.paste(i, (52, int(y + 32)), i)
    d = ImageDraw.Draw(b)
    U.schreibe(b, 172, y + 55, wer, U.f(37, "SemiBold"), WEISS)
    U.schreibe(b, 172, y + 105, text, U.f(37), WEISS)
    d.text((1026, y + 55), wann, font=U.f(31), fill=(215, 215, 220), anchor="rm")


def unten_sperre(b):
    for x, name in ((150, "lampe"), (930, "kamera")):
        glas(b, [x - 62, 1728, x + 62, 1852], 62, (120, 120, 125), .35)
        setze(b, name, x, 1790, 58)
    ImageDraw.Draw(b).rounded_rectangle([366, 1892, 714, 1904], 6, fill=WEISS)


def rundknopf(b, x, y, r, name, text, farbe=None, symbol_farbe=WEISS):
    if farbe:
        m = 3
        k = Image.new("RGBA", (int(2 * r) * m, int(2 * r) * m))
        ImageDraw.Draw(k).ellipse([0, 0, k.width - 1, k.height - 1], fill=farbe + (255,))
        k = k.resize((int(2 * r), int(2 * r)), Image.LANCZOS)
        b.paste(k, (int(x - r), int(y - r)), k)
    else:
        glas(b, [x - r, y - r, x + r, y + r], int(r), WEISS, .16)
    setze(b, name, x, y, int(r * 1.05), symbol_farbe)
    if text:
        ImageDraw.Draw(b).text((x, y + r + 38), text, font=U.f(33), fill=WEISS, anchor="mm")


def tastatur(b, oben, getippt_zeichen=""):
    """Helle deutsche iPhone-Tastatur; oben = Oberkante, reicht bis zum Bildrand."""
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, oben, B, H + 60], 52, fill=(209, 212, 218))
    an = getippt_zeichen.lower()

    def taste(x0, y0, x1, hell=True, aktiv=False):
        d.rounded_rectangle([x0, y0 + 3, x1, y0 + 106], 16, fill=(150, 153, 160))
        d.rounded_rectangle([x0, y0, x1, y0 + 103], 16,
                            fill=(190, 193, 200) if aktiv else (255, 255, 255) if hell else (178, 183, 193))

    schwarz = (0, 0, 0)
    y = oben + 30
    for reihe, (zeichen, x0, breit, schritt) in enumerate((("qwertzuiopü", 8, 83, 97.3),
                                                           ("asdfghjklöä", 8, 83, 97.3),
                                                           ("yxcvbnm", 160, 92, 109.3))):
        for i, z in enumerate(zeichen):
            x = x0 + i * schritt
            taste(x, y + reihe * 134, x + breit, aktiv=z == an)
            d.text((x + breit / 2, y + reihe * 134 + 48), z, font=U.f(56), fill=schwarz, anchor="mm")
    yy = y + 268
    taste(8, yy, 132, hell=False)  # Umschalten
    d.line([(70, yy + 28), (43, yy + 56), (57, yy + 56), (57, yy + 75), (83, yy + 75), (83, yy + 56),
            (97, yy + 56), (70, yy + 28)], fill=schwarz, width=5, joint="curve")
    taste(940, yy, 1072, hell=False)  # Loeschen
    d.line([(964, yy + 52), (988, yy + 30), (1046, yy + 30), (1046, yy + 74), (988, yy + 74), (964, yy + 52)],
           fill=schwarz, width=5, joint="curve")
    d.line([(1000, yy + 40), (1024, yy + 64)], fill=schwarz, width=5)
    d.line([(1024, yy + 40), (1000, yy + 64)], fill=schwarz, width=5)
    yy = y + 402
    taste(8, yy, 140, hell=False)
    d.text((74, yy + 51), "123", font=U.f(43), fill=schwarz, anchor="mm")
    taste(155, yy, 270, hell=False)
    setze(b, "emoji", 212, yy + 52, 58, schwarz)
    taste(285, yy, 812, aktiv=an == " ")
    d.text((548, yy + 51), "Leerzeichen", font=U.f(41), fill=schwarz, anchor="mm")
    taste(827, yy, 1072, hell=False)
    d.text((949, yy + 51), "Return", font=U.f(41), fill=schwarz, anchor="mm")
    for zeichen, x0, schritt, zeile in (("qwertzuiopü", 8, 97.3, 0), ("asdfghjklöä", 8, 97.3, 1), ("yxcvbnm", 160, 109.3, 2)):
        if an and an in zeichen:  # Buchstabe ploppt wie am iPhone nach oben auf
            breit = 92 if zeile == 2 else 83
            x, ky = x0 + zeichen.index(an) * schritt, y + zeile * 134
            l = min(max(x - 28, 6), B - 6 - breit - 56)
            d.rounded_rectangle([l, ky - 140, l + breit + 56, ky - 6], 26, fill=WEISS, outline=(190, 193, 200), width=2)
            d.polygon([(l, ky - 40), (x, ky + 6), (x + breit, ky + 6), (l + breit + 56, ky - 40)], fill=WEISS)
            d.rounded_rectangle([x, ky - 20, x + breit, ky + 103], 16, fill=WEISS)
            d.text((l + (breit + 56) / 2, ky - 72), an, font=U.f(92), fill=schwarz, anchor="mm")
    setze(b, "globus", 95, yy + 190, 68, (60, 60, 67))
    setze(b, "diktat", 985, yy + 190, 72, (60, 60, 67))
    d.rounded_rectangle([366, H - 26, 714, H - 14], 6, fill=schwarz)
