"""Chat-Ansichten wie auf dem Handy: drei Messenger-Stile mit Statusleiste, Kopf, Eingabefeld und
Tastatur (ohne Logos oder App-Namen)."""
import functools

from PIL import Image, ImageDraw, ImageFont

B, H = 1080, 1920
OBEN, UNTEN = 340, 1215          # sichtbarer Verlauf
FELD = 1225                      # Eingabezeile
TASTEN = 1360                    # Tastatur
EMOJI = "😬😢🎉🥹😳🥺❤😂🤫📷🥲😍✋📸👀🙄✔👇"


@functools.lru_cache(None)
def f(gr, art="Regular"):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{art}.otf", gr)


@functools.lru_cache(None)
def emoji(z, gr):
    e = Image.new("RGBA", (140, 130))
    ImageDraw.Draw(e).text((0, 0), z, font=ImageFont.truetype(
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109), embedded_color=True)
    return e.crop(e.getbbox()).resize((gr, gr), Image.LANCZOS)


def laenge(s, font):
    return sum(font.size * 1.15 if z in EMOJI else font.getlength(z) for z in s.replace("\ufe0f", ""))


def schreibe(b, x, y, s, font, farbe):
    """Text mit Farb-Emoji; x = links, y = Zeilenmitte."""
    d = ImageDraw.Draw(b)
    teil = ""
    for z in s.replace("\ufe0f", "") + "\0":
        if z in EMOJI or z == "\0":
            d.text((x, y), teil, font=font, fill=farbe, anchor="lm")
            x += font.getlength(teil)
            teil = ""
            if z != "\0":
                e = emoji(z, int(font.size))
                b.paste(e, (int(x + 3), int(y - font.size / 2)), e)
                x += font.size * 1.15
        else:
            teil += z


def umbrechen(s, font, breite):
    zeilen = [""]
    for w in s.split(" "):
        probe = (zeilen[-1] + " " + w).strip()
        if laenge(probe, font) > breite and zeilen[-1]:
            zeilen.append(w)
        else:
            zeilen[-1] = probe
    return zeilen


STILE = {
    "gruen": dict(grund=(239, 234, 226), kopf=(246, 246, 246), schrift=(17, 27, 33), leise=(102, 119, 129),
                  ich=(217, 253, 211), du=(255, 255, 255), ich_text=(17, 27, 33), feld=(255, 255, 255),
                  akzent=(0, 122, 255), taste=(255, 255, 255), tastengrund=(209, 211, 217)),
    "gruen_dunkel": dict(grund=(11, 20, 26), kopf=(31, 44, 52), schrift=(233, 237, 239), leise=(134, 150, 160),
                         ich=(0, 92, 75), du=(32, 44, 51), ich_text=(233, 237, 239), feld=(42, 57, 66),
                         akzent=(83, 189, 235), taste=(92, 92, 96), tastengrund=(34, 34, 36)),
    "insta": dict(grund=(0, 0, 0), kopf=(0, 0, 0), schrift=(245, 245, 245), leise=(142, 142, 147),
                  ich=(120, 60, 240), du=(38, 38, 40), ich_text=(255, 255, 255), feld=(28, 28, 30),
                  akzent=(0, 149, 246), taste=(92, 92, 96), tastengrund=(34, 34, 36)),
    "snap": dict(grund=(255, 255, 255), kopf=(255, 255, 255), schrift=(22, 22, 24), leise=(140, 143, 150),
                 ich=(242, 60, 87), du=(14, 173, 255), ich_text=(22, 22, 24), feld=(240, 241, 242),
                 akzent=(14, 173, 255), taste=(255, 255, 255), tastengrund=(209, 211, 217)),
}


def statusleiste(b, s, uhr):
    d = ImageDraw.Draw(b)
    c = s["schrift"]
    d.text((90, 52), uhr, font=f(38, "SemiBold"), fill=c, anchor="lm")
    for i in range(4):  # Empfang
        d.rounded_rectangle([830 + i * 15, 62 - 8 - i * 6, 840 + i * 15, 64], 2, fill=c)
    for r in (26, 17, 8):  # WLAN
        d.arc([920 - r, 62 - r, 920 + r, 62 + r], 225, 315, fill=c, width=6)
    d.rounded_rectangle([955, 38, 1025, 68], 8, outline=c, width=3)
    d.rounded_rectangle([960, 43, 1005, 63], 4, fill=c)
    d.rectangle([1028, 47, 1033, 59], fill=c)


