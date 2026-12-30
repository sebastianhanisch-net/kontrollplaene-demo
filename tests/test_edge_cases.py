"""Randfälle: ein Plan, leere Auswahl, doppelte Auswahl, alle Pläne, Teamzahl, Umbenennen, ein Plan mehr, kein ungerader Ring."""

from itertools import combinations

import pytest

import kpl_constants as C
import kpl_evaluation as ev
import kpl_plaene as P
import kpl_rng
import kpl_umsetzbar as U

PAARE = C.ALLE_PLAENE[6:]


def test_leere_auswahl_ist_ein_fehler_und_keine_rechnung():
    with pytest.raises(ValueError):
        ev.analyse((), 2)


@pytest.mark.parametrize("plan", ["A", "F", "AB"])
def test_ein_einziger_plan(plan):
    a = ev.analyse((plan,), 2)
    assert a.versprochen == pytest.approx(1.0) and a.moeglich == pytest.approx(1.0) and a.lam == 1.0
    assert a.linien == tuple(plan)


def test_doppelte_auswahl_zaehlt_einmal():
    a = ev.analyse(("AB", "AB", "D", "AC", "BC", "D"), 2)
    assert a.plaene == ("D", "AB", "AC", "BC") and a.lam == pytest.approx(6 / 7, abs=1e-6)


def test_unbekannter_plan_ist_ein_fehler():
    with pytest.raises(ValueError):
        P.normiere(("AG",))


def test_reihenfolge_der_auswahl_ist_ohne_bedeutung():
    a = ev.analyse(("BC", "D", "AC", "AB"), 2)
    b = ev.analyse(("D", "AB", "AC", "BC"), 2)
    assert a == b


@pytest.mark.parametrize("teams", [2, 3])
def test_alle_fuenfzehn_paare_gehen(teams):
    a = ev.analyse(PAARE, teams)
    assert a.lam == 1.0 and a.versprochen == pytest.approx(a.moeglich, abs=1e-6)


@pytest.mark.parametrize("teams", [2, 3])
def test_alle_einundzwanzig_plaene_gehen(teams):
    a = ev.analyse(C.ALLE_PLAENE, teams)
    assert a.lam == 1.0 and len(a.linien) == 6


def test_mehr_teams_als_noetig_alles_kontrolliert():
    a = ev.analyse(("AB", "CD"), 2)
    assert a.moeglich == pytest.approx(1.0) and a.lam == 1.0


def test_umbenennen_der_linien_aendert_lambda_nicht():
    plaene = ["D", "AB", "AC", "BC", "DE"]
    wechsel = {"A": "F", "B": "C", "C": "E", "D": "A", "E": "B"}
    neu = ["".join(sorted(wechsel[t] for t in p)) for p in plaene]
    a, b = ev.analyse(plaene, 2), ev.analyse(neu, 2)
    assert a.lam == pytest.approx(b.lam, abs=1e-6) and a.moeglich == pytest.approx(b.moeglich, abs=1e-6)
    assert a.lam < 1


def test_ein_plan_mehr_senkt_moeglich_nicht_auf_denselben_linien():
    rng = kpl_rng.SplitMix64(5)
    for _ in range(30):
        liste = list(C.ALLE_PLAENE)
        rng.shuffle(liste)
        plaene = liste[: 2 + rng.below(6)]
        linien = set("".join(plaene))
        zusatz = next((p for p in liste[len(plaene):] if set(p) <= linien), None)
        if zusatz is None:
            continue
        a, b = ev.analyse(plaene, 2), ev.analyse([*plaene, zusatz], 2)
        assert b.moeglich >= a.moeglich - 1e-6


def test_ohne_ungeraden_ring_geht_jeder_wunsch_bei_linienpaaren():
    """Zufällige Listen von Paaren zwischen {A, C, E} und {B, D, F} (zweigeteilt): kein ungerader Ring, also lambda = 1."""
    paare = ["".join(sorted(x + y)) for x in "ACE" for y in "BDF"]
    rng = kpl_rng.SplitMix64(11)
    for _ in range(25):
        liste = list(paare)
        rng.shuffle(liste)
        plaene = liste[: 1 + rng.below(9)]
        assert U.ungerader_ring([P.maske(p) for p in plaene]) is None
        assert ev.analyse(plaene, 2).lam == 1.0, plaene


def test_fuenfring():
    ring = ("AB", "BC", "CD", "DE", "AE")
    gefunden = U.ungerader_ring([P.maske(p) for p in ring])
    assert gefunden == (0, 1, 2, 3, 4)
    a = ev.analyse(ring, 2)
    assert a.versprochen == pytest.approx(0.8, abs=1e-6) and a.moeglich == pytest.approx(0.8, abs=1e-6)


def test_viereck_ist_kein_ungerader_ring():
    assert U.ungerader_ring([P.maske(p) for p in ("AB", "BC", "CD", "AD")]) is None


def test_alle_einzellinien_und_alle_paare_der_vier_linien_teilmengen_der_tage_sind_unterschiedlich():
    masken = [P.maske("".join(p)) for p in combinations("ABCD", 2)]
    tage = P.tage(masken, 2)
    assert len(tage) == len(set(tage)) and max(bin(t).count("1") for t in tage) == 4
    assert len(P.maximale(tage)) == 1
