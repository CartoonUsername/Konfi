"""Auftraege fuer serie.py aus serie_stand.json: eine bunte Mischung, nie zweimal dieselbe Art hintereinander.

Aufruf: python3 -I tagesplan.py ANZAHL   -> gibt die Auftraege aus und zaehlt den Stand weiter.
"""
import json
import sys
from pathlib import Path

STAND = Path(__file__).resolve().parent / "serie_stand.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arten import FORMATE as NEU  # noqa: E402

# abwechselnd eine Serien-Art und eine neue Art; viertel und schrift selten, weil es dafuer begrenzt Orte gibt
ALT = ["zuhause", "quiz", "liste", "wand", "chat", "duell", "wahl", "leben", "zuhause", "viertel",
       "quiz", "liste", "wand", "chat", "duell", "wahl", "leben", "schrift"]
MIX = [art for i, neu in enumerate(NEU) for art in (ALT[i % len(ALT)], neu)]


def plan(anzahl):
    stand = json.loads(STAND.read_text())
    zeiger = stand.get("zeiger", 0)
    auftraege = []
    for i in range(anzahl):
        art = MIX[(zeiger + i) % len(MIX)]
        auftraege.append(f"{art}:{stand.get(art, 0)}")
        stand[art] = stand.get(art, 0) + 1
    stand["zeiger"] = (zeiger + anzahl) % len(MIX)
    STAND.write_text(json.dumps(stand) + "\n")
    return auftraege


if __name__ == "__main__":
    print(" ".join(plan(int(sys.argv[1]))))
