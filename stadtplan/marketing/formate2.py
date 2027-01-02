"""Noch mehr Videoarten, die ganz anders aussehen: liste (Geschenke durchstreichen), leben (drei Strassen
eines Lebens), wand (leere Wand im Zimmer) und duell (Stadt gegen Stadt)."""
from argparse import Namespace

from PIL import Image, ImageDraw

import serie as S
from formate import STAEDTE, poster, schluss_bild

B, H, W_, D_, ROT = S.B, S.H, S.W_, S.D_, S.ROT
FARBEN = ["weiss", "schwarz", "salbei", "haeuser"]


def adresse_poster(nummer, tmp, titel, namen, farbe, versatz):
    d, lat, lon, stadt, strasse, _ = S.ort_laden(nummer + versatz, tmp)
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    return poster(d, a, farbe, tmp), strasse, stadt


# ---------------------------------------------------------------- Liste
LISTEN = [
    ("Geschenke, die jeder schon hat", ["Tasse", "Socken", "Kerze", "Gutschein"], "#geschenkidee"),
    ("Zum Einzug bitte NICHT", ["Pflanze", "Toaster", "Brotkorb", "Wandtattoo"], "#einzugsgeschenk"),
    ("Was Mama nicht noch braucht", ["Duftöl", "Blumen", "Pralinen", "Schal"], "#geschenkfürmama"),
    ("Was Papa schon dreimal hat", ["Krawatte", "Grillzange", "Bierglas", "Werkzeug"], "#geschenkfürpapa"),
    ("Zur Hochzeit schenkt jeder", ["Geldbaum", "Sektgläser", "Handtücher", "Vase"], "#hochzeitsgeschenk"),
    ("Für die Beste Freundin lieber nicht", ["Badekugel", "Notizbuch", "Lipgloss", "Becher"], "#bestefreundin"),
    ("Er sagt: Ich brauch nichts", ["Deo-Set", "Boxershorts", "Feuerzeug", "Whisky"], "#geschenkfürmänner"),
    ("Abschied im Büro: bitte nicht", ["Sammelkarte", "Kugelschreiber", "Kaktus", "Tasse"], "#abschiedsgeschenk"),
    ("Oma hat davon genug", ["Deckchen", "Seife", "Fotokalender", "Pralinen"], "#omaundopa"),
    ("Zum Jahrestag? Nicht schon wieder", ["Rosen", "Kuscheltier", "Parfum", "Schokolade"], "#jahrestag"),
    ("Zum 30. bitte keine", ["Scherzartikel", "Anti-Falten-Creme", "Partyhüte", "Tasse"], "#geburtstagsgeschenk"),
    ("Wichteln ohne Müll", ["Stressball", "Badeente", "Mini-Spiel", "Schlüsselband"], "#wichteln"),
    ("Zum Valentinstag bitte nicht", ["Teddy", "Herzpralinen", "Rote Rose", "Tasse mit Herz"], "#valentinstag"),
    ("Zum Muttertag hatten wir schon", ["Nelken", "Badesalz", "Frühstück ans Bett", "Gutschein"], "#muttertag"),
    ("Zum Vatertag nicht wieder", ["Bierkasten", "Socken", "Multitool", "Grillschürze"], "#vatertag"),
    ("Für den Bruder lieber nicht", ["Duschgel", "Quietscheente", "Kalender", "Trinkspiel"], "#bruder"),
    ("Zum Richtfest bitte nicht", ["Brot und Salz", "Gartenzwerg", "Fußmatte", "Türkranz"], "#richtfest"),
    ("Zum Abitur schenkt jeder", ["Geldschein", "Sektflasche", "Glücksklee", "Füller"], "#abitur"),
    ("Zur Rente gibt es immer", ["Liegestuhl-Gutschein", "Wanduhr", "Präsentkorb", "Kreuzworträtsel"], "#ruhestand"),
    ('Zur Verlobung bitte nicht', ['Sektflasche', 'Ratgeber', 'Herzkissen', 'Tassen-Set'], '#verlobung'),
    ('Zur Geburt kommen immer', ['Strampler', 'Rassel', 'Kuscheltier', 'Lätzchen'], '#geburt'),
    ('Zum Abschied vom Verein', ['Pokal', 'Urkunde', 'Wimpel', 'Bierkrug'], '#verein'),
    ('Deiner Lehrerin reicht es mit', ['Apfel-Deko', 'Kaffeetasse', 'Pralinen', 'Kerze'], '#lehrergeschenk'),
    ('Für die neue Nachbarschaft nicht', ['Fertigkuchen', 'Untersetzer', 'Duftkerze', 'Zimmerpflanze'], '#nachbarn'),
    ('Zum 50. nur bitte keine', ['Lesebrille', 'Stützstrümpfe', 'Scherzurkunde', 'Weinflasche'], '#50geburtstag'),
    ('Zum 18. nicht schon wieder', ['Geldschein', 'Kondomtorte', 'Bierpong', 'Gutschein'], '#18geburtstag'),
    ('Zum 60. liegt immer da', ['Obstkorb', 'Likör', 'Rätselheft', 'Blumenstrauß'], '#60geburtstag'),
    ('Zur Silberhochzeit bitte keine', ['Silbergabel', 'Fotorahmen', 'Sektkühler', 'Vase'], '#silberhochzeit'),
    ('Zum Auszug der Kinder nicht', ['Wärmflasche', 'Kochbuch', 'Besteck', 'Waschpulver'], '#ausziehen'),
]


