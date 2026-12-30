"""Schreibt den RSS-Feed, aus dem Pinterest taeglich neue Bild-Pins holt.

Jeden Tag kommen PRO_TAG Bilder dazu. Kein Zustand noetig: Was im Feed steht,
ergibt sich allein aus Startdatum und heutigem Datum.
"""
import datetime as dt, json, os, re, shutil, time
import urllib.request
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

HIER = Path(__file__).resolve().parent
MARKETING = Path(os.environ.get("MARKETING", HIER.parent / "marketing"))
ZIEL = Path(os.environ.get("ZIEL", HIER / "www"))
SHOP = os.environ.get("SHOP", "https://mellivo.de").rstrip("/")
FEED = os.environ.get("FEED", "https://pins.mellivo.de").rstrip("/")
PRO_TAG = int(os.environ.get("PRO_TAG", "50"))
WECHSEL = dt.date(2026, 12, 30)  # bis hierhin 30 am Tag, damit beim Umstellen kein Rueckstau entsteht
VORHER = 30
NEUESTE = 100  # so viele Einträge stehen im Feed; ältere hat Pinterest längst geholt


def start():
    """Erster Lauf = erster Tag, gemerkt im Zielordner. So kommt nie ein ganzer Rückstau auf einmal."""
    merker = ZIEL / "start.txt"
    if os.environ.get("START"):
        return dt.date.fromisoformat(os.environ["START"])
    if not merker.exists():
        ZIEL.mkdir(parents=True, exist_ok=True)
        merker.write_text(dt.datetime.now(dt.timezone.utc).date().isoformat())
    return dt.date.fromisoformat(merker.read_text().strip())


def uhrzeit(slot, anzahl):
    """anzahl Zeitpunkte gleichmäßig zwischen 7 und 21 Uhr UTC."""
    minuten = 7 * 60 + slot * (14 * 60) // anzahl
    return dt.time(minuten // 60, minuten % 60)


def termin(i, erster):
    """Zeitpunkt des i-ten Pins."""
    tage_vorher = max((WECHSEL - erster).days, 0)
    if i < tage_vorher * VORHER:
        tag, slot = divmod(i, VORHER)
        anzahl = VORHER
    else:
        tag, slot = divmod(i - tage_vorher * VORHER, PRO_TAG)
        tag += tage_vorher
        anzahl = PRO_TAG
    return dt.datetime.combine(erster + dt.timedelta(days=tag), uhrzeit(slot, anzahl), dt.timezone.utc)


def pins():
    """Alle Bild-Pins als (Produkt, Bilddatei, Titel) aus pins_extra.json und produkte.json.
    Muster-Produkte bleiben draußen, weil sie nicht bestellbar sind."""
    produkte = [p for p in json.loads((MARKETING / "produkte.json").read_text())
                if not p["name"].endswith("_muster")]
    alte = [(p, MARKETING / "medien" / f"{p['name']}_{art}.jpg", p[titel])
            for art, titel in (("raum", "kopf"), ("druck", "idee")) for p in produkte]
    neue = [(p, MARKETING.parent / p["datei"], p["titel"])
            for p in json.loads((MARKETING / "pins_extra.json").read_text())]
    for i, pin in enumerate(alte):       # die ersten Fotos zwischen die neuen mischen
        neue.insert(i * 7 + 3, pin)
    mehr = [(p, MARKETING.parent / p["datei"], p["titel"])
            for p in json.loads((MARKETING / "pins_mehr.json").read_text())]
    # erst ab Platz 60 mischen, damit schon veroeffentlichte Pins ihren Platz behalten
    neue, rest = neue[:60], neue[60:]
    while rest or mehr:
        neue += mehr[:2] + rest[:1]
        mehr, rest = mehr[2:], rest[1:]
    return neue

def suchtext(p, titel):
    """Titel und Beschreibung mit den Woertern vorn, nach denen Leute suchen (Ort und Anlass)."""
    if p["handle"] == "zuhause-poster":
        return (f"Persönliches Geschenk: {titel}"[:100],
                p["text"] + " Persönliches Geschenk zum Einzug, zur Hochzeit, zum Jahrestag oder Valentinstag: "
                "Poster mit Adresse, Koordinaten und Namen.")
    viertel, stadt = p["ort"].split(", ", 1)
    art = "Straßennamen-Poster" if p["handle"].startswith("schriftkarte") else "Stadtplan Poster"
    return (f"{stadt} {viertel} {art}: {titel}"[:100],
            f"{art} {viertel} in {stadt}, Wandbild ohne Rahmen ab 34 €. Geschenk zum Einzug, Abschied aus {stadt}, "
            f"zum Geburtstag oder für alle, die {viertel} lieben. {stadt} Deko für die Wohnung.")


def ab_preis(handle, gemerkt):
    """Guenstigster Preis des Produkts in vollen Euro, direkt aus dem Shop. None, wenn der Shop nicht antwortet."""
    if handle not in gemerkt:
        try:
            anfrage = urllib.request.Request(f"{SHOP}/products/{handle}.js", headers={"User-Agent": "feed-worker"})
            with urllib.request.urlopen(anfrage, timeout=15) as antwort:
                gemerkt[handle] = json.load(antwort)["price_min"] // 100
        except (OSError, ValueError, KeyError):
            gemerkt[handle] = None
    return gemerkt[handle]


def mit_preis(text, preis):
    """Ersetzt jedes "ab 34 €" durch den aktuellen Preis."""
    return text if preis is None else re.sub(r"\b([Aa])b \d+ ?€", rf"\1b {preis} €", text)


def baue(jetzt):
    eintraege = []
    erster = start()
    for i, (p, datei, titel) in enumerate(pins()):
        wann = termin(i, erster)
        if wann <= jetzt:
            eintraege.append((wann, p, datei, titel))
    (ZIEL / "medien").mkdir(parents=True, exist_ok=True)
    teile, preise = [], {}
    for wann, p, datei, titel in reversed(eintraege[-NEUESTE:]):
        quelle, datei = datei, datei.name
        shutil.copyfile(quelle, ZIEL / "medien" / datei)
        bild = f"{FEED}/medien/{datei}"
        preis = ab_preis(p["handle"], preise)
        kopf, text = (mit_preis(t, preis) for t in suchtext(p, titel))
        teile.append(
            f"<item><title>{escape(kopf)}</title>"
            f"<link>{SHOP}/products/{p['handle']}</link>"
            f"<guid isPermaLink=\"false\">{datei}</guid>"
            f"<pubDate>{format_datetime(wann)}</pubDate>"
            f"<description>{escape(text)}</description>"
            f"<enclosure url=\"{bild}\" length=\"{quelle.stat().st_size}\" type=\"image/jpeg\"/></item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
           f"<title>Mellivo</title><link>{SHOP}</link>"
           f"<description>Poster aus deinem Viertel</description>{''.join(teile)}</channel></rss>")
    (ZIEL / "feed.neu").write_text(xml, encoding="utf-8")
    (ZIEL / "feed.neu").replace(ZIEL / "feed.xml")
    return len(teile), len(pins())

if __name__ == "__main__":
    while True:
        da, alle = baue(dt.datetime.now(dt.timezone.utc))
        print(f"Feed: {da} von {alle} Pins", flush=True)
        if os.environ.get("EINMAL"):
            break
        time.sleep(900)
