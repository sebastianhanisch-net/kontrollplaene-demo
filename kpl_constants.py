"""Konstanten: Linien, erlaubte Pläne, Vorgaben, Presets und Farben."""

from itertools import combinations

LINIEN = "ABCDEF"
# Alle wählbaren Pläne in fester Reihenfolge: erst die sechs einzelnen Linien, dann die 15 Linienpaare.
ALLE_PLAENE = tuple(LINIEN) + tuple(a + b for a, b in combinations(LINIEN, 2))
TEAMS_WAHL = (2, 3)
DEFAULT_TEAMS = 2

# Vorgabe: Kürzel -> (Name, erlaubte Pläne je Team, Zahl der Teams, Zahl der Linien, Lage der Kreise im Bild)
VORGABEN = {
    "dreieck": (
        "Dreieck plus Linie", ("D", "AB", "AC", "BC"), 2, 4,
        {"A": (0.0, 0.0), "B": (2.0, 0.0), "C": (1.0, 1.6), "D": (3.6, 0.8)},
    ),
    "zwei": (
        "Zwei Dreiecke (Korzhyk u. a.)", ("AB", "AC", "BC", "DE", "DF", "EF"), 3, 6,
        {"A": (0.0, 0.0), "B": (2.0, 0.0), "C": (1.0, 1.6), "D": (3.5, 0.0), "E": (5.5, 0.0), "F": (4.5, 1.6)},
    ),
    "bloecke": (
        "Schichtblöcke AB, BC, CD, DE", ("AB", "BC", "CD", "DE"), 2, 5,
        {"A": (0.0, 0.0), "B": (1.0, 1.0), "C": (2.0, 0.0), "D": (3.0, 1.0), "E": (4.0, 0.0)},
    ),
    "einzeln": (
        "Jede Linie einzeln", ("A", "B", "C", "D"), 2, 4,
        {"A": (0.0, 0.0), "B": (1.0, 1.0), "C": (2.0, 0.0), "D": (3.0, 1.0)},
    ),
}
DEFAULT_VORGABE = "dreieck"

# Lage der sechs Linien im Baukasten (Sechseck)
SECHSECK = {"A": (-0.6, 1.0), "B": (0.6, 1.0), "C": (1.2, 0.0), "D": (0.6, -1.0), "E": (-0.6, -1.0), "F": (-1.2, 0.0)}

PRESET_NAMEN = {kuerzel: name for kuerzel, (name, *_) in VORGABEN.items()}
PRESETS = {name: {"v": kuerzel, "p": plaene, "t": teams} for kuerzel, (name, plaene, teams, _n, _lage) in VORGABEN.items()}
PRESET_HELP = {
    "Dreieck plus Linie": "Vier Linien, zwei Teams, erlaubt sind AB, BC, AC und D: versprochen 80 %, möglich 75 % je Linie.",
    "Zwei Dreiecke (Korzhyk u. a.)": "Sechs Linien, drei Teams, zwei Dreiecke aus Plänen: versprochen 100 %, möglich 83,3 % je Linie.",
    "Schichtblöcke AB, BC, CD, DE": "Fünf Linien, zwei Teams, Pläne aus Nachbarlinien: versprochen und möglich sind gleich.",
    "Jede Linie einzeln": "Vier Linien, zwei Teams, jeder Plan ist eine Linie: versprochen und möglich sind gleich.",
}

COLOR_KNOTEN = "#e6f0ee"
COLOR_KNOTEN_RAND = "#2F6B65"
COLOR_KNOTEN_LEER = "#dddddd"
COLOR_TEXT = "#14201f"
COLOR_PLAN = "rgba(128,128,128,0.75)"
COLOR_RING = "#e08a1e"
