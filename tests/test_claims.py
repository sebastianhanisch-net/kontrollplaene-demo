"""Die Ergebniszahlen aus README, App-Texten, Hilfetexten und Preset-Beschreibungen werden hier nachgerechnet (ohne Rechenzeit).

Die Zählungen rechnen je Form (bis auf Umbenennung der Linien) einmal und zählen die beschrifteten Listen. Für Vorgaben außerhalb der App
(Schichtblöcke, verschiedene Teams) baut der Test die Rechnung mit Plänen selbst auf und nimmt nur die
Seitenflächen aus `kpl_umsetzbar`."""

import re
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import linprog

import kpl_constants as C
import kpl_evaluation as ev
import kpl_plaene as P
import kpl_umsetzbar as U

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
LINIEN = "ABCDEF"


def _zahl_im_readme(text):
    assert text in README, text


# --- Rechnung für beliebige Gruppen von Teams ----------------------------------------------------------------------------------------------

def _tage(gruppen):
    stand = {0}
    for plaene, anzahl in gruppen:
        for _ in range(anzahl):
            stand = {a | s for a in stand for s in set(plaene) | {0}}
    return stand


def _lambda(n, gruppen):
    tage = _tage(gruppen)
    gesamt = 0
    for m in tage:
        gesamt |= m
    linien = [t for t in range(n) if gesamt >> t & 1]
    spalten = [(g, p) for g, (plaene, _) in enumerate(gruppen) for p in plaene]
    d, m = len(linien), len(spalten)
    a_ub = np.zeros((d + len(gruppen), d + m))
    a_ub[:d, :d] = np.eye(d)
    for j, (g, p) in enumerate(spalten):
        for i, t in enumerate(linien):
            if p >> t & 1:
                a_ub[i, d + j] = -1.0
        a_ub[d + g, d + j] = 1.0
    b_ub = np.r_[np.zeros(d), [float(k) for _, k in gruppen]]
    lam = 1.0
    for a, b in U.seitenflaechen(P.maximale(tage), linien):
        res = linprog(np.r_[-a, np.zeros(m)], A_ub=a_ub, b_ub=b_ub, bounds=[(0, 1)] * d + [(0, None)] * m, method="highs")
        assert res.status == 0
        if -res.fun > b + 1e-7:
            lam = min(lam, b / -res.fun)
    return lam


def _formen(n, plaene):
    """(Liste von Linienmengen, Anzahl beschrifteter Listen) je Form bis auf Umbenennung der Linien; `plaene` = Tupel von Linienmengen."""
    nr = {p: i for i, p in enumerate(plaene)}
    masken = np.arange(1, 1 << len(plaene), dtype=np.int64)
    kanon = masken.copy()
    for perm in permutations(range(n)):
        neu = np.zeros_like(masken)
        for i, p in enumerate(plaene):
            neu |= ((masken >> i) & 1) << nr[tuple(sorted(perm[t] for t in p))]
        kanon = np.minimum(kanon, neu)
    werte, anzahl = np.unique(kanon, return_counts=True)
    return [([plaene[i] for i in range(len(plaene)) if int(w) >> i & 1], int(z)) for w, z in zip(werte, anzahl)]


def _hat_ungeraden_ring(n, kanten):
    farbe = [None] * n
    for start in range(n):
        if farbe[start] is None:
            farbe[start] = 0
            stapel = [start]
            while stapel:
                v = stapel.pop()
                for a, b in kanten:
                    for x, y in ((a, b), (b, a)):
                        if x == v:
                            if farbe[y] is None:
                                farbe[y] = 1 - farbe[v]
                                stapel.append(y)
                            elif farbe[y] == farbe[v]:
                                return True
    return False


def _masken(liste):
    return [sum(1 << t for t in p) for p in liste]


def _zaehlung(n, einzeln, teams):
    plaene = ([(t,) for t in range(n)] if einzeln else []) + list(combinations(range(n), 2))
    fehl = fehl_ohne = ring = 0
    kleinstes = 1.0
    for liste, anzahl in _formen(n, plaene):
        lam = U.engste_flaeche(_masken(liste), teams)[0]
        hat = _hat_ungeraden_ring(n, [p for p in liste if len(p) == 2])
        ring += anzahl * hat
        if lam < 1 - 1e-7:
            fehl += anzahl
            fehl_ohne += anzahl * (not hat)
            kleinstes = min(kleinstes, lam)
    return fehl, fehl_ohne, ring, kleinstes, (1 << len(plaene)) - 1


