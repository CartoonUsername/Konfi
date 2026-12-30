"""Auftraege fuer serie.py aus serie_stand.json: eine bunte Mischung, nie zweimal dieselbe Art hintereinander.

Aufruf: python3 -I tagesplan.py ANZAHL   -> gibt die Auftraege aus und zaehlt den Stand weiter.
"""
import json
import sys
from pathlib import Path

STAND = Path(__file__).resolve().parent / "serie_stand.json"
# je 30 Videos; viertel und schrift seltener, weil es dafuer nur eine begrenzte Zahl Orte gibt
MIX = ["zuhause", "quiz", "chat", "wahl", "zuhause", "viertel", "quiz", "chat", "wahl", "zuhause",
       "quiz", "chat", "wahl", "zuhause", "schrift"] * 2


def plan(anzahl):
    stand = json.loads(STAND.read_text())
    zeiger = stand.get("zeiger", 0)
    auftraege = []
    for i in range(anzahl):
        art = MIX[(zeiger + i) % len(MIX)]
        auftraege.append(f"{art}:{stand[art]}")
        stand[art] += 1
    stand["zeiger"] = (zeiger + anzahl) % len(MIX)
    STAND.write_text(json.dumps(stand) + "\n")
    return auftraege


if __name__ == "__main__":
    print(" ".join(plan(int(sys.argv[1]))))
