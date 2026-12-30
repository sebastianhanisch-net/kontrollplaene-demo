"""Kern gegen die Handrechnung der Mini-Instanz und eine Gegenprobe durch Aufzählen aller Tage (ohne Code aus den Kernmodulen).

Vier Linien, zwei gleiche Teams, erlaubt AB, BC, AC und D.
Versprochen: D mit 4/5 der Tage, die drei Paare je 2/5 (zusammen 2 Teams): jede Linie 4/5.
Möglich: An einem Anteil p der Tage steht ein Team auf D. Dann deckt der Rest höchstens 2 der Linien A, B, C, sonst höchstens 3:
c_A + c_B + c_C <= 2p + 3(1 - p) = 3 - p. Also ist die kleinste Deckung höchstens min(p, (3 - p) / 3), am größten bei p = 3/4.
Ungünstigster Wunsch A = B = C = 1, D = 1/2: aus 2p + 3(1 - p) >= 3 lambda und p >= lambda / 2 folgt lambda = 6/7."""

from fractions import Fraction as F
from itertools import product

import pytest

import kpl_constants as C
import kpl_evaluation as ev
import kpl_plaene as P
import kpl_umsetzbar as U


def test_versprochen_und_moeglich_auf_der_mini_instanz(mini):
    a = ev.analyse(*mini)
    assert a.versprochen == pytest.approx(float(F(4, 5)), abs=1e-6)
    assert a.moeglich == pytest.approx(float(F(3, 4)), abs=1e-6)
    assert dict(zip(a.plaene, a.gewichte)) == pytest.approx({"D": 0.8, "AB": 0.4, "AC": 0.4, "BC": 0.4}, abs=1e-6)


def test_hand_mischung_vier_tage_zu_je_einem_viertel(mini):
    a = ev.analyse(*mini)
    assert sorted(linien for _, linien, _ in a.tage) == [("A", "B", "C"), ("A", "B", "D"), ("A", "C", "D"), ("B", "C", "D")]
    assert [anteil for *_, anteil in a.tage] == pytest.approx([0.25] * 4, abs=1e-6)
    for linie in "ABCD":
        assert sum(anteil for _, linien, anteil in a.tage if linie in linien) == pytest.approx(0.75, abs=1e-6)


def test_tage_stimmen_mit_der_aufzaehlung_ueberein(mini):
    plaene, teams = mini
    erwartet = {frozenset("".join(w)) for w in product(plaene, repeat=teams)}
    erwartet |= {frozenset(p) for p in plaene} | {frozenset()}
    tage = P.tage([P.maske(p) for p in plaene], teams)
    assert {frozenset(C.LINIEN[t] for t in range(6) if d >> t & 1) for d in tage} == erwartet
    assert max(len(t) for t in erwartet) == 3                              # kein Tag deckt mehr als drei Linien


def test_ungunstigster_wunsch_ist_sechs_siebtel(mini):
    a = ev.analyse(*mini)
    assert a.lam == pytest.approx(float(F(6, 7)), abs=1e-6)
    assert a.wunsch == pytest.approx({"A": 1.0, "B": 1.0, "C": 1.0, "D": 0.5}, abs=1e-5)
    assert a.ring == ("A", "B", "C")


def test_euro_der_mini_instanz_von_hand(mini):
    """Gewinn 6, Strafe 1,5, kein Folgeschaden: Abschreckung braucht 6/7,5 = 4/5 je Linie. Versprochen reicht (Wert 0), möglich nicht (-3/8)."""
    a = ev.analyse(*mini)
    g, s = F(6), F(3, 2)
    assert a.versprochen >= float(g / (g + s)) - 1e-6
    c = F(3, 4)
    betreiber = c * s - (1 - c) * g
    assert betreiber == F(-3, 8) and a.moeglich == pytest.approx(float(c), abs=1e-6)


def test_ein_team_darf_eine_linie_auslassen():
    """Die herstellbare Menge ist nach unten abgeschlossen: ein Wunsch unterhalb eines Tages ist erreichbar."""
    lam, wunsch = U.pruefe([P.maske("AB")], 2)
    assert lam == 1.0 and wunsch is None


def test_zwei_dreiecke_und_bloecke():
    a = ev.analyse(C.VORGABEN["zwei"][1], 3)
    assert a.versprochen == pytest.approx(1.0, abs=1e-6) and a.moeglich == pytest.approx(5 / 6, abs=1e-6) and a.lam == pytest.approx(5 / 6, abs=1e-6)
    b = ev.analyse(C.VORGABEN["bloecke"][1], 2)
    assert b.versprochen == pytest.approx(2 / 3, abs=1e-6) and b.moeglich == pytest.approx(2 / 3, abs=1e-6) and b.lam == 1.0
    e = ev.analyse(C.VORGABEN["einzeln"][1], 2)
    assert e.versprochen == pytest.approx(0.5, abs=1e-6) and e.moeglich == pytest.approx(0.5, abs=1e-6) and e.lam == 1.0