# --- Die Zählungen ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n, teams, fehl, ring, alle, kleinstes", [
    (4, 2, 0, 23, 63, 1.0), (4, 3, 0, 23, 63, 1.0), (5, 2, 150, 648, 1023, 6 / 7), (5, 3, 0, 648, 1023, 1.0),
    (6, 2, 14905, 27591, 32767, 6 / 7), (6, 3, 490, 27591, 32767, 5 / 6),
])
def test_linienpaare(n, teams, fehl, ring, alle, kleinstes):
    ergebnis = _zaehlung(n, False, teams)
    assert ergebnis[:3] == (fehl, 0, ring) and ergebnis[4] == alle
    assert ergebnis[3] == pytest.approx(kleinstes, abs=1e-6)


@pytest.mark.parametrize("n, teams, fehl, alle", [(4, 2, 32, 1023), (4, 3, 0, 1023), (5, 2, 6560, 32767), (5, 3, 80, 32767)])
def test_einzelne_linien_und_paare(n, teams, fehl, alle):
    ergebnis = _zaehlung(n, True, teams)
    assert (ergebnis[0], ergebnis[1], ergebnis[4]) == (fehl, 0, alle)


def test_die_zahlen_der_zaehlungen_stehen_im_readme():
    for text in ["| 4 Linien, Paare | 63 | 0 | 0 |", "| 5 Linien, Paare | 1.023 | 150 | 0 |", "| 6 Linien, Paare | 32.767 | 14.905 | 490 |",
                 "| 4 Linien, Paare und Einzellinien | 1.023 | 32 | 0 |", "| 5 Linien, Paare und Einzellinien | 32.767 | 6.560 | 80 |",
                 "23 davon", "27.591", "6/7", "5/6"]:
        _zahl_im_readme(text)


@pytest.mark.parametrize("teams", [2, 3])
def test_schichtbloecke_scheitern_nie(teams):
    anzahl = []
    for n in (5, 6):
        bloecke = [(i, j) for i in range(n) for j in range(i + 1, n)]
        listen = []

        def bau(ab, liste):
            if liste:
                listen.append(list(liste))
            for i, j in bloecke:
                if i >= ab and (not liste or j > liste[-1][1]):
                    liste.append((i, j))
                    bau(i + 1, liste)
                    liste.pop()

        bau(0, [])
        anzahl.append(len(listen))
        for liste in listen:
            plaene = [sum(1 << t for t in range(i, j + 1)) for i, j in liste]
            assert _lambda(n, [(plaene, teams)]) >= 1 - 1e-7, (n, teams, liste)
    assert anzahl == [41, 131] and sum(anzahl) == 172
    _zahl_im_readme("172 Blocklisten")


def test_zwei_verschiedene_teams():
    """4 Linien, je Team eine eigene Liste aus Paaren: 72 von 2016 Listenpaaren scheitern, das kleinste lambda ist 3/4."""
    paare = list(combinations(range(4), 2))
    abbildung = [[paare.index(tuple(sorted((perm[a], perm[b])))) for a, b in paare] for perm in permutations(range(4))]
    listen = list(range(1, 64))
    gesehen, fehl, alle, kleinstes = set(), 0, 0, 1.0
    for x, a in enumerate(listen):
        for b in listen[x:]:
            alle += 1
            if (a, b) in gesehen:
                continue
            bahn = set()
            for ab in abbildung:
                na, nb = (sum(1 << ab[i] for i in range(6) if m >> i & 1) for m in (a, b))
                bahn.add((min(na, nb), max(na, nb)))
            gesehen |= bahn
            gruppen = [([(1 << paare[i][0]) | (1 << paare[i][1]) for i in range(6) if m >> i & 1], 1) for m in (a, b)]
            lam = _lambda(4, gruppen)
            if lam < 1 - 1e-7:
                fehl += len(bahn)
                kleinstes = min(kleinstes, lam)
    assert (alle, fehl) == (2016, 72) and kleinstes == pytest.approx(0.75, abs=1e-6)
    _zahl_im_readme("72 von 2.016")


def test_korzhyk_figure_3_vier_linien_zwei_verschiedene_teams():
    """Ein Team fährt eine der waagerechten Kanten (AB oder CD), das andere eine Diagonale (AD oder BC): versprochen 100 %, höchstens 3 von 4."""
    gruppen = [([P.maske("AB"), P.maske("CD")], 1), ([P.maske("AD"), P.maske("BC")], 1)]
    tage = _tage(gruppen)
    assert max(bin(t).count("1") for t in tage) == 3
    assert _lambda(4, gruppen) == pytest.approx(0.75, abs=1e-6)          # Wunsch „jede Linie 100 %“ geht zu 3/4


def test_korzhyk_figure_4_zwei_dreiecke():
    a = ev.analyse(C.VORGABEN["zwei"][1], 3)
    assert a.versprochen == pytest.approx(1.0) and a.moeglich == pytest.approx(5 / 6, abs=1e-6)
    assert max(bin(t).count("1") for t in P.tage([P.maske(p) for p in a.plaene], 3)) == 5


