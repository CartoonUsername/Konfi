"""Ausschnitte aus dem 3D-Mesh NRW (I3S/SLPK, fotorealistisch) holen, ohne die ganze Datei zu laden.
SLPK ist ein unkomprimiertes ZIP mit Hash-Index am Ende; einzelne Teile kommen per HTTP-Range."""
import gzip
import io
import json
import os
import struct
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASIS = "https://www.opengeodata.nrw.de/produkte/geobasis/lusat/akt/3dmesh/3dmesh/"


class Slpk:
    def __init__(self, name, cache):
        self.url, self.cache = BASIS + name, cache
        os.makedirs(cache, exist_ok=True)
        self.index = self._index()

    def bereich(self, von, bis):
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={von}-{bis}", "User-Agent": "Kiezkarte-Generator/0.1"})
        for versuch in range(4):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return r.read()
            except OSError:
                if versuch == 3:
                    raise

    def _index(self):
        """Inhaltsverzeichnis des ZIP (ca. 140 MB) einmal laden: Pfad -> Position."""
        f = os.path.join(self.cache, "verzeichnis.bin")
        if not os.path.exists(f):
            req = urllib.request.Request(self.url, method="HEAD")
            groesse = int(urllib.request.urlopen(req, timeout=60).headers["Content-Length"])
            ende = self.bereich(groesse - 70000, groesse - 1)
            z64 = ende.rfind(b"PK\x06\x06")
            anzahl, laenge, start = struct.unpack("<QQQ", ende[z64 + 32:z64 + 56])
            print(f"lade Inhaltsverzeichnis: {anzahl} Einträge, {laenge / 1e6:.0f} MB", flush=True)
            stueck = 8_000_000
            with ThreadPoolExecutor(6) as p, open(f + ".teil", "wb") as out:
                for d in p.map(lambda o: self.bereich(start + o, start + min(o + stueck, laenge) - 1), range(0, laenge, stueck)):
                    out.write(d)
            os.replace(f + ".teil", f)
        with open(f, "rb") as fh:
            roh = fh.read()
        index, i = {}, 0
        while roh[i:i + 4] == b"PK\x01\x02":
            csize, usize, n, e, k = struct.unpack_from("<IIHHH", roh, i + 20)
            off = struct.unpack_from("<I", roh, i + 42)[0]
            if off == 0xFFFFFFFF:
                x, j = roh[i + 46 + n:i + 46 + n + e], 0
                while j < len(x):
                    kennung, lg = struct.unpack_from("<HH", x, j)
                    if kennung == 1:
                        vor = 8 * ((usize == 0xFFFFFFFF) + (csize == 0xFFFFFFFF))
                        off = struct.unpack_from("<Q", x, j + 4 + vor)[0]
                    j += 4 + lg
            index[roh[i + 46:i + 46 + n].decode()] = off
            i += 46 + n + e + k
        return index

    def _eintrag(self, offset):
        kopf = self.bereich(offset, offset + 30 + 600 - 1)
        methode, = struct.unpack("<H", kopf[8:10])
        csize, usize, n, e = struct.unpack("<IIHH", kopf[18:30])
        if csize == 0xFFFFFFFF:
            extra = kopf[30 + n:30 + n + e]
            i = 0
            while i < len(extra):
                kennung, laenge = struct.unpack("<HH", extra[i:i + 4])
                if kennung == 1:
                    csize = struct.unpack("<Q", extra[i + 12:i + 20])[0]
                i += 4 + laenge
        assert methode == 0
        start = offset + 30 + n + e
        if start + csize <= offset + len(kopf):
            return kopf[start - offset:start - offset + csize]
        return self.bereich(start, start + csize - 1)

    def lesen(self, pfad):
        """Datei aus dem Paket, entpackt; None wenn es sie nicht gibt."""
        off = self.index.get(pfad)
        if off is None:
            return None
        d = self._eintrag(off)
        return gzip.decompress(d) if d[:2] == b"\x1f\x8b" else d

    def json(self, pfad):
        d = self.lesen(pfad)
        return None if d is None else json.loads(d)

    def viele(self, pfade):
        with ThreadPoolExecutor(8) as p:
            return list(p.map(self.lesen, pfade))
