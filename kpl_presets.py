"""Permalink (Begrenzen), Presets und Schnellstart. Ein Preset ist eine Vorgabe; sie füllt beide Reiter."""

from dataclasses import dataclass

import streamlit as st

import kpl_constants as C
from kpl_plaene import aus_text, normiere


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    default: object
    wahl: tuple


_START = C.VORGABEN[C.DEFAULT_VORGABE]
SETTING_SPECS = {
    "vorgabe_wahl": SettingSpec("v", C.DEFAULT_VORGABE, tuple(C.VORGABEN)),
    "plaene_wahl": SettingSpec("p", _START[1], C.ALLE_PLAENE),
    "teams_wahl": SettingSpec("t", _START[2], C.TEAMS_WAHL),
}
PRESET_KEYS = {"v": "vorgabe_wahl", "p": "plaene_wahl", "t": "teams_wahl"}


def _wert(state_key, roh):
    """Vergleichbare Form eines Reglerwerts (die Reihenfolge der gewählten Pläne ist ohne Bedeutung)."""
    return normiere(roh) if state_key == "plaene_wahl" else roh


def _setze(state_key, wert):
    st.session_state[state_key] = list(wert) if state_key == "plaene_wahl" else wert


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            _setze(state_key, spec.default)


def apply_preset(name):
    """Setzt JEDEN Regler auf den Wert des Presets."""
    for key, state_key in PRESET_KEYS.items():
        _setze(state_key, C.PRESETS[name].get(key, SETTING_SPECS[state_key].default))


def apply_vorgabe():
    """Die Auswahl im ersten Reiter wirkt wie der Knopf im Schnellstart."""
    apply_preset(C.PRESET_NAMEN[st.session_state["vorgabe_wahl"]])


def lies_adresszeile(params) -> dict:
    """Werte aus der Adresszeile, nur gültige; `v` allein lädt die ganze Vorgabe."""
    werte = {}
    v = params.get("v")
    if v in C.VORGABEN:
        werte.update(vorgabe_wahl=v, plaene_wahl=C.VORGABEN[v][1], teams_wahl=C.VORGABEN[v][2])
    if "p" in params:
        werte["plaene_wahl"] = aus_text(params["p"])
    if "t" in params:
        try:
            teams = int(params["t"])
        except (ValueError, TypeError):
            teams = None
        if teams is not None:
            werte["teams_wahl"] = min(max(teams, C.TEAMS_WAHL[0]), C.TEAMS_WAHL[-1])
    return werte


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    for state_key, wert in lies_adresszeile(st.query_params).items():
        _setze(state_key, wert)
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            text = ",".join(normiere(value)) if state_key == "plaene_wahl" else str(value)
            st.query_params[SETTING_SPECS[state_key].url_param] = text
    except Exception:
        pass


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            _wert(state_key, st.session_state.get(state_key, spec.default)) == _wert(state_key, preset.get(preset_key_of[state_key], spec.default))
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden (es füllt beide Reiter):")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
