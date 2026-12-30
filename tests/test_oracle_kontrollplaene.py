"""Orakel: ein zweiter Rechenweg, der die Kernmodule nicht benutzt.

1. LP über ALLE Tage (Aufzählung je Team ein Plan oder keiner) gegen „versprochen“ und „möglich“ der App.
2. lambda aus zwei Richtungen: der gezeigte Wunsch erreicht im eigenen Tage-LP genau lambda, und kein gezogener Wunsch der Rechnung mit Plänen
   liegt darunter.
3. Die Zählungen für 4 Linien (Paare und einzelne) und 5 Linien (Paare) mit den Seitenflächen aus der Eckenaufzählung des Gegenpolyeders
   {a >= 0 : a·Tag <= 1} statt aus der konvexen Hülle."""

from itertools import combinations, permutations, product

import numpy as np
import pytest
from scipy.optimize import linprog

import kpl_evaluation as ev
import kpl_rng

LINIEN = "ABCDEF"
ALLE = list(LINIEN) + [a + b for a, b in combinations(LINIEN, 2)]


def _tage(plaene, teams):
    return sorted({frozenset("".join(w)) for w in product([""] + list(plaene), repeat=teams)}, key=sorted)


def _max_mu(tage, ziel):
    """Größtes mu <= 1 mit mu * ziel <= Mischung der Tage."""
    linien = [t for t, c in ziel.items() if c > 1e-9]
    n = len(tage)
    a = np.array([[-1.0 if t in d else 0.0 for d in tage] + [ziel[t]] for t in linien])
    res = linprog(np.r_[np.zeros(n), -1.0], A_ub=a, b_ub=np.zeros(len(linien)), A_eq=np.r_[np.ones(n), 0.0][None, :], b_eq=[1.0],
                  bounds=[(0, None)] * n + [(0, 1)], method="highs")
    assert res.status == 0
    return float(res.x[n])


def _versprochen(plaene, teams):
    linien = sorted({t for p in plaene for t in p})
    m = len(plaene)
    a = [[-1.0 if t in p else 0.0 for p in plaene] + [1.0] for t in linien] + [[1.0] * m + [0.0]]
    res = linprog(np.r_[np.zeros(m), -1.0], A_ub=a, b_ub=[0.0] * len(linien) + [teams], bounds=[(0, None)] * m + [(0, 1)], method="highs")
    return float(res.x[m]), linien


def _zufallslisten(anzahl):
    rng = kpl_rng.SplitMix64(20261230)
    for _ in range(anzahl):
        liste = list(ALLE)
        rng.shuffle(liste)
        yield liste[: 1 + rng.below(9)], 2 + rng.below(2), rng


def test_versprochen_moeglich_und_lambda_gegen_das_lp_ueber_alle_tage():
    fehlschlaege = 0
    for plaene, teams, rng in _zufallslisten(25):
        a = ev.analyse(plaene, teams)
        h, linien = _versprochen(plaene, teams)
        tage = _tage(plaene, teams)
        assert a.versprochen == pytest.approx(h, abs=1e-6), plaene
        assert a.moeglich == pytest.approx(_max_mu(tage, {t: 1.0 for t in linien}), abs=1e-6), plaene
        # gezeigte Mischung: die Belegungen sind erlaubt, die Anteile ergeben 1 und decken den möglichen Anteil
        assert sum(anteil for *_, anteil in a.tage) == pytest.approx(1.0, abs=1e-6)
        for belegung, gedeckt, _ in a.tage:
            assert all(p == "–" or p in plaene for p in belegung)
            assert frozenset(gedeckt) in tage
        for t in linien:
            assert sum(anteil for _, gedeckt, anteil in a.tage if t in gedeckt) >= a.moeglich - 1e-6
        if a.wunsch is not None:
            fehlschlaege += 1
            assert _max_mu(tage, a.wunsch) == pytest.approx(a.lam, abs=1e-5), plaene
    assert fehlschlaege >= 2                                            # die Stichprobe enthält echte Fehlschläge


