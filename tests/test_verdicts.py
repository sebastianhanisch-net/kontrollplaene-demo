"""Verdikte an von Hand gesetzten Werten: jede Zahl im Text und jede Schwelle der Art steht hier."""

import pytest

import kpl_evaluation as ev


def test_prozent_mit_dezimalkomma_nur_wenn_noetig():
    assert ev.prozent(0.8) == "80 %"
    assert ev.prozent(5 / 6) == "83,3 %"
    assert ev.prozent(6 / 7) == "85,7 %"
    assert ev.prozent(1.0) == "100 %" and ev.prozent(0.0) == "0 %"
    assert ev.prozent(0.7499999999) == "75 %"


def test_verdikt_hoehe_bei_luecke_ist_eine_warnung_mit_beiden_zahlen():
    art, text = ev.verdict_hoehe(0.8, 0.75, 6 / 7)
    assert art == "warning" and "80 %" in text and "höchstens 75 %" in text


def test_verdikt_hoehe_ohne_luecke_und_jeder_wunsch_geht():
    art, text = ev.verdict_hoehe(2 / 3, 2 / 3, 1.0)
    assert art == "success" and "66,7 %" in text and "jeder andere Wunsch" in text


def test_verdikt_hoehe_ohne_luecke_aber_ungleicher_wunsch_scheitert():
    art, text = ev.verdict_hoehe(2 / 3, 2 / 3, 6 / 7)
    assert art == "info" and "66,7 %" in text and "höchstens 85,7 %" in text


@pytest.mark.parametrize("unterschied, art", [(0.0, "success"), (5e-7, "success"), (2e-6, "warning")])
def test_verdikt_hoehe_schwelle(unterschied, art):
    assert ev.verdict_hoehe(0.5 + unterschied, 0.5, 1.0)[0] == art


def test_verdikt_ungunst_geht():
    art, text = ev.verdict_ungunst(1.0, None)
    assert art == "success" and "Jeder Wunsch" in text


def test_verdikt_ungunst_scheitert_mit_ring():
    art, text = ev.verdict_ungunst(6 / 7, ("A", "B", "C"))
    assert art == "warning" and "85,7 %" in text and "Ring aus 3 Linien (A, B, C)" in text and "ungeraden Ring" in text


def test_verdikt_ungunst_scheitert_ohne_ring_nennt_keinen_ring():
    art, text = ev.verdict_ungunst(0.75, None)
    assert art == "warning" and "75 %" in text and "Ring" not in text