def liste(nummer, tmp):
    kopf, dinge, tag = LISTEN[nummer % len(LISTEN)]
    bild_, strasse, stadt = adresse_poster(nummer, tmp, "Zuhause", "Für dich", FARBEN[nummer % 4], 83)
    grund = [(232, 226, 216), (28, 30, 38), (150, 82, 62), (44, 66, 88)][nummer % 4]
    tinte = D_ if S.hell(grund) else W_

    def bild(t):
        if t >= 8.6:
            return schluss_bild(bild_, "Schenk ihre Straße.", t - 8.6, grund)
        b = Image.new("RGB", (B, H), grund)
        if t < 5.6:
            S.wort(b, kopf, 360, 66, W_, t + .2, grund=D_)
            d_ = ImageDraw.Draw(b)
            for i, ding in enumerate(dinge):
                s = t - .5 - i * 1.15
                if s < 0:
                    continue
                y = 600 + i * 210
                x = -700 * (1 - S.weich(s / .2))
                d_.rounded_rectangle([110 + x, y, B - 170 + x, y + 150], 8, fill=S.PAPIER)
                d_.text((510 + x, y + 75), ding, font=S.schrift(68), fill=D_, anchor="mm")
                if s > .55:
                    k = S.weich((s - .55) / .25)
                    d_.line([(160, y + 115), (160 + 620 * k, y + 115 - 80 * k)], fill=S.ROT_RUHIG, width=14)
        else:
            s = t - 5.6
            S.wort(b, "Und jetzt was Eigenes:", 360, 62, tinte, s + .1)
            S.karte(b, bild_, int(700 * (1 + .7 * (1 - S.weich(s / .3))) + 14 * s), B / 2, 940)
        return b

    text = (f"{kopf} 👇 Lieber die eigene Straße als Poster: mellivo.de\n\n"
            f"#stadtplanposter {tag} #geschenke #wanddeko")
    return bild, text, [.5, 1.65, 2.8, 3.95, 5.6, 8.6], (), f"liste: {kopf} ({strasse}, {stadt})"


# ---------------------------------------------------------------- Drei Strassen eines Lebens
LEBEN = [
    ("3 Straßen. 1 Leben.", ["Hier groß geworden", "Erste eigene Wohnung", "Heute zu Hause"]),
    ("Unsere Geschichte in 3 Straßen", ["Erstes Date", "Erste Wohnung", "Unser Haus"]),
    ("Mamas Leben in 3 Straßen", ["Ihr Elternhaus", "Ihre erste Bude", "Hier wurde sie Mama"]),
    ("Beste Freunde in 3 Straßen", ["Die Schule", "Die WG", "Heute Nachbarn"]),
    ("Opas Weg in 3 Straßen", ["Geboren", "Geheiratet", "Geblieben"]),
    ("Papas Leben in 3 Straßen", ["Sein Bolzplatz", "Seine erste Bude", "Sein Garten"]),
    ("Wir zwei in 3 Straßen", ["Kennengelernt", "Zusammengezogen", "Angekommen"]),
    ("Studium bis heute", ["Das WG-Zimmer", "Der erste Job", "Die eigene Wohnung"]),
    ("Omas 3 Straßen", ["Kindheit", "Erste Ehejahre", "Ihr Zuhause"]),
    ("3 Umzüge, 3 Geschichten", ["Der Anfang", "Der Neustart", "Das Ankommen"]),
    ("Von klein bis groß", ["Kinderzimmer", "Ausbildung", "Familie"]),
    ("Unsere Familie in 3 Straßen", ["Zu zweit", "Zu dritt", "Zu viert"]),
]


