"""Weitere Videoarten fuer serie.py, damit nicht alles gleich aussieht: quiz (Stadt erraten),
chat (Geschenkidee als Nachrichtenverlauf) und wahl (vier Farben zum Abstimmen)."""
import math
import subprocess
from argparse import Namespace

from PIL import Image, ImageDraw

import chatui as U
import serie as S

B, H, W_, D_, ROT = S.B, S.H, S.W_, S.D_, S.ROT


def poster(d, a, farbe, tmp):
    S.Z.poster(d, a, farbe, f"{tmp}/{farbe}.pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", f"{tmp}/{farbe}.pdf", f"{tmp}/{farbe}"], check=True)
    return Image.open(f"{tmp}/{farbe}.png").convert("RGB")


def schluss_bild(bild_, zeile, s, hinten):
    b = Image.new("RGB", (B, H), hinten)
    S.karte(b, bild_, int(600 + 16 * s), B / 2, 820)
    S.wort(b, zeile, 310, 66, D_ if S.hell(hinten) else W_, s + .001)
    S.wort(b, "ab 24 €", 1340, 118, W_, s - .2, grund=ROT)
    S.wort(b, "Versand gratis · mellivo.de", 1465, 50, D_ if S.hell(hinten) else W_, s - .4)
    return b


# ---------------------------------------------------------------- Quiz
STAEDTE = ["Hamburg", "München", "Köln", "Berlin", "Frankfurt am Main", "Leipzig", "Dresden", "Münster",
           "Freiburg im Breisgau", "Bremen", "Nürnberg", "Stuttgart", "Hannover", "Heidelberg", "Lübeck", "Erfurt",
           "Düsseldorf", "Dortmund", "Essen", "Duisburg", "Bochum", "Wuppertal", "Bielefeld", "Bonn", "Mannheim",
           "Karlsruhe", "Augsburg", "Wiesbaden", "Braunschweig", "Kiel", "Chemnitz", "Aachen", "Magdeburg", "Mainz",
           "Rostock", "Kassel", "Potsdam", "Oldenburg", "Osnabrück", "Regensburg", "Würzburg", "Göttingen", "Ulm",
           "Trier", "Koblenz", "Jena", "Konstanz", "Bamberg", "Paderborn", "Lüneburg"]


