#!/usr/bin/env python3
"""Aus katalog.json: Wandbilder und die Produktdaten für Shopify (produkte.json)."""
import html
import json
import os

from mockup import mockup

K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "katalog")
LOOK = {"papier": ("eiche", "warm"), "salbei": ("weiss", "salbei"), "nacht": ("schwarz", "greige"),
        "tinte": ("eiche", "warm"), "terracotta": ("nuss", "rosa"), "blaupause": ("schwarz", "greige")}
RAW = "https://raw.githubusercontent.com/CartoonUsername/Konfi/claude/polsia-anfrage-wbpscs/stadtplan/katalog/"
PREISE = [("30x40", "30 × 40 cm", "34.00"), ("50x70", "50 × 70 cm", "49.00"), ("70x100", "70 × 100 cm", "79.00")]


def zahl(x):
    return str(x).replace(".", ",")


def beschreibung(m):
    t = html.escape(m["titel"])
    f = m.get("fakten") or {}
    out = [f"<p>{t} als Stadtplan-Poster im Stil {m['stil'].capitalize()}. Straßennamen stehen direkt an den Straßen"
           + (", das Viertel ist hervorgehoben." if f else ".") + "</p>"]
    if f:
        out.append(f"<p>{t} in Zahlen: {zahl(f['flaeche_km2'])} km², {f['strassen']} benannte Straßen. "
                   f"Längste Straße im Viertel: {html.escape(f['laengste_strasse'])}.</p>")
    if m.get("geschichten"):
        li = "".join(f"<li><strong>{html.escape(g['strasse'])}:</strong> {html.escape(g['text'])}</li>" for g in m["geschichten"])
        out.append(f"<h3>Woher die Straßen ihre Namen haben</h3><ul>{li}</ul>")
    out.append("<ul><li>Drei Größen, Lieferung ohne Rahmen</li><li>Wird auf Bestellung für dich gedruckt</li>"
               "<li>Kartendaten © OpenStreetMap-Mitwirkende</li></ul>")
    return "".join(out)


def main():
    k = json.load(open(os.path.join(K, "katalog.json")))
    produkte = []
    for key, m in k.items():
        ort, fmt = key.split("|")
        if fmt != "50x70":
            continue
        stadt = ort.split(", ")[1]
        vorschau = m["dateien"]["vorschau"]
        wand = vorschau.replace("_vorschau.jpg", "_mockup.jpg")
        mockup(os.path.join(K, vorschau), os.path.join(K, wand), *LOOK[m["stil"]])
        handle = "stadtplan-poster-" + vorschau.split("_")[0] + "-" + vorschau.split("_")[1]
        titel = f"Stadtplan-Poster {m['titel']}, {stadt}"
        varianten = [{"optionValues": [{"optionName": "Größe", "name": name}], "price": preis,
                      "sku": f"KK-{vorschau.split('_')[0]}-{f}".upper(), "inventoryPolicy": "CONTINUE",
                      "inventoryItem": {"tracked": False, "requiresShipping": True}} for f, name, preis in PREISE]
        produkte.append({"title": titel, "handle": handle, "status": "DRAFT", "vendor": "Kiezkarte",
                         "productType": "Poster", "tags": ["Stadtplan-Poster", stadt],
                         "descriptionHtml": beschreibung(m),
                         "seo": {"title": f"{titel} mit Straßennamen",
                                 "description": f"Stadtplan-Poster von {m['titel']} in {stadt} mit Straßennamen direkt an den Straßen. In drei Größen, auf Bestellung gedruckt."},
                         "productOptions": [{"name": "Größe", "values": [{"name": n} for _, n, _ in PREISE]}],
                         "variants": varianten,
                         "files": [{"originalSource": RAW + wand, "alt": f"{titel} gerahmt an der Wand", "contentType": "IMAGE"},
                                   {"originalSource": RAW + vorschau, "alt": f"{titel}, Vorschau", "contentType": "IMAGE"}]})
    json.dump(produkte, open(os.path.join(K, "produkte.json"), "w"), ensure_ascii=False, indent=1)
    print(len(produkte), "Produkte")


if __name__ == "__main__":
    main()
