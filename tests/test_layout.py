"""Layout: fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Die Regler selbst stehen in den
beiden Reitern; der Test stellt sicher, dass jeder dort steht und seine Änderung die Markierung aufhebt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import kpl_constants as C
import kpl_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input", "multiselect")
# ein vom Standard verschiedener Wert je Regler
ANDERS = {"vorgabe_wahl": "zwei", "plaene_wahl": ["A"], "teams_wahl": 3}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} fehlt")


def _primaer(at):
    return [name for name, typ in _typen(at).items() if typ == "primary"]


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert _primaer(_app()) == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _primaer(at) == [name]
    at.run()
    assert _primaer(at) == [name]


def test_jeder_regler_der_app_steht_in_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_ein_preset_setzt_jeden_regler(name):
    at = _app()
    for state_key in P.SETTING_SPECS:
        _regler(at, state_key).set_value(ANDERS[state_key])
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    preset_key_of = {state_key: key for key, state_key in P.PRESET_KEYS.items()}
    for state_key in P.SETTING_SPECS:
        erwartet = C.PRESETS[name][preset_key_of[state_key]]
        wert = _regler(at, state_key).value
        assert (tuple(wert) if state_key == "plaene_wahl" else wert) == erwartet, (name, state_key)
    assert _primaer(at) == [name]


@pytest.mark.parametrize("state_key", ["plaene_wahl", "teams_wahl"])
def test_jede_aenderung_im_baukasten_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    _regler(at, state_key).set_value(ANDERS[state_key]).run()
    assert not at.exception and _primaer(at) == []
    name = next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _primaer(at) == [name]


def test_die_vorgabe_wahl_hebt_das_passende_preset_hervor():
    at = _app()
    _regler(at, "vorgabe_wahl").set_value("bloecke").run()
    assert _primaer(at) == [C.PRESET_NAMEN["bloecke"]]


def test_die_reihenfolge_der_plaene_hebt_die_markierung_nicht_auf():
    at = _app()
    _regler(at, "plaene_wahl").set_value(["BC", "AC", "AB", "D"]).run()
    assert _primaer(at) == [next(iter(C.PRESETS))]