# --- Die Vorgaben, Beispiele und Texte der App ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("vorgabe, versprochen, moeglich", [("dreieck", "80 %", "75 %"), ("zwei", "100 %", "83,3 %"),
                                                            ("bloecke", "66,7 %", "66,7 %"), ("einzeln", "50 %", "50 %")])
def test_vorgaben(vorgabe, versprochen, moeglich):
    name, plaene, teams, linien, lage = C.VORGABEN[vorgabe]
    a = ev.analyse(plaene, teams)
    assert (ev.prozent(a.versprochen), ev.prozent(a.moeglich)) == (versprochen, moeglich)
    assert len(a.linien) == linien == len(lage)
    hilfe = C.PRESET_HELP[name]
    if versprochen != moeglich:
        assert f"versprochen {versprochen}, möglich {moeglich}" in hilfe
    else:
        assert "gleich" in hilfe
    _zahl_im_readme(f"| {name} | {linien}, {teams} | {versprochen} | {moeglich} |")


def test_die_einleitung_nennt_die_zahlen_der_voreinstellung():
    a = ev.analyse(C.VORGABEN["dreieck"][1], 2)
    assert "**80 %** der Tage; möglich sind **75 %**" in APP
    assert ev.prozent(a.versprochen) == "80 %" and ev.prozent(a.moeglich) == "75 %"
    assert ev.prozent(a.lam) == "85,7 %"
    _zahl_im_readme("80 %")
    _zahl_im_readme("75 %")


def test_das_rechenbeispiel_in_so_funktioniert():
    """D 80 %, AB, BC, AC je 40 %, zusammen 200 %; an den Tagen mit D höchstens 2 der Linien A, B, C, sonst 3: 2,2 gegen 2,4."""
    a = ev.analyse(C.VORGABEN["dreieck"][1], 2)
    gewichte = dict(zip(a.plaene, a.gewichte))
    assert gewichte == pytest.approx({"D": 0.8, "AB": 0.4, "AC": 0.4, "BC": 0.4}, abs=1e-6)
    assert sum(gewichte.values()) == pytest.approx(2.0, abs=1e-6)
    tage = P.tage([P.maske(p) for p in a.plaene], 2)
    d = P.maske("D")
    abc = P.maske("ABC")
    assert max(bin(t & abc).count("1") for t in tage if t & d) == 2
    assert max(bin(t & abc).count("1") for t in tage if not t & d) == 3
    assert 0.8 * 2 + 0.2 * 3 == pytest.approx(2.2) and 3 * 0.8 == pytest.approx(2.4)
    for text in ["D auf 80 % der Tage und AB, BC, AC auf je 40 %", "zusammen 200 %", "höchstens 2,2", "versprochen sind 2,4"]:
        assert text in APP, text


def test_die_groebere_rechnung_ohne_plaene():
    tage = P.tage([P.maske(p) for p in C.VORGABEN["dreieck"][1]], 2)
    assert max(bin(t).count("1") for t in tage) == 3 and 3 / 4 == 0.75     # höchstens drei Linien je Tag, gleichmäßig auf vier: 75 %
    assert "höchstens drei Linien" in APP


def test_das_beispiel_gleicher_wunsch_moeglich_aber_nicht_jeder():
    a = ev.analyse(("AB", "CF", "DE", "DF", "EF"), 2)
    assert a.versprochen == pytest.approx(a.moeglich, abs=1e-6) and a.lam == pytest.approx(6 / 7, abs=1e-6)
    assert "Bei AB, CF, DE, DF, EF" in APP


def test_der_tipp_ring_und_paar_scheitert_und_alle_ohne_ring_gehen():
    a = ev.analyse(("AB", "BC", "AC", "DE"), 2)
    assert a.lam == pytest.approx(6 / 7, abs=1e-6) and a.ring == ("A", "B", "C")
    b = ev.analyse(("AB", "BC", "DE"), 2)
    assert b.lam == 1.0 and b.ring is None


def test_vier_linien_nur_paare_ohne_fehlschlag_trotz_dreierring():
    assert _zaehlung(4, False, 2)[:3] == (0, 0, 23)
    assert "keine der 63 Listen, obwohl 23 davon einen Ring aus drei Linien haben" in APP


# --- In Euro (nur README) ---------------------------------------------------------------------------------------------------------------