def leben(nummer, tmp):
    kopf, stationen = LEBEN[nummer % len(LEBEN)]
    bilder, orte = [], []
    for i in range(3):
        p, strasse, stadt = adresse_poster(nummer * 3, tmp, ["Damals", "Dann", "Heute"][i], "Mein Weg",
                                           ["weiss", "salbei", "schwarz"][i], 101 + i * 11)
        bilder.append(p.copy())
        orte.append(f"{strasse}, {stadt}")
    gruende = [[(20, 24, 40), (52, 34, 60), (22, 52, 48)], [(60, 28, 30), (32, 44, 72), (48, 46, 30)]][nummer % 2]

    def bild(t):
        if t < 1.4:
            b = Image.new("RGB", (B, H), D_)
            S.wort(b, kopf, 800, 90, W_, t + .25, grund=ROT)
            for i in range(3):
                if t > .3 + i * .25:
                    S.wort(b, f"{i + 1}.", 1000 + i * 130, 100, W_, t - .3 - i * .25)
            return b
        if t < 8.6:
            i = min(2, int((t - 1.4) / 2.4))
            s = t - 1.4 - i * 2.4
            b = Image.new("RGB", (B, H), gruende[i])
            S.karte(b, bilder[i], int(680 + 30 * s), B / 2, 940 + (1 - S.weich(s / .3)) * 1100)
            S.wort(b, f"{i + 1}. {stationen[i]}", 360, 66, W_, s + .001, grund=ROT)
            return b
        s = t - 8.6
        b = Image.new("RGB", (B, H), gruende[0])
        for i, (x, y) in enumerate([(270, 800), (720, 800), (495, 960)]):
            S.karte(b, bilder[i], 420, x, y)
        S.wort(b, "Welche wären deine 3?", 340, 66, W_, s + .001)
        S.wort(b, "ab 24 € · mellivo.de", 1440, 58, W_, s - .3, grund=ROT)
        return b

    text = (f"{kopf} Welche wären deine drei? Schreib sie auf 👇 Straßenposter: mellivo.de\n\n"
            f"#stadtplanposter #meinleben #erinnerungen #geschenkidee")
    return bild, text, [1.4, 3.8, 6.2, 8.6], (), f"leben: {' / '.join(orte)}"


# ---------------------------------------------------------------- Leere Wand
WAENDE = [("Diese Wand braucht was.", "#wohnzimmer"), ("Immer noch kahl?", "#neuewohnung"),
          ("Über dem Sofa ist nichts.", "#wandgestaltung"), ("Dein Zoom-Hintergrund, ehrlich:", "#homeoffice"),
          ("3 Monate eingezogen. Wand leer.", "#einzug"), ("Poster von allen? Nein.", "#wohnideen"),
          ("Der Flur sieht traurig aus.", "#flurgestaltung"), ("Besuch fragt: Seid ihr neu hier?", "#umzug"),
          ("Bilderrahmen seit Monaten leer?", "#bilderwand"), ("Weiße Wand, null Persönlichkeit.", "#einrichtung"),
          ("Was hängt bei dir über dem Bett?", "#schlafzimmer"), ("IKEA-Bild hat jeder.", "#interiordesign"),
          ("Dein Schreibtisch braucht Heimat.", "#arbeitszimmer")]


