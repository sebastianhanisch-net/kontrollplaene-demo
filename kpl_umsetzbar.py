"""Lässt sich JEDER Wunsch der Rechnung mit Plänen fahren?

lambda = größter Anteil, der vom ungünstigsten Wunsch c der Rechnung auf allen Linien zugleich herstellbar ist (1 = jeder Wunsch geht).
Die Menge P der herstellbaren Verteilungen ist nach unten abgeschlossen; ihre Seitenflächen haben die Form a·c <= b mit a >= 0. Also ist
lambda = min(1, min über Seitenflächen von b / max{a·c : c aus der Rechnung mit Plänen}). Der so gefundene ungünstigste Wunsch wird danach
auf zweitem Weg, mit dem Programm über die Tage (kpl_rechnung.mischung), nachgerechnet.

Gleichstandsregel: Seitenflächen in fester Reihenfolge, die erste mit kleinstem lambda zählt; unter deren Wünschen der lexikografisch größte;
Linien, die in der Seitenfläche nicht vorkommen, bekommen Wunsch 0."""

from itertools import permutations

import numpy as np
from scipy.optimize import linprog
from scipy.spatial import ConvexHull

from kpl_plaene import linien_in, maximale, tage
from kpl_rechnung import STELLEN, TOL, lex_groesste, mischung


def seitenflaechen(vereinigungen, linien) -> list[tuple[np.ndarray, float]]:
    """Seitenflächen a·c <= b der Hülle aller Teilmengen der Tage, ohne c >= 0 und c <= 1; in fester Reihenfolge."""
    punkte = set()
    for m in vereinigungen:
        teil = m
        while True:
            punkte.add(teil)
            if teil == 0:
                break
            teil = (teil - 1) & m
    if len(linien) == 1:
        return []
    ecken = np.array([[(p >> t) & 1 for t in linien] for p in sorted(punkte)], dtype=float)
    liste, gesehen = [], set()
    for gleichung in ConvexHull(ecken).equations:
        a, b = gleichung[:-1], -gleichung[-1]
        if a.max() <= 1e-9:                                   # c >= 0
            continue
        s = a.max()
        a, b = np.where(np.abs(a / s) < 1e-9, 0.0, a / s), b / s
        schluessel = tuple(np.round(np.append(a, b), 7))
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        if np.count_nonzero(a) == 1 and b >= 1 - 1e-9:        # c <= 1
            continue
        liste.append((schluessel, a, float(b)))
    return [(a, b) for _, a, b in sorted(liste, key=lambda z: z[0])]


def _rechnung(masken, teams: int, linien):
    """Nebenbedingungen der Rechnung mit Plänen in den Variablen (c je Linie, y je Plan)."""
    d, m = len(linien), len(masken)
    a_ub = np.zeros((d + 1, d + m))
    a_ub[:d, :d] = np.eye(d)
    for j, p in enumerate(masken):
        for i, t in enumerate(linien):
            if p >> t & 1:
                a_ub[i, d + j] = -1.0
    a_ub[d, d:] = 1.0
    b_ub = np.zeros(d + 1)
    b_ub[d] = teams
    return a_ub, b_ub, [(0.0, 1.0)] * d + [(0.0, None)] * m


def engste_flaeche(masken, teams: int):
    """(lambda, (a, höchstes a·c der Rechnung, Lösung) oder None): die Seitenfläche, an der die Rechnung am weitesten übersteht."""
    linien = linien_in(masken)
    a_ub, b_ub, grenzen = _rechnung(masken, teams, linien)
    m = len(masken)
    lam, beste = 1.0, None
    for a, b in seitenflaechen(maximale(tage(masken, teams)), linien):
        ziel = np.append(-a, np.zeros(m))
        res = linprog(ziel, A_ub=a_ub, b_ub=b_ub, bounds=grenzen, method="highs")
        if res.status != 0:
            raise RuntimeError(f"Löser: {res.message}")
        hoch = -res.fun
        if hoch > b + 1e-7 and b / hoch < lam - 1e-9:
            lam, beste = b / hoch, (a, hoch, res.x)
    return float(lam), beste


def pruefe(masken, teams: int) -> tuple[float, dict[int, float] | None]:
    """(lambda, ungünstigster Wunsch je Liniennummer). Bei lambda = 1 gibt es keinen ungünstigen Wunsch (None)."""
    lam, beste = engste_flaeche(masken, teams)
    if beste is None:
        return 1.0, None
    linien = linien_in(masken)
    a_ub, b_ub, grenzen = _rechnung(masken, teams, linien)
    d, m = len(linien), len(masken)
    a, hoch, x = beste
    zeile = np.append(-a, np.zeros(m))
    x = lex_groesste(x, [i for i in range(d) if a[i] > 0], np.vstack([a_ub, zeile]), np.append(b_ub, -(hoch - TOL)), None, None, grenzen)
    wunsch = {t: (round(float(min(max(x[i], 0.0), 1.0)), 6) if a[i] > 0 else 0.0) for i, t in enumerate(linien)}
    mu, _ = mischung(masken, teams, wunsch, regel=False)
    if abs(mu - lam) > 1e-6:
        raise RuntimeError(f"Gegenprobe über die Tage weicht ab: {mu} gegen {lam}")
    return lam, wunsch


def ungerader_ring(paare) -> tuple[int, ...] | None:
    """Kürzester Ring aus ungerade vielen Linien, dessen Nachbarn je ein erlaubtes Linienpaar sind (Masken mit zwei Bits)."""
    kanten = {p for p in paare if bin(p).count("1") == 2}
    for laenge in (3, 5):
        for ring in permutations(range(6), laenge):
            if ring[0] != min(ring) or ring[1] > ring[-1]:
                continue
            if all((1 << ring[i]) | (1 << ring[(i + 1) % laenge]) in kanten for i in range(laenge)):
                return ring
    return None
