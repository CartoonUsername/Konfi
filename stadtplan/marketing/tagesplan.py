"""Auftraege fuer serie.py aus serie_stand.json: eine bunte Mischung, nie zweimal dieselbe Art hintereinander.

Aufruf: python3 -I tagesplan.py ANZAHL   -> gibt ANZAHL Reel-Auftraege plus je 5 Reels ein foto:N aus und zaehlt den Stand weiter.
"""
import json
import sys
from pathlib import Path

STAND = Path(__file__).resolve().parent / "serie_stand.json"

# Reihenfolge: jedes zweite Reel eine Art mit starkem Einstieg (hooks.py), dazwischen Aufnahmen und Chats
# die neuen Arten aus arten.py sind raus: dem Nutzer sehen die gezeichneten Szenen zu kuenstlich aus (30.12.)
MIX = ["sperre", "clip", "stopp", "chat", "anruf", "clip", "rang", "suche",
       "notiz", "clip", "sperre", "quiz", "stopp", "chat", "anruf", "duell", "rang", "clip"]


def plan(anzahl):
    stand = json.loads(STAND.read_text())
    zeiger = stand.get("zeiger", 0)
    auftraege = []
    for i in range(anzahl):
        art = MIX[(zeiger + i) % len(MIX)]
        auftraege.append(f"{art}:{stand.get(art, 0)}")
        stand[art] = stand.get(art, 0) + 1
        stand["reels"] = stand.get("reels", 0) + 1
        if stand["reels"] % 5 == 0:  # nach je fuenf Reels ein Foto-Beitrag (foto.py)
            auftraege.append(f"foto:{stand.get('foto', 0)}")
            stand["foto"] = stand.get("foto", 0) + 1
    stand["zeiger"] = (zeiger + anzahl) % len(MIX)
    STAND.write_text(json.dumps(stand) + "\n")
    return auftraege


if __name__ == "__main__":
    print(" ".join(plan(int(sys.argv[1]))))
