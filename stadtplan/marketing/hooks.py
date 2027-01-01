"""Videoarten, die in der ersten Sekunde hängen bleiben: Sperrbildschirm mit Nachrichten, Suche,
Stopp-Spiel und Notiz-App. Jede liefert (bild, beschreibung, schnitte, tippen, info) wie formate.py."""
import json
import math
from argparse import Namespace
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import chatui as U
import serie as S
from formate import poster, schluss_bild

B, H = S.B, S.H
HIER = Path(__file__).resolve().parent


def etikett(b, text, y, gr=64, seit=1.0):
    """Aufkleber-Schrift wie in der App: weisse Kaesten, fette schwarze Schrift."""
    zeilen = text.split("\n")
    while max(U.laenge(z, U.f(gr, "ExtraBold")) for z in zeilen) > 900:
        gr -= 2
    font = U.f(gr, "ExtraBold")
    k = 1 + .18 * (1 - S.weich(seit / .22))
    e = Image.new("RGBA", (B, int(gr * 1.75) * len(zeilen) + 20))
    d = ImageDraw.Draw(e)
    for i, z in enumerate(zeilen):
        w = U.laenge(z, font) + 56
        oben = i * int(gr * 1.55)
        d.rounded_rectangle([(B - w) / 2, oben, (B + w) / 2, oben + gr * 1.6], 22, fill=(255, 255, 255))
        U.schreibe(e, (B - w) / 2 + 28, oben + gr * .8, z, font, (12, 12, 14))
    if k > 1.001:
        e = e.resize((int(e.width * k), int(e.height * k)), Image.BICUBIC)
    b.paste(e, ((B - e.width) // 2, int(y)), e)


def eigenes(nummer, tmp, titel, namen, farbe=None):
    d, lat, lon, stadt, strasse, _ = S.ort_laden(nummer, tmp)
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    return poster(d, a, farbe or ["weiss", "schwarz", "salbei", "haeuser"][nummer % 4], tmp), stadt, strasse


# ---------------------------------------------------------------- Sperrbildschirm
# (Aufkleber, [(Absender, Text)], Poster-Ueberschrift, Namen, Beschreibung, Schlagworte)
SPERRE = [
    ("3:12 Uhr und dann das 🥹", [("Mama", "bist du noch wach?"), ("Mama", "ich hab was gefunden"),
     ("Mama", "weißt du noch, unsere alte Straße?"), ("Mama", "Foto 📷")], "Damals", "Für Mama",
     "Schick das deiner Mama 👇", "#mama #erinnerung"),
    ("Mein Ex-Mitbewohner um 23 Uhr 😳", [("Jonas", "sitzt du?"), ("Jonas", "ich zieh aus"),
     ("Jonas", "nach 6 Jahren"), ("Jonas", "hab dir was dagelassen 📷")], "Unsere WG", "Jonas & du",
     "Markier deine WG 👇", "#wgleben #abschied"),
    ("Papa schreibt nie so viel 😢", [("Papa", "Haus ist verkauft"), ("Papa", "Schlüssel gehen Freitag weg"),
     ("Papa", "hab was für euch machen lassen"), ("Papa", "Foto 📷")], "Elternhaus", "Für euch",
     "Für alle, deren Elternhaus weg ist 👇", "#elternhaus #familie"),
    ("Sie hat es nicht vergessen 🥺", [("Lena ❤️", "weißt du, was heute ist?"), ("Lena ❤️", "du hast es vergessen"),
     ("Lena ❤️", "ich nicht"), ("Lena ❤️", "Foto 📷")], "Unser Anfang", "Lena & du",
     "Markier die Person, die Jahrestage vergisst 👇", "#jahrestag #paare"),
    ("Oma hat jetzt ein Handy 😂❤️", [("Oma", "HALLO KIND"), ("Oma", "WIE SCHICKT MAN EIN BILD"),
     ("Oma", "GLAUBE ES GEHT"), ("Oma", "Foto 📷")], "Bei Oma", "Für dich",
     "Schick das an deine Geschwister 👇", "#oma #familie"),
    ("Er wollte es geheim halten 🤫", [("Tim", "nicht lachen"), ("Tim", "ich frag sie morgen"),
     ("Tim", "da, wo wir uns getroffen haben"), ("Tim", "Foto 📷")], "Sag Ja", "Tim & Lea",
     "Speicher das für deinen Antrag 👇", "#verlobung #antrag"),
]


def sperre(nummer, tmp):
    hook, reihe, titel, namen, text, tags = SPERRE[nummer % len(SPERRE)]
    bild_, stadt, strasse = eigenes(nummer + 301, tmp, titel, namen)
    ton = bild_.resize((B, round(B * bild_.height / bild_.width)))
    grund = ImageEnhance.Brightness(ton.resize((B * 2, ton.height * 2)).crop((540, 200, 1620, 2120))
                                    .filter(ImageFilter.GaussianBlur(26))).enhance(.38)
    zeiten = [0.0, 1.0, 2.1, 3.4]
    auf = 4.9  # Foto oeffnet sich
    ende = 8.4

    def karte_(wer, satz):
        e = Image.new("RGBA", (1000, 170))
        d = ImageDraw.Draw(e)
        d.rounded_rectangle([0, 0, 999, 169], 46, fill=(240, 240, 244, 232))
        d.rounded_rectangle([28, 38, 122, 132], 22, fill=(52, 199, 89))
        d.ellipse([46, 60, 104, 106], fill=(255, 255, 255))
        d.polygon([(54, 96), (52, 118), (74, 104)], fill=(255, 255, 255))
        U.schreibe(e, 148, 58, wer, U.f(40, "SemiBold"), (18, 18, 20))
        d.text((968, 58), "jetzt", font=U.f(32), fill=(100, 100, 108), anchor="rm")
        U.schreibe(e, 148, 114, satz, U.f(40), (30, 30, 34))
        return e

    karten = [karte_(*x) for x in reihe]

    def bild(t):
        if t >= ende:
            return schluss_bild(bild_, f"{strasse}, {stadt}", t - ende, (18, 20, 28))
        b = grund.copy()
        if t >= auf:
            k = S.weich((t - auf) / .45)
            S.karte(b, bild_, int(260 + 520 * k + 14 * (t - auf)), B / 2, 1020)
            etikett(b, "Unsere Straße. Als Poster." if nummer % 2 else "Genau UNSERE Straße 🥹", 230, 58, t - auf - .3)
            return b
        d = ImageDraw.Draw(b)
        U.statusleiste(b, dict(schrift=(255, 255, 255)), "")
        d.text((B / 2, 300), "Freitag, 1. Januar", font=U.f(46, "Medium"), fill=(235, 235, 240), anchor="mm")
        d.text((B / 2, 440), "3:12" if "3:12" in hook else "23:07", font=U.f(220, "Bold"), fill=(255, 255, 255),
               anchor="mm")
        da = [i for i, z in enumerate(zeiten) if t >= z]
        for platz, i in enumerate(reversed(da)):  # neueste oben
            alt = t - zeiten[i]
            k = S.weich(alt / .2)
            ruckeln = math.sin(alt * 70) * 14 * max(0, 1 - alt / .35) if platz == 0 else 0
            vor = S.weich((t - zeiten[da[-1]]) / .2) if platz else 1
            y = 900 + (platz - 1 + vor) * 190 if platz else 900 - (1 - k) * 60
            b.paste(karten[i], (int(40 + ruckeln), int(y)), karten[i])
        etikett(b, hook, 620, 62, t + .3)
        return b

    bild.ohne_zeile_bis = ende
    beschreibung = f"{text} Poster mit eurer Straße: mellivo.de\n\n#stadtplanposter #storytime {tags}"
    return bild, beschreibung, zeiten[1:] + [auf, ende], (), f"sperre {reihe[0][0]}: {strasse}, {stadt}"


# ---------------------------------------------------------------- Suche
SUCHE = [
    ("geschenk für jemanden der alles hat", ["… und nichts will", "… und 60 wird", "… außer das hier"], "Daheim", "Familie Weber"),
    ("was schenkt man mama wirklich", ["… nicht schon wieder Blumen", "… die alles hat", "… zum Weinen schön"], "Zuhause", "Für Mama"),
    ("einzugsgeschenk das nicht peinlich ist", ["… kein Brot und Salz", "… unter 30 €", "… persönlich"], "Angekommen", "Für euch"),
    ("jahrestag vergessen was tun", ["… heute noch", "… ohne Blumen", "… sie merkt es"], "Unser Anfang", "Für dich"),
    ("abschiedsgeschenk für beste freundin", ["… die wegzieht", "… ohne zu heulen", "… mit Erinnerung"], "Unsere Stadt", "Vergiss mich nicht"),
    ("geschenk für papa der nix braucht", ["… hat schon 3 Grills", "… sagt immer nix", "… zum Aufhängen"], "Daheim", "Für Papa"),
]


def suche(nummer, tmp):
    frage, vorschlaege, titel, namen = SUCHE[nummer % len(SUCHE)]
    bild_, stadt, strasse = eigenes(nummer + 341, tmp, titel, namen)
    mini = bild_.resize((300, round(300 * bild_.height / bild_.width)), Image.LANCZOS)
    dunkel = nummer % 2 == 1
    s = U.STILE["gruen_dunkel" if dunkel else "gruen"]
    grund = (18, 18, 20) if dunkel else (255, 255, 255)
    schon = frage.index(" ") + 1  # erstes Wort steht schon da
    schritt = 2.4 / len(frage)
    treffer, tipp_, ende = 3.4, 5.4, 8.4
    tippen = [.05 + i * schritt for i in range(len(frage) - schon)]

    def bild(t):
        if t >= ende:
            return schluss_bild(bild_, f"{strasse}, {stadt}", t - ende, (18, 20, 28) if dunkel else (242, 240, 236))
        b = Image.new("RGB", (B, H), grund)
        if t >= tipp_:
            k = S.weich((t - tipp_) / .4)
            S.karte(b, bild_, int(300 + 470 * k + 12 * (t - tipp_)), B / 2, 1000)
            etikett(b, "Gefunden. Eure eigene Straße 😍", 240, 52, t - tipp_ - .3)
            return b
        d = ImageDraw.Draw(b)
        U.statusleiste(b, s, "23:41")
        d.rounded_rectangle([40, 120, 1040, 240], 60, fill=s["feld"] if dunkel else (240, 241, 243))
        d.ellipse([80, 154, 122, 196], outline=s["leise"], width=6)
        d.line([(117, 191), (136, 212)], fill=s["leise"], width=7)
        n = max(schon, min(len(frage), schon + int((t - .05) / schritt)))
        sicht = frage[:n]
        while U.laenge(sicht, U.f(44)) > 840:
            sicht = sicht[1:]
        d.text((162, 180), sicht, font=U.f(44), fill=s["schrift"], anchor="lm")
        x = 166 + U.laenge(sicht, U.f(44))
        d.line([(x, 150), (x, 210)], fill=s["akzent"], width=4)
        if t < treffer:
            for i, v in enumerate(vorschlaege):
                if t > .7 + i * .5:
                    y = 320 + i * 110
                    d.ellipse([70, y - 18, 106, y + 18], outline=s["leise"], width=5)
                    d.text((150, y), v, font=U.f(44, "Medium"), fill=s["schrift"], anchor="lm")
            taste = sicht[-1:] if n < len(frage) else ""
            U.tastatur(b, s, "gruen", "", taste)
            d.rectangle([0, U.FELD - 10, B, U.TASTEN - 2], fill=grund)
            etikett(b, "Ich so um 23:41 Uhr,\nkurz vorm Geburtstag 🥲", 820, 68, t + .3)
        else:
            d.text((56, 320), "Ungefähr 4 Ergebnisse", font=U.f(34), fill=s["leise"], anchor="lm")
            ergebnisse = [("Socken, 12er Pack", "hat er schon"), ("Duftkerze", "lol nein"),
                          ("Gutschein", "zu einfach"), ("Eure Straße als Poster", "ab 24 € · mellivo.de")]
            for i, (kopf, unter) in enumerate(ergebnisse):
                auf = S.weich((t - treffer - i * .25) / .2)
                if auf <= 0:
                    continue
                x, y = (40 + (i % 2) * 520, 390 + (i // 2) * 600 + (1 - auf) * 40)
                d.rounded_rectangle([x, y, x + 480, y + 560], 32, fill=s["feld"] if dunkel else (246, 246, 248))
                if i == 3:
                    b.paste(mini.resize((270, round(270 * mini.height / mini.width))), (int(x + 105), int(y + 30)))
                    if t > tipp_ - .6:
                        d.rounded_rectangle([x, y, x + 480, y + 560], 32, outline=s["akzent"], width=10)
                else:
                    d.text((x + 240, y + 220), ["🧦", "🕯", "🎁"][i], font=U.f(10), fill=grund, anchor="mm")
                    d.line([(x + 150, y + 130), (x + 330, y + 310)], fill=(220, 60, 70), width=20)
                    d.line([(x + 330, y + 130), (x + 150, y + 310)], fill=(220, 60, 70), width=20)
                d.text((x + 240, y + 470), kopf, font=U.f(36, "SemiBold"), fill=s["schrift"], anchor="mm")
                d.text((x + 240, y + 520), unter, font=U.f(32), fill=s["leise"], anchor="mm")
        return b

    bild.ohne_zeile_bis = ende
    beschreibung = (f"Die Suche hat ein Ende: eure Straße als Poster 👇 mellivo.de\n\n"
                    f"#stadtplanposter #geschenkidee #geschenkesuche #wanddeko")
    return bild, beschreibung, [treffer, tipp_, ende], tippen, f"suche: {frage}"


# ---------------------------------------------------------------- Stopp bei deinem Viertel
def _shop_poster():
    ablage = Path.home() / ".cache" / "mellivo-shop"
    ablage.mkdir(parents=True, exist_ok=True)
    liste = []
    for p in json.loads((HIER / "serie_produkte.json").read_text()):
        if p["art"] != "viertel":
            continue
        ziel = ablage / f"{p['handle']}.png"
        if not ziel.exists():
            S.nur_poster(S.shop_bild(p["titel"])).save(ziel)
        im = Image.open(ziel).convert("RGB")
        liste.append((p["viertel"], p["stadt"], im.resize((760, round(760 * im.height / im.width)), Image.LANCZOS)))
    return liste


def stopp(nummer, tmp):
    liste = _shop_poster()
    liste = liste[nummer * 7 % len(liste):] + liste[:nummer * 7 % len(liste)]
    takt, halt, ende = .16, 6.4, 8.4
    bild_, stadt, strasse = eigenes(nummer + 381, tmp, "Zuhause", "Deine Straße")
    hinten = [(200, 16, 46), (18, 20, 32), (28, 48, 92), (30, 66, 52)][nummer % 4]
    frage = ["STOPP bei deinem Viertel ✋", "Screenshot = dein Poster 📸", "Halt an, wenn du dein Viertel siehst 👀"][nummer % 3]

    def bild(t):
        if t >= ende:
            return schluss_bild(bild_, "Deine Straße fehlt nie", t - ende, hinten)
        b = Image.new("RGB", (B, H), hinten)
        if t < halt:
            v, ort, im = liste[int(t / takt) % len(liste)]
            S.karte(b, im, 760, B / 2, 990)
            etikett(b, frage, 150, 54, t + .3)
            etikett(b, f"{v}, {ort}", 1660 if im.height < 1100 else 1700, 46, 1)
        else:
            S.karte(b, bild_, int(700 + 20 * (t - halt)), B / 2, 1000)
            etikett(b, "Nicht dabei?\nWir drucken JEDE Straße", 150, 56, t - halt)
        return b

    beschreibung = ("Welches Viertel hast du erwischt? Schreib es in die Kommentare 👇 Jede Straße als Poster: mellivo.de\n\n"
                    "#stadtplanposter #stoppdasvideo #heimat #wanddeko")
    bild.ohne_zeile_bis = ende
    return bild, beschreibung, [halt, ende], [i * takt for i in range(int(halt / takt))], f"stopp: {frage}"


# ---------------------------------------------------------------- Notiz-App
NOTIZ = [
    ("Mama", ["Blumen", "Parfüm", "Schal Nr. 7", "Tasse „Beste Mama“"], "Zuhause", "Für Mama"),
    ("Papa", ["Socken", "Grillzange", "Werkzeugkoffer", "Bierglas"], "Daheim", "Für Papa"),
    ("sie", ["Kette", "Kerze", "Gutschein", "Teddy"], "Unser Anfang", "Für dich"),
    ("ihn", ["Parfüm", "Socken", "Uhr (zu teuer)", "Gutschein"], "Wir zwei", "Für dich"),
    ("meine beste Freundin", ["Handcreme", "Notizbuch", "Kerze Nr. 12", "Pflanze (tot)"], "Unsere Stadt", "Beste Freundinnen"),
]


def notiz(nummer, tmp):
    wer, liste, titel, namen = NOTIZ[nummer % len(NOTIZ)]
    bild_, stadt, strasse = eigenes(nummer + 421, tmp, titel, namen)
    kopf = f"Geschenke für {wer}"
    letzte = "eure Straße als Poster ❤️"
    s = U.STILE["gruen"]
    zeiten = [0, 0, .5, 1.1][:len(liste)]
    strich = [2.5 + i * .35 for i in range(len(liste))]
    start, zeig, ende = 4.1, 6.0, 8.4
    schritt = 1.5 / len(letzte)
    tippen = zeiten + [start + i * schritt for i in range(len(letzte))]

    def bild(t):
        if t >= ende:
            return schluss_bild(bild_, f"{strasse}, {stadt}", t - ende, (242, 240, 236))
        b = Image.new("RGB", (B, H), (255, 253, 247))
        if t >= zeig:
            k = S.weich((t - zeig) / .4)
            S.karte(b, bild_, int(300 + 470 * k + 12 * (t - zeig)), B / 2, 1000)
            etikett(b, "Endlich abgehakt ✔", 240, 58, t - zeig - .3)
            return b
        d = ImageDraw.Draw(b)
        U.statusleiste(b, s, "18:02")
        gelb = (226, 160, 0)
        d.line([(60, 150), (36, 174), (60, 198)], fill=gelb, width=7)
        d.text((82, 174), "Notizen", font=U.f(44), fill=gelb, anchor="lm")
        d.text((1020, 174), "Fertig", font=U.f(44, "SemiBold"), fill=gelb, anchor="rm")
        U.schreibe(b, 56, 320, kopf, U.f(66 if len(kopf) < 24 else 52, "Bold"), (20, 20, 22))
        for i, z in enumerate(liste):
            if t < zeiten[i]:
                continue
            y = 450 + i * 105
            d.ellipse([60, y - 24, 108, y + 24], outline=(180, 180, 186), width=4)
            d.text((136, y), z, font=U.f(52), fill=(30, 30, 34), anchor="lm")
            k = S.weich((t - strich[i]) / .25)
            if k > 0:
                d.line([(132, y + 2), (132 + (d.textlength(z, font=U.f(52)) + 16) * k, y + 2)], fill=(214, 45, 60), width=9)
                d.ellipse([60, y - 24, 108, y + 24], fill=(214, 45, 60))
                d.line([(72, y - 12), (96, y + 12)], fill=(255, 255, 255), width=6)
                d.line([(96, y - 12), (72, y + 12)], fill=(255, 255, 255), width=6)
        n = max(0, min(len(letzte), int((t - start) / schritt)))
        if t >= start:
            y = 450 + len(liste) * 105
            d.ellipse([60, y - 24, 108, y + 24], fill=gelb)
            U.schreibe(b, 136, y, letzte[:n], U.f(52, "SemiBold"), (20, 20, 22))
        U.tastatur(b, s, "gruen", "", letzte[n - 1:n] if start <= t and n < len(letzte) else "")
        d.rectangle([0, U.FELD - 10, B, U.TASTEN - 2], fill=(255, 253, 247))
        etikett(b, "Wenn man ALLES\nschon verschenkt hat 🙄" if t < start else "Moment mal …", 960, 68, t + .3 if t < start else t - start)
        return b

    bild.ohne_zeile_bis = ende
    beschreibung = (f"{kopf}: die Liste kennst du, oder? 👇 Eure Straße als Poster: mellivo.de\n\n"
                    f"#stadtplanposter #geschenkidee #notizen #wanddeko")
    return bild, beschreibung, [strich[0], start, zeig, ende], tippen, f"notiz: {kopf}"


FORMATE = {"sperre": sperre, "suche": suche, "stopp": stopp, "notiz": notiz}
