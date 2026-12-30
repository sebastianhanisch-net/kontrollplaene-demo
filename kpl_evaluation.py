"""Kennzahlen einer Liste erlaubter Pläne und die Verdikte (reine Funktionen, die App ruft st.<Art>(Text))."""

from dataclasses import dataclass

import kpl_constants as C
import kpl_rechnung as R
import kpl_umsetzbar as U
from kpl_plaene import linien_in, maske, normiere

GLEICH = 1e-6


@dataclass(frozen=True)
class Analyse:
    plaene: tuple[str, ...]
    teams: int
    linien: tuple[str, ...]                 # Linien, die in mindestens einem Plan vorkommen
    versprochen: float                      # gleicher Anteil je Linie laut Rechnung mit Plänen
    gewichte: tuple[float, ...]             # Gewicht je Plan in dieser Rechnung (über die Teams summiert)
    moeglich: float                         # gleicher Anteil je Linie, den eine Folge von Tagen erreicht
    tage: tuple                             # (Pläne je Team, kontrollierte Linien, Anteil) der gezeigten Mischung
    lam: float                              # herstellbarer Anteil des ungünstigsten Wunschs (1 = jeder Wunsch geht)
    wunsch: dict | None                     # ungünstigster Wunsch je Linie (None, wenn jeder Wunsch geht)
    ring: tuple[str, ...] | None            # ungerader Ring aus Linienpaaren, nur wenn nicht jeder Wunsch geht


def analyse(plaene, teams: int) -> Analyse:
    plaene = normiere(plaene)
    if not plaene:
        raise ValueError("ohne erlaubten Plan gibt es nichts zu rechnen")
    masken = [maske(p) for p in plaene]
    linien = linien_in(masken)
    versprochen, gewichte = R.versprochen(masken, teams)
    moeglich, mix = R.moeglich(masken, teams)
    tage = tuple(
        (
            tuple("–" if i is None else plaene[i] for i in belegung),
            tuple(C.LINIEN[t] for t in linien if d >> t & 1),
            anteil,
        )
        for belegung, d, anteil in mix
    )
    lam, wunsch = U.pruefe(masken, teams)
    ring = None
    if wunsch is not None:
        wunsch = {C.LINIEN[t]: c for t, c in wunsch.items()}
        gefunden = U.ungerader_ring(masken)
        ring = None if gefunden is None else tuple(C.LINIEN[t] for t in gefunden)
    return Analyse(plaene, teams, tuple(C.LINIEN[t] for t in linien), versprochen, tuple(gewichte), moeglich, tage, lam, wunsch, ring)


def prozent(anteil: float) -> str:
    """„80 %“, „83,3 %“: eine Nachkommastelle nur, wenn nötig; Dezimalkomma."""
    wert = round(100.0 * anteil, 1)
    if abs(wert - round(wert)) < 1e-9:
        return f"{int(round(wert))} %"
    return f"{wert:.1f}".replace(".", ",") + " %"


def verdict_hoehe(versprochen: float, moeglich: float, lam: float) -> tuple[str, str]:
    """Gleicher Wunsch auf allen Linien: versprochen gegen möglich."""
    if versprochen - moeglich > GLEICH:
        return "warning", (f"**Die Rechnung verspricht mehr, als sich fahren lässt:** {prozent(versprochen)} der Tage für jede Linie, "
                           f"möglich sind höchstens {prozent(moeglich)}.")
    if lam >= 1 - GLEICH:
        return "success", (f"**Versprochen und möglich sind gleich:** jede Linie an {prozent(moeglich)} der Tage. Auch jeder andere Wunsch "
                           "der Rechnung lässt sich hier fahren.")
    return "info", (f"**Bei gleichem Wunsch sind versprochen und möglich gleich** ({prozent(moeglich)}). Ein ungleich verteilter Wunsch scheitert "
                    f"hier trotzdem: Vom ungünstigsten sind höchstens {prozent(lam)} herstellbar.")


def verdict_ungunst(lam: float, ring: tuple[str, ...] | None) -> tuple[str, str]:
    """Ungünstigster Wunsch: geht jeder Wunsch der Rechnung?"""
    if lam >= 1 - GLEICH:
        return "success", "**Jeder Wunsch der Rechnung lässt sich fahren.** Zu jeder Verteilung, die sie ausgeben kann, gibt es eine Folge von Tagen."
    text = f"**Nicht jeder Wunsch lässt sich fahren:** Vom ungünstigsten sind auf allen Linien zugleich höchstens {prozent(lam)} herstellbar."
    if ring is not None:
        text += (f" Im Bild markiert ist ein Ring aus {len(ring)} Linien ({', '.join(ring)}). In den vollständigen Zählungen mit gleichen Teams "
                 "(Linienpaare auf 4 bis 6 Linien, Paare und einzelne Linien auf 4 und 5 Linien) ist keine Liste ohne einen solchen "
                 "ungeraden Ring gescheitert.")
    return "warning", text
