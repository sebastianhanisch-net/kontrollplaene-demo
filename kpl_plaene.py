"""Erlaubte Pläne und Tage. Ein Plan ist eine Menge von Linien; ein Tag legt je Team höchstens einen Plan fest.

Linienmengen sind Bitmasken (Bit 0 = Linie A). Weil ein Team eine Linie seines Plans auslassen darf, zählt von einem Tag nur, welche Linien
höchstens kontrolliert werden: die Vereinigung der gefahrenen Pläne."""

import kpl_constants as C


def normiere(plaene) -> tuple[str, ...]:
    """Doppelte Pläne einmal, feste Reihenfolge; unbekannte Pläne sind ein Fehler."""
    menge = set(plaene)
    unbekannt = menge - set(C.ALLE_PLAENE)
    if unbekannt:
        raise ValueError(f"unbekannte Pläne: {sorted(unbekannt)}")
    return tuple(p for p in C.ALLE_PLAENE if p in menge)


def aus_text(text: str) -> tuple[str, ...]:
    """Pläne aus der Adresszeile („AB,D“); unbekannte Teile werden übergangen."""
    return normiere(t for t in str(text).split(",") if t in C.ALLE_PLAENE)


def maske(plan: str) -> int:
    return sum(1 << C.LINIEN.index(linie) for linie in plan)


def linien_in(masken) -> list[int]:
    """Nummern der Linien, die in mindestens einem Plan vorkommen."""
    gesamt = 0
    for m in masken:
        gesamt |= m
    return [t for t in range(len(C.LINIEN)) if gesamt >> t & 1]


def tage(masken, teams: int) -> dict[int, tuple]:
    """Alle Tage: Vereinigung -> eine Belegung je Team (Nummer des Plans oder None). Gezeigt wird die erste Belegung in fester Reihenfolge,
    bei der möglichst kein Team leer bleibt."""
    stand = {0: ()}
    for _ in range(teams):
        neu = {}
        for vereinigung, belegung in stand.items():
            for i, m in enumerate(masken):
                neu.setdefault(vereinigung | m, belegung + (i,))
        for vereinigung, belegung in stand.items():
            neu.setdefault(vereinigung, belegung + (None,))
        stand = neu
    return stand


def maximale(vereinigungen) -> list[int]:
    """Nur die Tage, deren Linienmenge in keiner anderen enthalten ist (die übrigen sind nie nötig)."""
    alle = sorted(set(vereinigungen))
    return [a for a in alle if not any(a != b and a | b == b for b in alle)]