def quiz(nummer, tmp):
    stadt = STAEDTE[(nummer * 7) % len(STAEDTE)]
    t = S.Z.karte.D._nominatim(stadt)[0]
    lat, lon = float(t["lat"]), float(t["lon"])
    d, _, _ = S.Z.daten_holen(lat, lon, 900)
    mitte = d.roads[0]["line"].centroid
    xs = [p for r in d.roads for p in r["line"].coords]
    mitte_x = sorted(p[0] for p in xs)[len(xs) // 2]
    mitte_y = sorted(p[1] for p in xs)[len(xs) // 2]
    wege = [(S.Z.BREITE.get(r["hw"], .6), [(x - mitte_x, mitte_y - y) for x, y in r["line"].coords]) for r in d.roads]
    wege.sort(key=lambda w: math.hypot(*w[1][0]))
    falsch = [STAEDTE[(nummer * 7 + k) % len(STAEDTE)] for k in (3, 11)]
    wahl = [falsch[0], falsch[1]]
    wahl.insert(nummer % 3, stadt)
    papier, tinte = [((246, 241, 230), (25, 28, 40)), ((20, 34, 60), (240, 232, 210)), ((238, 226, 220), (90, 20, 34))][nummer % 3]

    def karte_(anteil, zoom):
        fl = S.cairo.ImageSurface(S.cairo.FORMAT_ARGB32, B, H)
        c = S.cairo.Context(fl)
        c.set_source_rgb(*(x / 255 for x in papier))
        c.paint()
        c.arc(B / 2, 780, 370, 0, 2 * math.pi)
        c.clip()
        c.translate(B / 2, 780)
        zoom *= .74
        c.scale(zoom, zoom)
        c.set_source_rgb(*(x / 255 for x in tinte))
        c.set_line_cap(S.cairo.LINE_CAP_ROUND)
        for br, pts in wege[:int(len(wege) * anteil)]:
            c.set_line_width(max(1.2, br * .9) / zoom * .9)
            c.move_to(*pts[0])
            for p in pts[1:]:
                c.line_to(*p)
            c.stroke()
        fl.flush()
        return Image.frombuffer("RGBA", (B, H), bytes(fl.get_data()), "raw", "BGRA", 0, 1).convert("RGB")

    a = Namespace(lat=lat, lon=lon, radius=900, titel=stadt.split(" ")[0], namen="Deine Stadt", zeile=stadt)
    bild_ = poster(d, a, "weiss", tmp)

    def bild(zeit):
        if zeit < 8.0:
            geloest = zeit >= 5.6
            b = karte_(S.weich((zeit + .5) / 3.0), .95 - .34 * S.weich(zeit / 5.0))
            S.wort(b, "Erkennst du die Stadt?", 320, 76, W_, zeit + .2, grund=D_)
            d_ = ImageDraw.Draw(b)
            for i, name in enumerate(wahl):
                y = 1180 + i * 112
                if zeit < .5 + i * .25:
                    continue
                richtig = geloest and name == stadt
                d_.rounded_rectangle([200, y, B - 200, y + 96], 48, fill=(34, 140, 80) if richtig else W_,
                                     outline=D_, width=4)
                d_.text((B / 2, y + 48), f"{'ABC'[i]}   {name}", font=S.schrift(46), fill=W_ if richtig else D_, anchor="mm")
            if 2.6 <= zeit < 5.6:
                rest = 5.6 - zeit
                d_.ellipse([810, 390, 970, 550], fill=S.TINTE, outline=S.PAPIER, width=4)  # neben der Karte, nicht darauf
                d_.text((890, 470), str(int(rest) + 1), font=S.schrift(96), fill=W_, anchor="mm")
            if geloest:
                S.wort(b, "Richtig geraten?", 430, 58, W_, zeit - 5.7, grund=ROT)
            return b
        return schluss_bild(bild_, "Und deine Stadt?", zeit - 8.0, S.ROT_RUHIG)

    text = (f"Erkennst du die Stadt? Schreib A, B oder C, bevor die Zeit um ist 👇 Deine Stadt als Poster: mellivo.de\n\n"
            f"#stadtquiz #errätstdu #stadtplanposter #wanddeko")
    return bild, text, [2.6, 3.6, 4.6, 5.6, 8.0], (), f"quiz: {stadt}"


# ---------------------------------------------------------------- Chat
# (Gegenueber, [(von mir?, Text)], Ueberschrift aufs Poster, Namen, Beschreibung, Schlagworte)
CHATS = [
    ("Jule", [(False, "Lisa zieht Samstag ein 😬"), (True, "und wir haben NICHTS"), (False, "Pflanze?"),
              (True, "sie hat 14"), (False, "Gutschein?"), (True, "bitte nicht")],
     "Angekommen", "Lisa", "Die Gruppe fünf Tage vor jedem Einzug 👇", "#einzugsgeschenk #freundinnen"),
    ("Bruder", [(False, "Mama wird 60"), (True, "ich weiß"), (False, "sie will „nichts“"), (True, "also Blumen?"),
                (False, "wie letztes Jahr? und davor?"), (True, "ok ok")],
     "Daheim", "Familie Becker", "Schick das deinem Bruder oder deiner Schwester 👇", "#geschenkfürmama #geschwister"),
    ("Schatz", [(False, "weißt du noch, wo wir uns getroffen haben?"), (True, "klar"), (False, "welche Straße?"),
                (True, "äh"), (False, "…"), (True, "warte")],
     "Unser Anfang", "Jana & Tim", "Markier die Person, die die Straße vergessen hat 👇", "#jahrestag #paare"),
    ("WG-Gruppe", [(False, "Max zieht aus 😢"), (True, "Abschiedsgeschenk?"), (False, "Bierkasten"),
                   (True, "der ist Sonntag leer"), (False, "stimmt"), (True, "ich hab was")],
     "Unsere WG", "Max, Ben & Ida", "Für die Person, die aus eurer WG auszieht 👇", "#wgleben #abschied"),
    ('Lea', [(False, 'Papa hat Samstag Geburtstag'), (False, 'schon wieder Socken?'), (True, 'nein'), (False, 'Werkzeug?'), (True, 'er hat drei Bohrer'), (True, 'warte kurz')],
     'Daheim', 'Familie Wolf', 'Schick das deiner Schwester 👇', '#geschenkfürpapa #geburtstag'),
    ('Mama', [(False, 'kommst du Weihnachten heim?'), (True, 'klar'), (False, 'weißt du noch den Weg? 😬'), (True, 'Mama'), (False, 'du warst lange nicht da'), (True, 'ich bring was mit')],
     'Zuhause', 'Familie Schulz', 'Für alle, die zu selten zu Hause sind 👇', '#heimat #geschenkfürmama'),
    ('Tom', [(False, 'sie zieht zu mir'), (True, 'WAS'), (False, 'Samstag'), (True, 'und dein Sofa?'), (False, 'bleibt'), (True, 'dann brauch ich ein Geschenk')],
     'Unser Nest', 'Tom & Nele', 'Markier das Paar, das gerade zusammenzieht 👇', '#zusammenziehen #einzugsgeschenk'),
    ('Kollegen', [(False, 'Sabine hört Freitag auf'), (True, 'Blumenstrauß?'), (False, 'hatte Jens auch'), (True, 'Tasse?'), (False, 'sie hat 40 Tassen'), (True, 'ich habe eine Idee')],
     'Unser Büro', 'Danke, Sabine', 'Für die Kollegin, die geht 👇', '#abschiedsgeschenk #kollegin'),
    ('Anna', [(False, 'Jahrestag ist morgen'), (True, 'morgen??'), (False, 'ja, morgen 😬'), (True, 'ich dachte nächste Woche'), (False, 'also hast du nichts'), (True, 'ich habe noch nichts Schlechtes')],
     'Seit damals', 'Anna & Ali', 'Markier die Person, die das Datum vergisst 👇', '#jahrestag #paare'),
    ('Oma', [(False, 'Kind, kommst du Sonntag?'), (True, 'ja Oma'), (False, 'bring nichts mit'), (True, 'gar nichts?'), (False, 'ich habe alles'), (True, 'das hier hast du nicht')],
     'Bei Oma', 'Oma Helga', 'Schick das an deine Geschwister 👇', '#omageschenk #familie'),
    ('Finn', [(False, 'erster eigener Mietvertrag!'), (True, 'glückwunsch'), (False, 'Wände sind komplett leer'), (True, 'wie leer'), (False, 'Echo leer'), (True, 'ich regel das')],
     'Erste Wohnung', 'Finn', 'Für alle, die gerade ausgezogen sind 👇', '#erstewohnung #einzug'),
    ('Geschwister', [(False, 'Eltern verkaufen das Haus 😢'), (True, 'was'), (False, 'im Sommer'), (True, 'unser Haus?'), (False, 'ja'), (True, 'dann schenken wir ihnen was davon')],
     'Unser Elternhaus', '1996 bis heute', 'Für alle, deren Elternhaus Geschichte ist 👇', '#elternhaus #erinnerung'),
    ('Mara', [(False, 'er sagt er will nichts'), (True, 'sagen alle'), (False, 'diesmal ernst'), (True, 'Gutschein?'), (False, 'unpersönlich'), (True, 'dann was mit eurer Straße')],
     'Wir zwei', 'Mara & Luis', 'Speicher dir das für seinen Geburtstag 👇', '#geschenkfürihn #paargeschenk'),
    ('Trauzeugin', [(False, 'Hochzeit in 3 Wochen'), (True, 'Toaster?'), (False, 'haben sie'), (True, 'Geldbaum?'), (False, 'macht schon Tante Ute'), (True, 'ok ich hab was Besseres')],
     'Ja gesagt', 'Julia & Max', 'Markier die Trauzeugin 👇', '#hochzeitsgeschenk #trauzeugin'),
    ('Nachbarin', [(False, 'wir ziehen weg'), (True, 'nein oder'), (False, 'nach Hamburg'), (True, 'und wer gießt meine Blumen'), (False, 'du selbst'), (True, 'warte, du kriegst was mit')],
     'Gute Nachbarn', 'Haus Nr. 12', 'Für die beste Nachbarschaft 👇', '#nachbarn #abschied'),
    ('Ben', [(False, 'ich hab den Ort gefunden'), (True, 'welchen'), (False, 'wo ich sie gefragt habe'), (True, 'und?'), (False, 'ich will ihn verschenken'), (True, 'den Parkplatz?'), (False, 'JA den Parkplatz')],
     'Hier sagte sie Ja', 'Ben & Cora', 'Wo hast du gefragt? Schreib es 👇', '#verlobung #liebe'),
    ('Studi-Gruppe', [(False, 'letzte Klausur vorbei'), (True, 'und jetzt ziehen alle weg'), (False, 'leider'), (True, 'wir brauchen was für jeden'), (False, 'bezahlbar bitte'), (True, 'ab 24 Euro')],
     'Unsere Uni-Zeit', 'Die Lerngruppe', 'Markier deine Lerngruppe 👇', '#studium #abschiedsgeschenk'),
    ('Jan', [(False, 'meine Freundin vermisst ihre Stadt'), (True, 'wie lange weg'), (False, 'zwei Jahre'), (True, 'fahrt ihr bald hin?'), (False, 'erst im Sommer'), (True, 'dann hol die Stadt her')],
     'Heimweh', 'Für Sophie', 'Für die Person mit Heimweh 👇', '#heimweh #fernbeziehung'),
    ('Lisa', [(False, 'Fernbeziehung, Jahr zwei'), (True, 'tapfer'), (False, 'was schenkt man da'), (True, 'ein Foto?'), (False, 'hat er 800'), (True, 'seine Straße. oder deine')],
     'Bis bald', 'Lisa & Omar', 'Schick das an deine Fernbeziehung 👇', '#fernbeziehung #vermissen'),
    ('Papa', [(False, 'bist du gut angekommen?'), (True, 'ja Papa'), (False, 'wie ist die Wohnung'), (True, 'klein aber meins'), (False, 'schick mal ein Bild'), (True, 'komm vorbei, da hängt was')],
     'Angekommen', 'Emma', 'Schick das deinen Eltern 👇', '#ausziehen #familie'),
    ('Chef-Gruppe', [(False, '10 Jahre im Laden'), (True, 'Feier?'), (False, 'und ein Geschenk'), (True, 'Budget?'), (False, 'klein'), (True, 'unsere Straße als Poster')],
     'Seit 10 Jahren', 'Unser Laden', 'Für das Jubiläum im Team 👇', '#jubiläum #team'),
    ('Sina', [(False, 'Patenkind wird getauft'), (True, 'Silberlöffel?'), (False, 'bitte nein'), (True, 'Kuscheltier?'), (False, 'er hat 30'), (True, 'der Ort, wo alles anfängt')],
     'Hier beginnt es', 'Theo', 'Für Patentanten und Patenonkel 👇', '#taufgeschenk #patenkind'),
    ('Kumpel', [(False, 'Junggesellenabschied steht'), (True, 'Geschenk auch?'), (False, 'nein'), (True, 'Ernsthaft'), (False, 'hast du was?'), (True, 'die Straße wo er nachts immer stand')],
     'Legendär', 'Die Jungs', 'Markier den Kumpel 👇', '#jga #bestefreunde'),
    ('Mia', [(False, 'ich hab Mamas alte Adresse gefunden'), (True, 'wo sie als Kind war?'), (False, 'ja'), (True, 'davon redet sie ständig'), (False, 'nächste Woche hat sie Geburtstag'), (True, 'dann weißt du was zu tun ist')],
     'Ihre Kindheit', 'Für Mama', 'Weißt du, wo deine Mama groß wurde? 👇', '#muttertag #kindheit'),
    ('Verein', [(False, 'Trainer hört auf 😢'), (True, 'nach 15 Jahren'), (False, 'was schenken wir'), (True, 'Trikot?'), (False, 'hat er'), (True, 'die Straße vom Sportplatz')],
     'Unser Platz', 'Danke, Coach', 'Markier deinen Verein 👇', '#verein #trainer'),
    ('Kim', [(False, 'wir haben das Haus!'), (True, 'WIRKLICH'), (False, 'Schlüssel am Ersten'), (True, 'was braucht ihr'), (False, 'alles'), (True, 'fang ich mit der Wand an')],
     'Unser Haus', 'Kim & Sam', 'Markier die neuen Hausbesitzer 👇', '#eigenheim #richtfest'),
    ('Leon', [(False, 'ich hab ihr Geschenk vergessen'), (True, 'wann ist Geburtstag'), (False, 'heute'), (True, 'WANN heute'), (False, 'in 2 Stunden'), (True, 'dann bestell was, das sich lohnt')],
     'Für dich', 'Nina', 'Für alle Last-Minute-Menschen 👇', '#geburtstag #lastminute'),
    ('Emily', [(False, 'Papa zieht ins Heim 😢'), (True, 'oh nein'), (False, 'er vermisst jetzt schon das Haus'), (True, 'nimm es ihm mit'), (False, 'wie denn'), (True, 'als Bild')],
     'Unser Haus', 'Seit 1978', 'Für alle, die ein Zuhause loslassen mussten 👇', '#familie #erinnerung'),
    ('Moritz', [(False, 'erstes Weihnachten mit ihren Eltern'), (True, 'viel Glück'), (False, 'was bring ich mit'), (True, 'Wein?'), (False, 'die trinken nicht'), (True, 'dann ihre Straße')],
     'Familie', 'Fam. Richter', 'Für den ersten Besuch bei den Schwiegereltern 👇', '#schwiegereltern #mitbringsel'),
    ('Clara', [(False, 'mein Bruder wandert aus'), (True, 'WOHIN'), (False, 'Kanada'), (True, 'für immer?'), (False, 'erstmal'), (True, 'dann braucht er ein Stück von hier')],
     'Von hier', 'Paul', 'Für alle, die jemanden weit weg haben 👇', '#auswandern #abschied'),
    ('Niklas', [(False, 'sie sagt ich bin unromantisch'), (True, 'bist du auch'), (False, 'hilf'), (True, 'wo war euer erster Kuss?'), (False, 'Bushaltestelle'), (True, 'perfekt, genau die')],
     'Haltestelle', 'Lara & Niklas', 'Markier jemanden, der Romantik üben muss 👇', '#romantik #paare'),
    ('Sophie', [(False, 'Lehrerin hört auf'), (True, 'Frau Berg??'), (False, 'ja'), (True, 'die ganze Klasse legt zusammen'), (False, 'und dann?'), (True, 'die Straße der Schule')],
     'Unsere Schule', 'Danke, Frau Berg', 'Für die beste Lehrerin 👇', '#lehrergeschenk #abschied'),
    ('David', [(False, 'wir haben uns getrennt... von der alten Wohnung'), (True, 'Schreck!'), (False, 'sorry 😬'), (True, 'und, traurig?'), (False, 'schon ein bisschen'), (True, 'dann häng sie in die neue')],
     'Erste Liebe', 'Unsere alte Wohnung', 'Welche Wohnung vermisst du? 👇', '#umzug #erinnerung'),
    ('Laura', [(False, 'Mama hat alles'), (True, 'wirklich alles'), (False, 'sogar zwei Thermomix'), (True, 'hat sie ihr Geburtshaus?'), (False, 'wie meinst du'), (True, 'als Poster')],
     'Hier geboren', 'Für Mama', 'Schick das, wenn Mama schon alles hat 👇', '#geschenkfürmama #geburtstag'),
    ('Jonas', [(False, 'Opa erzählt wieder von seiner Straße'), (True, 'zum 100. Mal'), (False, 'er wird 80'), (True, 'dann weißt du das Geschenk'), (False, "die gibt's noch?"), (True, 'schau auf die Karte')],
     'Damals', 'Opa Heinz', 'Welche Straße erzählt dein Opa immer? 👇', '#opa #geburtstag'),
    ('Hannah', [(False, 'Büroumzug nächste Woche'), (True, 'endlich'), (False, 'alle heulen ein bisschen'), (True, '12 Jahre halt'), (False, 'was für die neue Wand?'), (True, 'die alte Adresse')],
     'Wo alles begann', 'Unser Team', 'Für Teams, die umziehen 👇', '#büro #team'),
    ('Tim', [(False, 'ich mach ihr Samstag den Antrag'), (True, 'WAAAS'), (False, 'brauch eine Idee'), (True, 'wo habt ihr euch getroffen'), (False, 'im Park'), (True, 'häng den Park auf und frag davor')],
     'Sag Ja', 'Tim & Lea', 'Speicher das für deinen Antrag 👇', '#heiratsantrag #verlobung'),
    ('Marie', [(False, 'Patentante gesucht'), (True, 'häh'), (False, 'will sie überraschen fragen'), (True, 'mit Babyschuhen?'), (False, 'macht jeder'), (True, 'mit der Straße vom Kind')],
     'Unser Wunder', 'Frag mich: Patin?', 'Für die Frage an die Patentante 👇', '#patentante #baby'),
    ('Felix', [(False, 'meine Ex-WG trifft sich'), (True, 'alle 5?'), (False, 'nach 8 Jahren'), (True, 'was bringst du mit'), (False, 'Bier'), (True, 'bring die Adresse mit. gerahmt.')],
     'Zimmer 1 bis 5', 'Die alte WG', 'Markier deine alte WG 👇', '#wg #wiedersehen'),
    ('Nele', [(False, 'Schwester kriegt Schlüssel!'), (True, 'erstes eigenes??'), (False, 'ja'), (True, 'was hat sie schon'), (False, 'eine Matratze'), (True, 'dann wenigstens Kunst')],
     'Mein Reich', 'Nele wohnt hier', 'Für die erste eigene Wohnung 👇', '#erstewohnung #schwester'),
    ('Luca', [(False, 'Stammkneipe macht zu 😢'), (True, 'NEIN'), (False, 'letzter Abend Freitag'), (True, 'Wirt kriegt was'), (False, 'Blumen?'), (True, 'die Ecke, an der er 30 Jahre stand')],
     'Stammtisch', 'Danke, Wirt', 'Welche Kneipe fehlt dir? 👇', '#stammkneipe #kiez'),
    ('Julia', [(False, 'er ist Fußballfan'), (True, 'schal hat er'), (False, 'ja 9'), (True, 'Trikot?'), (False, 'auch'), (True, 'die Straße vom Stadion')],
     'Heimspiel', 'Block 12', 'Markier den größten Fan 👇', '#fussball #geschenkfürihn'),
    ('Max', [(False, 'wir sind jetzt 10 Jahre Freunde'), (True, 'schon??'), (False, 'schenken wir uns was?'), (True, 'peinlich'), (False, 'ein bisschen'), (True, 'die Straße wo du mir aufs Auto gekotzt hast')],
     'Beste Freunde', 'Seit 10 Jahren', 'Schick das deiner ältesten Freundschaft 👇', '#freundschaft #jubiläum'),
    ('Lina', [(False, 'Baby ist da!! 🎉'), (True, 'WIE GEIL'), (False, 'was bringt man mit'), (True, 'Strampler'), (False, 'hat 40'), (True, 'die erste Adresse vom Kind')],
     'Willkommen', 'Mila, 3200 g', 'Für frisch gebackene Eltern 👇', '#geburt #babygeschenk'),
    ('Erik', [(False, 'Hauskredit ist durch'), (True, 'glückwunsch'), (False, '30 Jahre zahlen 😬'), (True, 'dann feiert es wenigstens'), (False, 'wie'), (True, 'häng es auf, noch bevor es abbezahlt ist')],
     'Unseres', 'Na ja, fast', 'Für alle mit frischem Kredit 👇', '#eigenheim #hausbau'),
    ('Amelie', [(False, 'Oma weiß nicht mehr viel'), (True, 'tut mir leid'), (False, 'aber die alte Straße weiß sie noch'), (True, 'jedes Haus?'), (False, 'jedes'), (True, 'dann gib ihr die Straße zurück')],
     'Kindheit', 'Für Oma', 'Welche Straße vergisst man nie? 👇', '#oma #erinnerung'),
]


def chat(nummer, tmp):
    wer, verlauf, titel, namen, text, tags = CHATS[nummer % len(CHATS)]
    d, lat, lon, stadt, strasse, _ = S.ort_laden(nummer + 31, tmp)
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    bild_ = poster(d, a, ["weiss", "schwarz", "salbei", "haeuser"][nummer % 4], tmp)
    mini = bild_.resize((420, round(420 * bild_.height / bild_.width)), Image.LANCZOS)
    stil = ["gruen", "insta", "snap", "gruen_dunkel"][nummer % 4]
    s = U.STILE[stil]
    rund = [(214, 96, 77), (86, 120, 180), (72, 145, 110), (150, 96, 160)][nummer % 4]
    zeiten = [0.0] + [.9 + i * .95 for i in range(len(verlauf) - 1)]  # erste Nachricht steht sofort da
    zeiten = [z * min(1, 6.4 / zeiten[-1]) for z in zeiten]
    antwort = zeiten[-1] + .85  # danach kommt das Posterbild
    ende = max(8.6, antwort + 1.9)

    # eigene Nachrichten werden vorher sichtbar getippt
    tippen, fenster = [], []
    for i, (ich, satz) in enumerate(verlauf):
        if ich and i:
            start = max(zeiten[i - 1] + .1, zeiten[i] - .75)
            schritt = (zeiten[i] - .08 - start) / max(1, len(satz))
            fenster.append((start, zeiten[i], satz, schritt))
            tippen += [start + (k + 1) * schritt for k in range(len(satz))]

    def nachricht(ich, satz, k):
        e = U.blase(s, stil, ich, satz, f"21:{14 + k // 3:02d}")
        if stil == "snap" and not ich:  # Name ueber der Nachricht
            d_ = ImageDraw.Draw(e)
            d_.rectangle([40, 0, 700, 36], fill=(0, 0, 0, 0))
            d_.text((44, 16), wer.upper(), font=U.f(30, "Bold"), fill=s["du"], anchor="lm")
        return e

    blasen = [(z, ich, nachricht(ich, satz, i)) for i, (z, (ich, satz)) in enumerate(zip(zeiten, verlauf))]

    foto = Image.new("RGBA", (B if stil == "snap" else mini.width + 40, mini.height + (64 if stil == "snap" else 20)))
    fd = ImageDraw.Draw(foto)
    if stil == "snap":
        fd.text((44, 16), "ICH", font=U.f(30, "Bold"), fill=s["ich"], anchor="lm")
        fd.rounded_rectangle([44, 42, 52, foto.height - 4], 4, fill=s["ich"])
        foto.paste(mini, (76, 50))
    else:
        fd.rounded_rectangle([10, 0, mini.width + 29, mini.height + 19], 30, fill=s["ich"])
        foto.paste(mini, (20, 10))
    blasen.append((antwort, True, foto))
    blasen.append((antwort + 1.0, False, nachricht(False, "WO hast du das her", 9)))

    def bild(t):
        if t >= ende:
            return schluss_bild(bild_, f"{strasse}, {stadt}", t - ende, s["grund"])
        b = Image.new("RGB", (B, H), s["grund"])
        sicht = [x for x in blasen if t >= x[0]]
        naechste = next((x for x in blasen if x[0] > t), None)
        tippt = bool(naechste) and not naechste[1] and naechste[0] - t < .55
        abstand = [18 if i and sicht[i - 1][1] != x[1] else 6 for i, x in enumerate(sicht)]
        if stil == "snap":
            abstand = [22] * len(sicht)
        hoch = sum(x[2].height + a_ for x, a_ in zip(sicht, abstand)) + (110 if tippt and stil != "snap" else 0)
        y = min(U.OBEN + 90, U.UNTEN - 20 - hoch)
        d_ = ImageDraw.Draw(b)
        d_.text((B / 2, y - 45), "Heute", font=U.f(30, "Medium"), fill=s["leise"], anchor="mm")
        for (z, ich, e), a_ in zip(sicht, abstand):
            y += a_
            k = S.weich((t - z) / .16) if z else 1
            x = 0 if stil == "snap" else B - e.width - 24 if ich else 24
            b.paste(e, (int(x), int(y + (1 - k) * 34)), e)
            y += e.height
        if tippt and stil != "snap":
            d_.rounded_rectangle([34, y + 18, 204, y + 100], 40, fill=s["du"])
            for i in range(3):
                r = 11 + 3 * math.sin(t * 14 - i)
                d_.ellipse([74 + i * 45 - r, y + 59 - r, 74 + i * 45 + r, y + 59 + r], fill=s["leise"])
        getippt, taste = "", ""
        for start, z, satz, schritt in fenster:
            if start <= t < z:
                n = min(len(satz), int((t - start) / schritt))
                getippt, taste = satz[:n], satz[n - 1:n]
        U.tastatur(b, s, stil.split("_")[0], getippt, taste)
        U.kopf(b, s, stil, wer, tippt, rund)
        return b

    bild.ohne_zeile_bis = ende
    bild.poster, bild.vorab = bild_, "Ein Chat, der\nso endete 🥺"
    beschreibung = f"{text} Zuhause-Poster mit Straße und Namen: mellivo.de\n\n#stadtplanposter #chatstory {tags}"
    return bild, beschreibung, zeiten[1:] + [antwort, antwort + 1.0, ende], tippen, f"chat {wer}: {strasse}, {stadt}"


# ---------------------------------------------------------------- Farbwahl
def wahl(nummer, tmp):
    d, lat, lon, stadt, strasse, _ = S.ort_laden(nummer + 57, tmp)
    titel, namen = [("Zuhause", "Mara & Jan"), ("Unser Nest", "Familie Kaya"), ("Angekommen", "Noah"),
                    ("Lieblingsort", "Mila & Ben")][nummer % 4]
    a = Namespace(lat=lat, lon=lon, radius=450, titel=titel, namen=namen, zeile=f"{strasse}  ·  {stadt}")
    bilder = [poster(d, a, f, tmp) for f in ("weiss", "schwarz", "salbei", "haeuser")]
    grund = [(222, 214, 200), (36, 54, 42), (120, 24, 40), (214, 222, 232)][nummer % 4]
    tinte = D_ if S.hell(grund) else W_
    orte = [(320, 660), (740, 660), (320, 1180), (740, 1180)]

    def nummer_(b, i, x, y, r=54):
        d_ = ImageDraw.Draw(b)
        d_.ellipse([x - r, y - r, x + r, y + r], fill=S.TINTE, outline=S.PAPIER, width=4)
        d_.text((x, y), str(i + 1), font=S.schrift(r), fill=W_, anchor="mm")

    def bild(t):
        b = Image.new("RGB", (B, H), grund)
        if t < 3.0 or t >= 8.6:
            s = t if t < 3.0 else t - 8.6
            for i, (x, y) in enumerate(orte):
                k = S.weich((s + .25 - i * .12) / .25) if t < 3.0 else 1
                if k > .05:
                    S.karte(b, bilder[i], int(340 * (.6 + .4 * k)), x, y)
                    nummer_(b, i, x - 150, y - 210)
            S.wort(b, "Welches nimmst du?" if t < 3.0 else "Schreib 1, 2, 3 oder 4 👇".replace(" 👇", ""), 320, 74, tinte, s + .2)
            if t >= 8.6:
                S.wort(b, "ab 24 € · mellivo.de", 1442, 56, W_, s - .3, grund=ROT)
            return b
        i = min(3, int((t - 3.0) / 1.4))
        s = (t - 3.0) - i * 1.4
        k = 1 - (1 - min(1, s / .35)) ** 3
        S.karte(b, bilder[i], int(670 + 22 * s), B / 2 + (1 - k) * 900, 990)
        nummer_(b, i, 150, 340, 68)
        S.wort(b, ["Weiß", "Schwarz", "Salbei", "Mit Häusern"][i], 340, 86, tinte, s + .001)
        return b

    text = (f"1, 2, 3 oder 4? Schreib deine Farbe in die Kommentare 👇 Deine Straße als Poster: mellivo.de\n\n"
            f"#stadtplanposter #wohnideen #wanddeko #{S.stadt_tag(stadt)}")
    return bild, text, [3.0, 4.4, 5.8, 7.2, 8.6], (), f"wahl: {strasse}, {stadt}"


FORMATE = {"quiz": quiz, "chat": chat, "wahl": wahl}