def _betreiberwert(dichte_zeilen, gewinn, strafe, theta=0.5):
    """Bester Betreiberwert (Gleichstand zu seinen Gunsten) über alle Antworten des Gegners; dichte_zeilen = (A, b, eq, beq, Grenzen, c-Spalten)."""
    a_ub, b_ub, a_eq, b_eq, grenzen, n = dichte_zeilen
    breite = a_ub.shape[1]
    g = np.array(gewinn, dtype=float)
    beste = -1e9
    for ziel in list(range(n)) + [None]:                                # None = der Gegner verzichtet
        zeilen, rechts = [a_ub], [b_ub]
        for t in range(n):                                              # Nutzen des Gegners an t: g - (g + s) c_t
            z = np.zeros(breite)
            if ziel is None:
                z[t] = -(g[t] + strafe)
                zeilen.append(z[None, :])
                rechts.append([-g[t]])
            elif t != ziel:
                z[t] = -(g[t] + strafe)
                z[ziel] = g[ziel] + strafe
                zeilen.append(z[None, :])
                rechts.append([g[ziel] - g[t]])
        if ziel is not None:                                            # Nutzen am Ziel >= 0 (sonst verzichtet er)
            z = np.zeros(breite)
            z[ziel] = g[ziel] + strafe
            zeilen.append(z[None, :])
            rechts.append([g[ziel]])
        obj = np.zeros(breite)
        konstante = 0.0
        if ziel is not None:                                            # Betreiber: c·s - (1 - c)(1 + theta) g
            obj[ziel] = -(strafe + (1 + theta) * g[ziel])
            konstante = -(1 + theta) * g[ziel]
        res = linprog(obj, A_ub=np.vstack(zeilen), b_ub=np.concatenate(rechts), A_eq=a_eq, b_eq=b_eq, bounds=grenzen, method="highs")
        if res.status == 0:
            beste = max(beste, -res.fun + konstante)
    return beste


def _rechnung_mit_plaenen(plaene, teams, n=5):
    m = len(plaene)
    a_ub = np.zeros((n + 1, n + m))
    a_ub[:n, :n] = np.eye(n)
    for j, p in enumerate(plaene):
        for t in range(n):
            if p >> t & 1:
                a_ub[t, n + j] = -1.0
    a_ub[n, n:] = 1.0
    return a_ub, np.r_[np.zeros(n), teams], None, None, [(0, 1)] * n + [(0, None)] * m, n


def _ueber_die_tage(plaene, teams, n=5):
    tage = sorted(_tage([(plaene, teams)]))
    m = len(tage)
    a_ub = np.zeros((n, n + m))
    a_ub[:n, :n] = np.eye(n)
    for j, d in enumerate(tage):
        for t in range(n):
            if d >> t & 1:
                a_ub[t, n + j] = -1.0
    a_eq = np.r_[np.zeros(n), np.ones(m)][None, :]
    return a_ub, np.zeros(n), a_eq, [1.0], [(0, 1)] * n + [(0, None)] * m, n


def test_in_euro_bei_strafe_1_und_10():
    """Gemeinsames Beispiel: fünf Linien mit Gewinn 9, 7, 5, 4, 2 Euro, Folgeschaden 0,5, zwei Teams. Wo lambda = 1 ist, sind Rechnung mit Plänen
    und Tage dieselbe Menge, also derselbe Wert; verglichen werden nur die übrigen 150 Listen."""
    gewinn = [9, 7, 5, 4, 2]
    paare = [(1 << a) | (1 << b) for a, b in combinations(range(5), 2)]
    scheitern = []
    for liste, _ in _formen(5, list(combinations(range(5), 2))):
        if U.engste_flaeche(_masken(liste), 2)[0] < 1 - 1e-7:
            scheitern.append(liste)
    alle = []
    for liste in scheitern:
        for perm in permutations(range(5)):
            alle.append(frozenset((1 << perm[a]) | (1 << perm[b]) for a, b in liste))
    alle = sorted(set(alle), key=sorted)
    assert len(alle) == 150 and set().union(*alle) <= set(paare)
    ergebnis = {}
    for strafe in (1, 10):
        unterschiede = [
            _betreiberwert(_rechnung_mit_plaenen(sorted(p), 2), gewinn, strafe) - _betreiberwert(_ueber_die_tage(sorted(p), 2), gewinn, strafe)
            for p in alle
        ]
        assert min(unterschiede) >= -1e-6
        ergebnis[strafe] = (sum(u > 0.005 for u in unterschiede), max(unterschiede))
    assert ergebnis[1][0] == 150 and ergebnis[1][1] == pytest.approx(0.569, abs=0.002)
    assert ergebnis[10][0] == 0
    for text in ["0,57 Euro", "150 Listen", "Strafe 10", "Strafe 1 "]:
        _zahl_im_readme(text)


def test_die_testzahl_im_readme():
    """Zählt die Testfunktionen samt Parametrisierung wie `pytest --collect-only` und vergleicht mit der README."""
    treffer = re.search(r"\*\*(\d+) Tests\*\*", README)
    assert treffer
    import subprocess
    import sys

    aus = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests"], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300).stdout
    gesammelt = re.search(r"(\d+) tests? collected", aus)
    assert gesammelt and int(gesammelt.group(1)) == int(treffer.group(1))