def wand(nummer, tmp):
    satz, tag = WAENDE[nummer % len(WAENDE)]
    bilder = []
    for f in FARBEN:
        p, strasse, stadt = adresse_poster(nummer, tmp, "Zuhause", "Unsere vier Wände", f, 131)
        bilder.append(p.copy())
    wandfarbe, sofa = [((226, 214, 196), (58, 86, 74)), ((188, 204, 192), (150, 74, 52)),
                       ((64, 78, 104), (214, 168, 92)), ((232, 200, 184), (54, 60, 90)),
                       ((48, 48, 52), (170, 160, 140))][nummer % 5]
    tinte = D_ if S.hell(wandfarbe) else W_

    def zimmer():
        b = Image.new("RGB", (B, H), wandfarbe)
        d_ = ImageDraw.Draw(b)
        d_.rectangle([0, 1520, B, H], fill=(150, 116, 86))
        d_.rounded_rectangle([90, 1190, 990, 1420], 60, fill=sofa)  # Lehne
        for x in (60, 900):
            d_.rounded_rectangle([x, 1280, x + 120, 1500], 50, fill=sofa, outline=wandfarbe, width=4)
        for x in (180, 540):
            d_.rounded_rectangle([x, 1330, x + 360, 1470], 35, fill=sofa, outline=wandfarbe, width=5)
        for x in (150, 900):
            d_.rectangle([x, 1500, x + 30, 1560], fill=D_)
        d_.rounded_rectangle([260, 1215, 450, 1345], 40, fill=ROT)  # Kissen
        return b

    def bild(t):
        b = zimmer()
        d_ = ImageDraw.Draw(b)
        if t < 2.6:
            for x in range(300, 780, 60):
                d_.line([(x, 500), (x + 30, 500)], fill=tinte, width=8)
                d_.line([(x, 1140), (x + 30, 1140)], fill=tinte, width=8)
            for y in range(500, 1140, 60):
                d_.line([(300, y), (300, y + 30)], fill=tinte, width=8)
                d_.line([(780, y), (780, y + 30)], fill=tinte, width=8)
            S.wort(b, "?", 820, 260, tinte, t + .2)
            S.wort(b, satz, 360, 64, W_, t + .25, grund=D_)
            return b
        i = min(3, int((t - 2.6) / 1.5))
        s = t - 2.6 - i * 1.5
        fall = (1 - S.weich(s / .3)) * 900 if i == 0 else 0
        S.karte(b, bilder[i], int(470 * (1 + (.06 * (1 - S.weich(s / .2)) if i else 0))), B / 2, 820 - fall)
        if t < 8.6:
            S.wort(b, ["Mit eurer Straße.", "In Schwarz?", "In Salbei?", "Mit Häusern?"][i], 360, 70, W_,
                   s + .001, grund=D_)
        else:
            S.wort(b, "Deine Straße ab 24 €", 360, 70, W_, t - 8.6, grund=ROT)
            S.wort(b, "Versand gratis · mellivo.de", 1465, 52, W_, t - 8.8, grund=D_)
        return b

    text = f"{satz} Häng deine eigene Straße auf 👇 mellivo.de\n\n#stadtplanposter {tag} #wanddeko #interior"
    return bild, text, [2.6, 4.1, 5.6, 7.1, 8.6], (), f"wand: {strasse}, {stadt}"


# ---------------------------------------------------------------- Stadt gegen Stadt
def duell(nummer, tmp):
    L = len(STAEDTE)
    paar = [STAEDTE[(nummer * 3) % L], STAEDTE[(nummer * 3 + 17) % L]]
    bilder = []
    for stadt, farbe in zip(paar, ["weiss", "schwarz"]):
        t_ = S.Z.karte.D._nominatim(stadt)[0]
        lat, lon = float(t_["lat"]), float(t_["lon"])
        d, _, _ = S.Z.daten_holen(lat, lon, 900)
        a = Namespace(lat=lat, lon=lon, radius=900, titel=stadt.split(" ")[0], namen="Meine Stadt", zeile=stadt)
        bilder.append(poster(d, a, farbe, tmp).copy())
    oben, unten = [((186, 0, 45), (24, 50, 96)), ((36, 96, 72), (214, 120, 30)), ((90, 40, 110), (20, 120, 130))][nummer % 3]

    def bild(t):
        b = Image.new("RGB", (B, H), oben)
        ImageDraw.Draw(b).polygon([(0, 1060), (B, 860), (B, H), (0, H)], fill=unten)
        if t < 2.0:
            S.wort(b, paar[0], 620, 110, W_, t + .25)
            S.wort(b, "gegen", 900, 80, D_, t - .5, grund=W_)
            S.wort(b, paar[1], 1180, 110, W_, t - 1.0)
            return b
        if t < 7.4:
            i = 0 if t < 4.7 else 1
            s = t - 2.0 - i * 2.7
            S.karte(b, bilder[i], int(660 + 30 * s), B / 2 + (1 - S.weich(s / .3)) * (-1100 if i == 0 else 1100), 950)
            S.wort(b, f"Team {paar[i].split(' ')[0]}?", 360, 76, W_, s + .001, grund=D_)
            return b
        s = t - 7.4
        S.karte(b, bilder[0], 420, 290, 830)
        S.karte(b, bilder[1], 420, 730, 1020)
        S.wort(b, "Welche gewinnt? 👇".replace(" 👇", ""), 350, 76, W_, s + .001, grund=D_)
        S.wort(b, "ab 24 € · mellivo.de", 1450, 58, W_, s - .3, grund=ROT)
        return b

    a, c = paar[0].split(" ")[0], paar[1].split(" ")[0]
    text = (f"{a} oder {c}? Verteidige deine Stadt in den Kommentaren 👇 Stadtposter: mellivo.de\n\n"
            f"#stadtplanposter #{S.stadt_tag(a)} #{S.stadt_tag(c)} #heimatstadt")
    return bild, text, [.5, 1.0, 2.0, 4.7, 7.4], (), f"duell: {a} gegen {c}"


FORMATE = {"liste": liste, "leben": leben, "wand": wand, "duell": duell}