def kopf(b, s, stil, wer, tippt, farbe_rund):
    d = ImageDraw.Draw(b)
    d.rectangle([0, 0, B, OBEN - 2], fill=s["kopf"])
    c, y = s["schrift"], 255
    pfeil = s["akzent"] if stil.startswith("gruen") else c
    d.line([(62, y - 24), (38, y), (62, y + 24)], fill=pfeil, width=7, joint="curve")
    d.ellipse([95, y - 52, 199, y + 52], fill=farbe_rund)
    d.text((147, y), wer[0], font=f(50, "SemiBold"), fill=(255, 255, 255), anchor="mm")
    unter = {"gruen": "schreibt …" if tippt else "online", "insta": "schreibt …" if tippt else "Aktiv jetzt",
             "snap": "tippt …" if tippt else ""}[stil.split("_")[0]]
    d.text((228, y - (20 if unter else 0)), wer, font=f(44, "SemiBold"), fill=c, anchor="lm")
    if unter:
        d.text((228, y + 30), unter, font=f(30), fill=s["leise"], anchor="lm")
    # Anruf und Video
    d.rounded_rectangle([850, y - 22, 908, y + 22], 9, outline=pfeil, width=5)
    d.polygon([(912, y - 6), (938, y - 22), (938, y + 22), (912, y + 6)], outline=pfeil, width=5)
    d.line([(984, y - 17), (990, y + 2), (1002, y + 15), (1019, y + 21)], fill=pfeil, width=6, joint="curve")  # Hoerer
    d.line([(980, y - 21), (991, y - 13)], fill=pfeil, width=13)
    d.line([(1013, y + 14), (1023, y + 23)], fill=pfeil, width=13)
    statusleiste(b, s, "21:14")
    d.line([(0, OBEN - 2), (B, OBEN - 2)], fill=tuple((a + b_) // 2 for a, b_ in zip(s["kopf"], s["leise"])), width=1)


def tastatur(b, s, stil, getippt, gedrueckt):
    d = ImageDraw.Draw(b)
    d.rectangle([0, FELD - 10, B, H], fill=s["kopf"])
    c, y = s["schrift"], FELD + 55
    links, rechts = 110, 900
    if stil == "snap":
        d.ellipse([28, y - 42, 112, y + 42], fill=s["feld"])
        d.rounded_rectangle([46, y - 18, 94, y + 22], 9, outline=c, width=5)
        d.ellipse([60, y - 8, 80, y + 12], outline=c, width=4)
        links = 135
    elif stil == "insta":
        d.rounded_rectangle([28, y - 52, 1052, y + 52], 52, fill=s["feld"])
        d.ellipse([42, y - 40, 122, y + 40], fill=s["akzent"])
        d.rounded_rectangle([60, y - 17, 104, y + 19], 9, outline=(255, 255, 255), width=5)
        d.ellipse([73, y - 8, 91, y + 10], outline=(255, 255, 255), width=4)
        links = 140
    else:
        d.line([(34, y), (78, y)], fill=s["akzent"], width=6)
        d.line([(56, y - 22), (56, y + 22)], fill=s["akzent"], width=6)
    if stil != "insta":
        d.rounded_rectangle([links, y - 46, rechts, y + 46], 46, fill=s["feld"])
    font = f(42)
    sicht = getippt
    while laenge(sicht, font) > rechts - links - 90:
        sicht = sicht[1:]
    if sicht:
        schreibe(b, links + 34, y, sicht, font, c)
        x = links + 38 + laenge(sicht, font)
        d.line([(x, y - 27), (x, y + 27)], fill=s["akzent"], width=4)
        if stil == "insta":
            d.text((1015, y), "Senden", font=f(40, "SemiBold"), fill=s["akzent"], anchor="rm")
        else:
            d.ellipse([948, y - 42, 1032, y + 42], fill=s["akzent"])
            d.polygon([(970, y + 4), (990, y - 24), (1010, y + 4), (996, y + 4), (996, y + 22), (984, y + 22),
                       (984, y + 4)], fill=(255, 255, 255))
    else:
        d.text((links + 34, y), {"insta": "Nachricht …", "snap": "Chat senden"}.get(stil, "Nachricht"),
               font=font, fill=s["leise"], anchor="lm")
        if stil != "insta":
            d.rounded_rectangle([974, y - 28, 1002, y + 8], 14, outline=s["akzent"], width=5)
            d.arc([962, y - 22, 1014, y + 26], 0, 180, fill=s["akzent"], width=5)
            d.line([(988, y + 26), (988, y + 38)], fill=s["akzent"], width=5)
    d.rectangle([0, TASTEN, B, H], fill=s["tastengrund"])
    letzte = gedrueckt.lower()
    ks = f(46)

    def taste(x, yy, breit, text, font=ks):
        an = text == letzte or (text == "Leerzeichen" and letzte == " ")
        d.rounded_rectangle([x, yy, x + breit, yy + 112], 14, fill=s["leise"] if an else s["taste"])
        d.text((x + breit / 2, yy + 54), text, font=font, fill=c, anchor="mm")

    for reihe, (zeichen, x0) in enumerate((("qwertzuiopü", 8), ("asdfghjklöä", 8), ("yxcvbnm", 158))):
        for i, z in enumerate(zeichen):
            taste(x0 + i * 97.4 + (i * 9 if reihe == 2 else 0), TASTEN + 16 + reihe * 132, 86, z)
    d.rounded_rectangle([8, TASTEN + 280, 130, TASTEN + 392], 14, fill=s["taste"])
    d.polygon([(69, TASTEN + 308), (99, TASTEN + 340), (39, TASTEN + 340)], outline=c, width=4)
    d.rounded_rectangle([950, TASTEN + 280, 1072, TASTEN + 392], 14, fill=s["taste"])
    d.text((1011, TASTEN + 334), "⌫", font=ks, fill=c, anchor="mm")
    taste(8, TASTEN + 412, 200, "123", f(38))
    taste(222, TASTEN + 412, 636, "Leerzeichen", f(38))
    taste(872, TASTEN + 412, 200, "Senden", f(38))
    d.rounded_rectangle([360, 1895, 720, 1907], 6, fill=c)


def blase(s, stil, ich, text, uhr):
    """Fertige Nachricht als Bild mit Alpha."""
    font = f(46)
    if stil == "snap":
        zeilen = umbrechen(text, font, 900)
        h = 46 + 62 * len(zeilen)
        e = Image.new("RGBA", (B, h))
        d = ImageDraw.Draw(e)
        farbe = s["ich"] if ich else s["du"]
        d.text((44, 16), "ICH" if ich else "DU_NAME", font=f(30, "Bold"), fill=farbe, anchor="lm")
        d.rounded_rectangle([44, 42, 52, h - 4], 4, fill=farbe)
        for i, z in enumerate(zeilen):
            schreibe(e, 76, 74 + i * 62, z, font, s["schrift"])
        return e
    zeilen = umbrechen(text, font, 640)
    breit = max(laenge(z, font) for z in zeilen) + 64
    gruen = stil.startswith("gruen")
    if gruen:  # Uhrzeit und Haken in der Blase
        platz = 150 if ich else 100
        letzte = laenge(zeilen[-1], font) + 64
        extra = 0
        if letzte + platz > 720:
            extra = 36
        else:
            breit = max(breit, letzte + platz)
    else:
        extra = 0
    h = 60 * len(zeilen) + 42 + extra
    e = Image.new("RGBA", (int(breit) + 20, h))
    d = ImageDraw.Draw(e)
    kasten = [10, 0, 10 + breit, h - 1]
    farbe = s["ich"] if ich else s["du"]
    if stil == "insta" and ich:
        verlauf = Image.new("RGB", (1, h))
        for y in range(h):
            v = y / h
            verlauf.putpixel((0, y), (int(168 - 100 * v), int(50 + 30 * v), 245))
        maske = Image.new("L", e.size)
        ImageDraw.Draw(maske).rounded_rectangle(kasten, 48, fill=255)
        e.paste(verlauf.resize(e.size), (0, 0), maske)
    else:
        d.rounded_rectangle(kasten, 48 if stil == "insta" else 28, fill=farbe)
    if gruen:  # Zipfel
        ecke = [(10 + breit - 28, 0), (20 + breit, 0), (10 + breit, 26)] if ich else [(0, 0), (38, 0), (10, 26)]
        d.polygon(ecke, fill=farbe)
    for i, z in enumerate(zeilen):
        schreibe(e, 42, 50 + i * 60, z, font, s["ich_text"] if ich else s["schrift"])
    if gruen:
        x = 10 + breit - (78 if ich else 24)
        d.text((x, h - 24), uhr, font=f(26), fill=s["leise"], anchor="rm")
        if ich:
            for v in (0, 14):
                d.line([(x + 16 + v, h - 24), (x + 24 + v, h - 15), (x + 44 + v, h - 36)], fill=s["akzent"], width=4)
    return e
