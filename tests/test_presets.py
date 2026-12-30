"""Presets und Adresszeile: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen."""

import kpl_constants as C
import kpl_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP) and len(C.PRESETS) == 4
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_sind_gueltig():
    for preset in C.PRESETS.values():
        assert preset["v"] in C.VORGABEN and preset["t"] in C.TEAMS_WAHL
        assert preset["p"] and set(preset["p"]) <= set(C.ALLE_PLAENE)


def test_das_erste_preset_ist_die_voreinstellung():
    erstes = next(iter(C.PRESETS.values()))
    assert erstes["v"] == C.DEFAULT_VORGABE
    assert erstes == {key: P.SETTING_SPECS[state_key].default for key, state_key in P.PRESET_KEYS.items()}


def test_setting_specs_decken_die_presets_ab():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_waehlbare_plaene_sind_sechs_einzelne_und_fuenfzehn_paare():
    assert len(C.ALLE_PLAENE) == 21 and len(set(C.ALLE_PLAENE)) == 21
    assert [len(p) for p in C.ALLE_PLAENE] == [1] * 6 + [2] * 15


def test_adresszeile_vorgabe_allein_laedt_die_ganze_vorgabe():
    werte = P.lies_adresszeile({"v": "zwei"})
    assert werte == {"vorgabe_wahl": "zwei", "plaene_wahl": C.VORGABEN["zwei"][1], "teams_wahl": 3}


def test_adresszeile_liest_plaene_und_begrenzt_teams():
    werte = P.lies_adresszeile({"p": "AB,xyz,AB,D", "t": "99"})
    assert werte == {"plaene_wahl": ("D", "AB"), "teams_wahl": 3}
    assert P.lies_adresszeile({"t": "1"}) == {"teams_wahl": 2}


def test_adresszeile_uebergeht_unsinn_und_leert_die_liste_nur_auf_wunsch():
    assert P.lies_adresszeile({"v": "nichts", "t": "abc"}) == {}
    assert P.lies_adresszeile({"p": ""}) == {"plaene_wahl": ()}
