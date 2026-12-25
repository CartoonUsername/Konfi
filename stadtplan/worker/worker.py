"""Schreibt den RSS-Feed, aus dem Pinterest taeglich neue Bild-Pins holt.

Jeden Tag kommen PRO_TAG Bilder dazu. Kein Zustand noetig: Was im Feed steht,
ergibt sich allein aus Startdatum und heutigem Datum.
"""
import datetime as dt, json, os, shutil, time
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

HIER = Path(__file__).resolve().parent
MARKETING = Path(os.environ.get("MARKETING", HIER.parent / "marketing"))
ZIEL = Path(os.environ.get("ZIEL", HIER / "www"))
SHOP = os.environ.get("SHOP", "https://mellivo.de").rstrip("/")
FEED = os.environ.get("FEED", "https://pins.mellivo.de").rstrip("/")
START = dt.date.fromisoformat(os.environ.get("START", "2026-12-28"))
PRO_TAG = int(os.environ.get("PRO_TAG", "3"))
UHR = (11, 17, 19)  # UTC

def pins():
    """Alle Bild-Pins als (Produkt, Bilddatei, Titel). Jeden Tag zuerst ein Pin aus pins_extra.json
    (Adress-Poster, neue Städte), der Rest aus produkte.json. Muster-Produkte bleiben draußen."""
    produkte = [p for p in json.loads((MARKETING / "produkte.json").read_text())
                if not p["name"].endswith("_muster")]
    alte = [(p, MARKETING / "medien" / f"{p['name']}_{art}.jpg", p[titel])
            for art, titel in (("raum", "kopf"), ("druck", "idee")) for p in produkte]
    neue = [(p, MARKETING.parent / p["datei"], p["titel"])
            for p in json.loads((MARKETING / "pins_extra.json").read_text())]
    alle = []
    while alte or neue:
        alle += neue[:1] + alte[:PRO_TAG - 1]
        neue, alte = neue[1:], alte[PRO_TAG - 1:]
    return alle

def baue(jetzt):
    eintraege = []
    for i, (p, datei, titel) in enumerate(pins()):
        tag, slot = divmod(i, PRO_TAG)
        wann = dt.datetime.combine(START + dt.timedelta(days=tag),
                                   dt.time(UHR[slot % len(UHR)], 10), dt.timezone.utc)
        if wann <= jetzt:
            eintraege.append((wann, p, datei, titel))
    (ZIEL / "medien").mkdir(parents=True, exist_ok=True)
    teile = []
    for wann, p, datei, titel in reversed(eintraege):
        quelle, datei = datei, datei.name
        shutil.copyfile(quelle, ZIEL / "medien" / datei)
        bild = f"{FEED}/medien/{datei}"
        teile.append(
            f"<item><title>{escape(titel + ' | ' + p['ort'])}</title>"
            f"<link>{SHOP}/products/{p['handle']}</link>"
            f"<guid isPermaLink=\"false\">{datei}</guid>"
            f"<pubDate>{format_datetime(wann)}</pubDate>"
            f"<description>{escape(p['text'])}</description>"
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
