"""Straßengeschichten: Woher haben die Straßen im Viertel ihren Namen?

Quelle: OpenStreetMap-Tag name:etymology:wikidata (Namensgeber) + Beschreibung aus Wikidata (CC0).
Nur Straßen, für die OpenStreetMap den Namensgeber kennt. Die Abdeckung ist je nach Stadt sehr unterschiedlich
(Berlin hoch, Hamburg fast null). Darum gilt eine Mindestanzahl: Gibt es zu wenige belegte Geschichten,
bleibt der Block weg, es wird nichts erfunden.
"""
import json
import os
import re
import time

import requests

from daten import CACHE, UA

ENTITY = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"
MIN_GESCHICHTEN = 3
BUERO = re.compile(r"Nr\.|Stadtteil|Ortsteil|Gemeinde|Landkreis|Ortschaft|Verwaltung|Bezirk|Gemarkung|Wohnplatz")


def _entity(qid):
    p = os.path.join(CACHE, f"wd_{qid}.json")
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    for i in range(3):
        try:
            r = requests.get(ENTITY.format(qid), headers={"User-Agent": UA}, timeout=60)
            if r.status_code == 200:
                e = next(iter(r.json()["entities"].values()))  # bei zusammengeführten Einträgen heißt der Schlüssel anders
                slim = {"labels": {k: v for k, v in e.get("labels", {}).items() if k in ("de", "en")},
                        "descriptions": {k: v for k, v in e.get("descriptions", {}).items() if k in ("de", "en")},
                        "claims": {k: e.get("claims", {}).get(k, []) for k in ("P31", "P569", "P570")}}
                with open(p, "w") as f:
                    json.dump(slim, f)
                time.sleep(0.5)
                return slim
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(3 * (i + 1))
    return None


def _jahr(claims):
    try:
        t = claims[0]["mainsnak"]["datavalue"]["value"]["time"]
        m = re.match(r"([+-])(\d+)-", t)
        return int(m.group(2)) * (1 if m.group(1) == "+" else -1)
    except Exception:
        return None


def _kurz(text, n=62):
    text = re.split(r";(?![^()]*\))", text)[0].strip()  # am ersten Semikolon außerhalb von Klammern trennen
    text = re.sub(r"\s*\(\d{3,4}\s*[–-]\s*\d{3,4}\)\s*$", "", text)  # doppelte Lebensdaten raus
    if len(text) > n:
        cut = text[:n]
        i = cut.rfind(",")
        text = cut[:i] if i > 20 else cut.rsplit(" ", 1)[0] + "…"
    if text.count("(") > text.count(")"):  # keine offene Klammer stehen lassen
        text = text[:text.rfind("(")].rstrip(" ,;")
    return text


def geschichte(qid):
    e = _entity(qid)
    if not e:
        return None
    de = e["labels"].get("de", {}).get("value")
    desc = e["descriptions"].get("de", {}).get("value")
    if not de or not desc:
        return None
    mensch = any(c.get("mainsnak", {}).get("datavalue", {}).get("value", {}).get("id") == "Q5" for c in e["claims"].get("P31", []))
    jahre = ""
    if mensch:
        b, t = _jahr(e["claims"].get("P569", [])), _jahr(e["claims"].get("P570", []))
        if b and t:
            jahre = f" ({b}–{t})"
        elif b:
            jahre = f" (*{b})"
    if not mensch and BUERO.search(desc):
        return None  # Behördenbeschreibung, taugt nicht als Geschichte
    text = f"{de}{jahre}, {_kurz(desc)}" if mensch else f"benannt nach {de}, {_kurz(desc)}"
    return {"mensch": mensch, "text": text}


def auswaehlen(roads_mm_laenge, anzahl=3):
    """roads_mm_laenge: Liste (name, qid, sichtbare Länge). Gibt bis zu `anzahl` Geschichten zurück oder []."""
    best = {}
    for name, qid, laenge in roads_mm_laenge:
        if not name or not qid:
            continue
        b = best.setdefault((name, qid), 0)
        best[(name, qid)] = b + laenge
    kandidaten = sorted(best.items(), key=lambda kv: -kv[1])[:16]
    menschen, orte, gesehen = [], [], set()
    for (name, qid), _ in kandidaten:
        if qid in gesehen:
            continue
        g = geschichte(qid)
        if not g:
            continue
        gesehen.add(qid)
        (menschen if g["mensch"] else orte).append({"strasse": name, "text": g["text"], "mensch": g["mensch"]})
    out = (menschen + orte)[:anzahl]
    return out if len(out) >= MIN_GESCHICHTEN else []
