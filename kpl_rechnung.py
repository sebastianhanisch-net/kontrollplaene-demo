"""Die beiden Rechnungen als lineare Programme (HiGHS).

Rechnung mit Plänen: Gewicht y je Plan (über alle Teams summiert), Summe höchstens so groß wie die Zahl der Teams; die Kontrollwahrscheinlichkeit
einer Linie ist höchstens die Summe der Gewichte ihrer Pläne und höchstens 1. Wahrheit: Anteile x je Tag, Summe 1.

Jeder ausgegebene Anteil wird aus der gefundenen Mischung nachgerechnet, nicht aus dem Zielwert des Lösers übernommen. Gibt es mehrere gleich gute
Lösungen, gilt eine feste Regel: in fester Reihenfolge jeweils die größte Variable (lexikografisch)."""

import numpy as np
from scipy.optimize import linprog

from kpl_plaene import linien_in, maximale, tage

TOL = 1e-9
STELLEN = 7          # ausgegebene Anteile auf diese Stellen gerundet (Löserrauschen)


def _loese(ziel, **kw):
    res = linprog(ziel, method="highs", **kw)
    if res.status != 0:
        raise RuntimeError(f"Löser: {res.message}")
    return res


def lex_groesste(x0, reihenfolge, a_ub, b_ub, a_eq, b_eq, bounds):
    """Unter allen zulässigen Lösungen die lexikografisch größte bezüglich `reihenfolge` (je Variable maximieren, dann festhalten)."""
    x = np.array(x0, dtype=float)
    grenzen = list(bounds)
    for j in reihenfolge:
        ziel = np.zeros(len(x))
        ziel[j] = -1.0
        x = _loese(ziel, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=grenzen).x
        fest = max(x[j] - TOL, 0.0)
        hi = grenzen[j][1]
        grenzen[j] = (fest if hi is None else min(fest, hi), hi)
    return x


def deckung(vereinigungen, anteile, linien) -> list[float]:
    """Anteil der Tage, an denen jede Linie kontrolliert wird."""
    return [float(sum(a for d, a in zip(vereinigungen, anteile) if d >> t & 1)) for t in linien]


def versprochen(masken, teams: int) -> tuple[float, list[float]]:
    """Größter gleicher Anteil für alle abgedeckten Linien laut der Rechnung mit Plänen; dazu die Gewichte je Plan."""
    linien = linien_in(masken)
    m = len(masken)
    a_ub = np.zeros((len(linien) + 1, m + 1))
    for i, t in enumerate(linien):
        a_ub[i, :m] = [-1.0 if p >> t & 1 else 0.0 for p in masken]
        a_ub[i, m] = 1.0
    a_ub[-1, :m] = 1.0
    b_ub = np.zeros(len(linien) + 1)
    b_ub[-1] = teams
    grenzen = [(0.0, None)] * m + [(0.0, 1.0)]
    ziel = np.zeros(m + 1)
    ziel[m] = -1.0
    x = _loese(ziel, A_ub=a_ub, b_ub=b_ub, bounds=grenzen).x
    grenzen[m] = (x[m] - TOL, 1.0)
    x = lex_groesste(x, range(m), a_ub, b_ub, None, None, grenzen)
    y = [round(max(float(v), 0.0), STELLEN) for v in x[:m]]
    hoehe = min(min(1.0, sum(y[j] for j, p in enumerate(masken) if p >> t & 1)) for t in linien)
    return round(float(hoehe), STELLEN), y


def mischung(masken, teams: int, ziel_je_linie: dict[int, float], regel: bool = True):
    """Größtes mu (höchstens 1), sodass mu mal Wunsch durch eine Mischung von Tagen erreicht wird.

    Gibt (mu, [(Belegung, Vereinigung, Anteil)]) zurück; mu ist aus der Mischung nachgerechnet. `regel=False` spart die feste Gleichstandsregel."""
    alle = tage(masken, teams)
    tagliste = maximale(alle)
    linien = [t for t, c in ziel_je_linie.items() if c > TOL]
    n = len(tagliste)
    a_ub = np.zeros((len(linien), n + 1))
    for i, t in enumerate(linien):
        a_ub[i, :n] = [-1.0 if d >> t & 1 else 0.0 for d in tagliste]
        a_ub[i, n] = ziel_je_linie[t]
    b_ub = np.zeros(len(linien))
    a_eq = np.zeros((1, n + 1))
    a_eq[0, :n] = 1.0
    grenzen = [(0.0, None)] * n + [(0.0, 1.0)]
    ziel = np.zeros(n + 1)
    ziel[n] = -1.0
    x = _loese(ziel, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=[1.0], bounds=grenzen).x
    if regel:
        grenzen[n] = (x[n] - TOL, 1.0)
        x = lex_groesste(x, range(n), a_ub, b_ub, a_eq, [1.0], grenzen)
    anteile = np.where(x[:n] > 1e-7, x[:n], 0.0)
    anteile = anteile / anteile.sum()
    erreicht = deckung(tagliste, anteile, linien)
    mu = min(1.0, min(e / ziel_je_linie[t] for e, t in zip(erreicht, linien)))
    liste = [(alle[d], d, float(a)) for d, a in zip(tagliste, anteile) if a > 0]
    liste.sort(key=lambda z: (-round(z[2], 6), tuple(len(masken) if i is None else i for i in z[0])))
    return round(float(mu), STELLEN), liste


def moeglich(masken, teams: int):
    """Größter gleicher Anteil, den eine Folge von Tagen allen abgedeckten Linien zugleich gibt, mit der Mischung der Tage."""
    return mischung(masken, teams, {t: 1.0 for t in linien_in(masken)})
