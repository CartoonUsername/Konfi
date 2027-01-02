"""Stile, Formate und Strassenklassen für den Kartengenerator."""

# Formate in cm (Breite x Höhe, Hochformat)
FORMATE = {
    "21x30": (21, 30), "30x40": (30, 40), "40x50": (40, 50), "50x70": (50, 70),
    "60x90": (60, 90), "70x100": (70, 100), "A3": (29.7, 42), "A2": (42, 59.4),
}

# Strassenklassen: Zeichenreihenfolge (unten -> oben), Gruppe, reale Breite in Metern, Mindestbreite in mm (bei 50 cm Breite)
HW_ORDER = ["steps", "footway", "path", "track", "cycleway", "service", "pedestrian", "living_street",
            "residential", "unclassified", "tertiary", "secondary", "primary", "trunk", "motorway"]
HW_GROUP = {"motorway": "major", "trunk": "major", "primary": "major", "secondary": "sec", "tertiary": "sec",
            "unclassified": "minor", "residential": "minor", "living_street": "minor", "pedestrian": "minor",
            "service": "minor", "cycleway": "path", "footway": "path", "path": "path", "track": "path", "steps": "path"}
HW_REAL = {"motorway": 18, "trunk": 16, "primary": 14, "secondary": 12, "tertiary": 10, "unclassified": 8,
           "residential": 8, "living_street": 7, "pedestrian": 6, "service": 4, "cycleway": 2.5,
           "footway": 1.8, "path": 1.5, "track": 2.5, "steps": 1.8}
HW_MIN = {"motorway": 1.5, "trunk": 1.4, "primary": 1.2, "secondary": 1.0, "tertiary": 0.8, "unclassified": 0.6,
          "residential": 0.55, "living_street": 0.5, "pedestrian": 0.45, "service": 0.28, "cycleway": 0.22,
          "footway": 0.18, "path": 0.16, "track": 0.2, "steps": 0.16}
# Welche Strassen bekommen einen Namen auf der Karte
LABEL_HW = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential",
            "living_street", "pedestrian"}

# Stile. "linie": Strassen als feine Linien, "flaeche": Strassen als Flächen mit Rand.
STILE = {
    "papier": dict(
        name="Papier", art="linie", wmul=0.42, bg="#F5EFE3", land="#F5EFE3", green="#D8E0C2", water="#B9D1D8",
        build="#E9DECB", casing=None, major="#3A2E29", sec="#54463F", minor="#6E5F56", path="#A89C8F",
        rail="#8E8279", label="#2B221E", halo="#F5EFE3", title="#2B221E", sub="#B5654A", accent="#B5654A",
        muted="#7B6D63", frame="#2B221E", dim=0.42, title_font="Cormorant Garamond", title_bold=True,
        body_font="Montserrat", serif_italic="Cormorant Garamond", label_font="Montserrat", label_bold=False),
    "nacht": dict(
        name="Nacht", art="linie", wmul=0.5, bg="#0F1B2D", land="#0F1B2D", green="#14283A", water="#1C3B57",
        build="#16263A", casing=None, major="#EBC77C", sec="#CDB583", minor="#A7B1C2", path="#5E6E86",
        rail="#6F7F96", label="#F4EEDD", halo="#0F1B2D", title="#F2EBD9", sub="#EBC77C", accent="#EBC77C",
        muted="#93A0B5", frame="#EBC77C", dim=0.45, title_font="Italiana", title_bold=False,
        body_font="Montserrat", serif_italic="Cormorant Garamond", label_font="Montserrat", label_bold=False),
    "salbei": dict(
        name="Salbei", art="flaeche", wmul=0.92, bg="#E9EDDF", land="#E4EAD6", green="#BFD0A3", water="#97BBC3",
        build="#D3DCC2", casing="#9FAE8C", major="#FFFFFF", sec="#FFFFFF", minor="#FFFFFF", path="#F6F8F0",
        rail="#9AA68C", label="#33442E", halo="#FFFFFF", title="#2F3D2B", sub="#6F8450", accent="#6F8450",
        muted="#71806A", frame="#2F3D2B", dim=0.42, title_font="Jost", title_bold=True,
        body_font="Jost", serif_italic="Cormorant Garamond", label_font="Jost", label_bold=False),
    "tinte": dict(
        name="Tinte", art="linie", wmul=0.4, bg="#FFFFFF", land="#FFFFFF", green=None, water="#E3ECF0",
        build=None, casing=None, major="#111111", sec="#1E1E1E", minor="#2A2A2A", path="#8A8A8A",
        rail="#6E6E6E", label="#111111", halo="#FFFFFF", title="#111111", sub="#C2362B", accent="#C2362B",
        muted="#6A6A6A", frame="#111111", dim=0.45, title_font="IBM Plex Sans", title_bold=True,
        body_font="IBM Plex Sans", serif_italic="Libre Baskerville", label_font="IBM Plex Sans", label_bold=False),
    "terracotta": dict(
        name="Terracotta", art="linie", wmul=0.44, bg="#F7E3D3", land="#F7E3D3", green="#EBCDA9", water="#CFA391",
        build="#F1D2BB", casing=None, major="#6F2A37", sec="#8A4251", minor="#A2606C", path="#C39AA0",
        rail="#A2606C", label="#5A1F2B", halo="#F7E3D3", title="#5A1F2B", sub="#C9604B", accent="#C9604B",
        muted="#9A6A66", frame="#5A1F2B", dim=0.42, title_font="DM Serif Display", title_bold=False,
        body_font="Montserrat", serif_italic="DM Serif Display", label_font="Montserrat", label_bold=False),
    "blaupause": dict(
        name="Blaupause", art="linie", wmul=0.5, bg="#12356B", land="#12356B", green="#17408080", water="#0D2A57",
        build="#184A8C", casing=None, major="#FFFFFF", sec="#E4ECFA", minor="#BFD0EE", path="#7F9BCB",
        rail="#8FA9D6", label="#FFFFFF", halo="#12356B", title="#FFFFFF", sub="#FFD35C", accent="#FFD35C",
        muted="#9DB4DD", frame="#FFFFFF", dim=0.45, title_font="IBM Plex Sans", title_bold=True,
        body_font="IBM Plex Sans", serif_italic="Libre Baskerville", label_font="IBM Plex Sans", label_bold=False,
        grid=True),
}
