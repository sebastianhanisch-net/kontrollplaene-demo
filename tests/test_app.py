"""AppTest: Start, jedes Preset, jede Vorgabe, Regler an den Rändern, Permalink, PDF."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import kpl_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer


def _fresh_app(params=None) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metriken(at) -> list[tuple[str, str]]:
    return [(m.label, m.value) for m in at.metric]


def test_start_zeigt_die_voreinstellung():
    at = _fresh_app()
    assert ("Versprochen je Linie", "80 %") in _metriken(at) and ("Möglich je Linie", "75 %") in _metriken(at)
    assert ("Versprochen", "80 %") in _metriken(at) and ("Möglich", "75 %") in _metriken(at)
    assert [w.value for w in at.warning]                                    # beide Ausgaben scheitern


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    kuerzel = C.PRESETS[name]["v"]
    assert at.radio(key="vorgabe_wahl").value == kuerzel
    assert list(at.multiselect(key="plaene_wahl").value) == list(C.PRESETS[name]["p"])
    assert at.radio(key="teams_wahl").value == C.PRESETS[name]["t"]


@pytest.mark.parametrize("kuerzel, versprochen, moeglich", [("dreieck", "80 %", "75 %"), ("zwei", "100 %", "83,3 %"),
                                                            ("bloecke", "66,7 %", "66,7 %"), ("einzeln", "50 %", "50 %")])
def test_vorgabe_wahl_wirkt_in_beiden_reitern(kuerzel, versprochen, moeglich):
    at = _fresh_app()
    at.radio(key="vorgabe_wahl").set_value(kuerzel).run()
    assert not at.exception
    m = _metriken(at)
    assert ("Versprochen je Linie", versprochen) in m and ("Versprochen", versprochen) in m
    assert ("Möglich je Linie", moeglich) in m and ("Möglich", moeglich) in m
    assert at.multiselect(key="plaene_wahl").value == list(C.VORGABEN[kuerzel][1])


@pytest.mark.parametrize("teams", list(C.TEAMS_WAHL))
def test_teams_am_rand(teams):
    at = _fresh_app()
    at.radio(key="teams_wahl").set_value(teams).run()
    assert not at.exception


@pytest.mark.parametrize("plaene", [["A"], list(C.ALLE_PLAENE), list(C.ALLE_PLAENE[6:]), ["AB", "BC", "AC", "DE"]])
def test_auswahl_am_rand(plaene):
    at = _fresh_app()
    at.multiselect(key="plaene_wahl").set_value(plaene).run()
    assert not at.exception, [str(e) for e in at.exception]


def test_leere_auswahl_zeigt_einen_hinweis():
    at = _fresh_app()
    at.multiselect(key="plaene_wahl").set_value([]).run()
    assert not at.exception
    assert any("mindestens einen" in i.value for i in at.info)
    assert [m.label for m in at.metric] == ["Versprochen je Linie", "Möglich je Linie"]  # Reiter 1 bleibt


def test_ungunstiger_wunsch_zeigt_tabelle():
    at = _fresh_app()
    at.multiselect(key="plaene_wahl").set_value(["AB", "BC", "AC", "DE"]).run()
    text = " ".join(m.value for m in at.markdown)
    assert "| Linie | gewünscht | herstellbar |" in text and "| A | 100 % | 85,7 % |" in text
    assert "| 50 % | 42,9 % |" in text                                       # D oder E: beide sind gleichwertig


def test_permalink():
    at = _fresh_app({"v": "zwei"})
    assert at.radio(key="vorgabe_wahl").value == "zwei" and at.radio(key="teams_wahl").value == 3
    at = _fresh_app({"v": "dreieck", "p": "AB,BC,AC,DE", "t": "2"})
    assert at.multiselect(key="plaene_wahl").value == ["AB", "AC", "BC", "DE"]
    assert at.query_params["p"] in ("AB,AC,BC,DE", ["AB,AC,BC,DE"])      # je nach Streamlit-Version Text oder Liste


def test_permalink_mit_unsinn():
    at = _fresh_app({"v": "xyz", "p": "ZZ", "t": "abc"})
    assert at.radio(key="vorgabe_wahl").value == C.DEFAULT_VORGABE and at.multiselect(key="plaene_wahl").value == []


def test_pdf_wird_auf_klick_erzeugt():
    at = _fresh_app()
    assert not at.get("download_button")
    at.button(key="pdf_knopf").click().run()
    assert not at.exception
    assert at.get("download_button")
    assert at.session_state["pdf"][0].startswith(b"%PDF")


def test_so_funktioniert_ist_offen_und_die_formeln_sind_der_letzte_expander():
    at = _fresh_app()
    assert at.expander[0].label == "So funktioniert der Vergleich"
    assert at.expander[-1].label == "📐 Mathematische Formulierung"