def test_kein_gezogener_wunsch_liegt_unter_lambda():
    listen = [(("D", "AB", "AC", "BC"), 2), (("AB", "AC", "BC", "DE", "DF", "EF"), 3), (("AB", "CF", "DE", "DF", "EF"), 2)]
    rng = kpl_rng.SplitMix64(7)
    for plaene, teams in listen:
        a = ev.analyse(plaene, teams)
        tage = _tage(plaene, teams)
        linien = sorted({t for p in plaene for t in p})
        for _ in range(25):
            gewichte = [rng.random() ** 2 for _ in plaene]
            skala = teams / sum(gewichte)
            wunsch = {t: min(1.0, skala * sum(w for w, p in zip(gewichte, plaene) if t in p)) for t in linien}
            assert _max_mu(tage, wunsch) >= a.lam - 1e-6, (plaene, wunsch)


def _ecken(tage, linien):
    """Ecken von {a >= 0 : Summe von a über jeden Tag <= 1}: jede Wahl von d aktiven Bedingungen lösen."""
    d = len(linien)
    maximal = [s for s in tage if not any(s < o for o in tage)]
    zeilen = np.array([[1.0 if t in s else 0.0 for t in linien] for s in maximal] + [list(-e) for e in np.eye(d)])
    rechts = np.r_[np.ones(len(maximal)), np.zeros(d)]
    wahl = np.array(list(combinations(range(len(zeilen)), d)))
    m = zeilen[wahl]
    gut = np.abs(np.linalg.det(m)) > 1e-9
    loesung = np.linalg.solve(m[gut], rechts[wahl][gut][..., None])[..., 0]
    zulaessig = loesung[np.all(loesung @ zeilen.T <= rechts + 1e-9, axis=1)]
    return np.unique(np.round(zulaessig, 9), axis=0)


def _scheitert(plaene, teams):
    linien = sorted({t for p in plaene for t in p})
    m, d = len(plaene), len(linien)
    a_ub = np.zeros((d + 1, d + m))
    a_ub[:d, :d] = np.eye(d)
    for i, t in enumerate(linien):
        a_ub[i, d:] = [-1.0 if t in p else 0.0 for p in plaene]
    a_ub[d, d:] = 1.0
    ecken = _ecken(_tage(plaene, teams), linien)
    ecken = ecken[(ecken > 1e-9).sum(axis=1) >= 2]                      # eine einzelne Linie kann nicht scheitern
    ecken = [a for a in ecken if not any(np.all(a <= b + 1e-9) and np.any(a < b - 1e-9) for b in ecken)]
    for a in ecken:
        res = linprog(np.r_[-a, np.zeros(m)], A_ub=a_ub, b_ub=np.r_[np.zeros(d), teams], bounds=[(0, 1)] * d + [(0, None)] * m, method="highs")
        if -res.fun > 1 + 1e-7:
            return True
    return False


def _zaehlen(n, plaene, teams):
    """Anzahl der (beschrifteten) Listen, die scheitern; gerechnet wird je Form bis auf Umbenennung einmal."""
    index = {p: i for i, p in enumerate(plaene)}
    abbildungen = [
        [index["".join(sorted(LINIEN[perm[LINIEN.index(t)]] for t in p))] for p in plaene] for perm in permutations(range(n))
    ]
    gesehen, fehl = set(), 0
    for maske in range(1, 1 << len(plaene)):
        if maske in gesehen:
            continue
        gewaehlt = [i for i in range(len(plaene)) if maske >> i & 1]
        bahn = {sum(1 << ab[i] for i in gewaehlt) for ab in abbildungen}
        gesehen |= bahn
        if _scheitert([plaene[i] for i in gewaehlt], teams):
            fehl += len(bahn)
    return fehl


def _plaene(n, einzeln):
    linien = LINIEN[:n]
    return ([*linien] if einzeln else []) + [a + b for a, b in combinations(linien, 2)]


def test_das_orakel_erkennt_die_bekannten_faelle():
    assert _scheitert(["AB", "AC", "BC", "D"], 2)
    assert not _scheitert(["AB", "BC", "CD"], 2)


@pytest.mark.parametrize("n, einzeln, teams, erwartet", [(4, False, 2, 0), (4, True, 2, 32), (4, True, 3, 0), (5, False, 2, 150), (5, False, 3, 0)])
def test_zaehlungen_4_und_5_linien(n, einzeln, teams, erwartet):
    assert _zaehlen(n, _plaene(n, einzeln), teams) == erwartet
