"""Nicht jeder Plan ist erlaubt - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Fahrkartenkontrolle: Eine Rechnung verteilt Kontrollwahrscheinlichkeiten über erlaubte Pläne (Mengen von Linien). Lässt sich jede solche
Verteilung auch als Folge von Tagen fahren? Alles ist numerisch gerechnet, nichts gewürfelt.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import kpl_constants as C
import kpl_evaluation as ev
from kpl_layout import dunkles_design, kopf_css
from kpl_pdf_export import bericht
from kpl_presets import (
    apply_vorgabe,
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from kpl_visualization import figur_netz

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Nicht jeder Plan ist erlaubt – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=200)
def _analyse(plaene, teams):
    return ev.analyse(plaene, teams)


def tages_tabelle(a) -> str:
    """Die Mischung der Tage als Markdown-Tabelle."""
    kopf = "| Anteil der Tage | " + " | ".join(f"Team {i + 1}" for i in range(a.teams)) + " | kontrolliert |\n"
    kopf += "|" + "---|" * (a.teams + 2) + "\n"
    return kopf + "\n".join(
        f"| {ev.prozent(anteil)} | " + " | ".join(belegung) + f" | {', '.join(linien)} |" for belegung, linien, anteil in a.tage
    )


def zahl(anteil: float) -> str:
    return ev.prozent(anteil).replace(" %", "")


def bild_hoehe(a, lage, schluessel):
    """Gleicher Wunsch: in jedem Kreis „versprochen / möglich“."""
    texte = {n: f"{zahl(a.versprochen)} / {zahl(a.moeglich)}" for n in a.linien}
    hover = {n: f"Linie {n}: versprochen {ev.prozent(a.versprochen)}, möglich {ev.prozent(a.moeglich)}" for n in a.linien}
    st.plotly_chart(figur_netz(lage, a.plaene, texte, hover), width="stretch", key=schluessel, config={"displayModeBar": False})


STRICHE = "Striche sind erlaubte Pläne aus zwei Linien, ein zweiter Ring um einen Kreis ist ein Plan aus einer Linie."

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in kpl_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🗓️ Nicht jeder Plan ist erlaubt")
st.markdown(
    """
Ein Verkehrsbetrieb kontrolliert seine Linien zufällig, damit niemand weiß, wo. Eine Rechnung nennt für jede Linie die **Kontrollwahrscheinlichkeit**,
also den Anteil der Tage, an denen sie geprüft wird. Lässt sich jede so ausgerechnete Verteilung auch als **Einsatzplan** fahren?

**Nein, nicht immer.** Bei vier Linien und zwei Teams, die nur die Pläne AB, BC, AC oder D fahren dürfen, verspricht die Rechnung jeder Linie
**80 %** der Tage; möglich sind **75 %**. Weiter unten: die Rechnung zum **Selbstbauen**, **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert der Vergleich", expanded=True):
    st.markdown(
        """
1. Ein **Team** fährt je Tag höchstens einen **erlaubten Plan**, eine Menge von Linien (etwa A und B). Es darf eine Linie seines Plans auslassen.
   Kontrollieren zwei Teams dieselbe Linie, zählt das nur einmal.
2. Die **Rechnung mit Plänen** legt nur Anteile fest: An welchem Anteil der Tage fährt ein Team welchen Plan? Die Kontrollwahrscheinlichkeit
   einer Linie ist die Summe der Anteile aller Pläne, die sie enthalten (höchstens 100 %).
3. Ein **Einsatzplan** muss dagegen für jeden Tag sagen, welches Team was fährt. Möglich ist nur, was eine Mischung solcher Tage ergibt.
4. **Beispiel** (Voreinstellung): Die Rechnung setzt D auf 80 % der Tage und AB, BC, AC auf je 40 %. Das sind zusammen 200 %, also zwei Teams, und jede
   Linie käme auf 80 %. Fahren lässt sich das nicht: Soll D an 80 % der Tage kontrolliert werden, steht an diesen Tagen ein Team auf D, und das
   andere deckt höchstens zwei der Linien A, B und C. An den übrigen 20 % sind es höchstens drei. Im Mittel ergibt das höchstens 2,2 kontrollierte Linien aus A, B, C
   je Tag, versprochen sind 2,4 (dreimal 80 %).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben

st.markdown("## 🎯 Ergebnis")
reiter_vergleich, reiter_bauen = st.tabs(["Versprochen und möglich", "Selbst bauen"])

# --- Reiter 1 ------------------------------------------------------------------------------------------------------------------------------

with reiter_vergleich:
    st.radio("Vorgabe", list(C.VORGABEN), format_func=C.PRESET_NAMEN.get, key="vorgabe_wahl", horizontal=True, on_change=apply_vorgabe,
             help="Die Wahl lädt die Vorgabe auch in den Reiter „Selbst bauen“.")
    vorgabe = st.session_state["vorgabe_wahl"]
    name, plaene, teams, linienzahl, lage = C.VORGABEN[vorgabe]
    a = _analyse(plaene, teams)
    st.caption(f"{linienzahl} Linien, {teams} Teams. Erlaubte Pläne je Team: {', '.join(a.plaene)}. Gewünscht ist für jede Linie derselbe Anteil.")
    links, rechts = st.columns(2)
    links.metric("Versprochen je Linie", ev.prozent(a.versprochen), help="Die Rechnung mit Plänen: nur Anteile, keine Tage.")
    rechts.metric("Möglich je Linie", ev.prozent(a.moeglich), help="Das Beste, was eine Folge von Tagen jeder Linie zugleich geben kann.")
    bild_hoehe(a, lage, "bild_vorgabe")
    st.caption(f"{STRICHE} In jedem Kreis: versprochen / möglich, in Prozent der Tage.")
    pdf_bereich = st.container()
    art, verdikt = ev.verdict_hoehe(a.versprochen, a.moeglich, a.lam)
    getattr(st, art)(verdikt)
    st.markdown("**So sehen die Tage aus**")
    st.markdown(tages_tabelle(a))
    st.caption("Eine Mischung von Tagen, die den möglichen Anteil erreicht; bei manchen Vorgaben gibt es andere, die dasselbe leisten.")

    with pdf_bereich:
        stand = (a.plaene, a.teams)
        if st.button("📄 PDF erstellen", key="pdf_knopf"):
            zeilen = [("Vorgabe", name), ("Linien", linienzahl), ("Teams", a.teams), ("Erlaubte Pläne", ", ".join(a.plaene)),
                      ("Versprochen je Linie", ev.prozent(a.versprochen)), ("Möglich je Linie", ev.prozent(a.moeglich))]
            zeilen += [(f"Tage mit Anteil {ev.prozent(anteil)}", "; ".join(f"Team {i + 1}: {p}" for i, p in enumerate(belegung)))
                       for belegung, _, anteil in a.tage]
            st.session_state["pdf"] = (bericht("Nicht jeder Plan ist erlaubt", zeilen, [verdikt]), stand)
        if st.session_state.get("pdf", (None, None))[1] == stand:
            st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="kontrollplaene.pdf", mime="application/pdf",
                               key="pdf_laden")

# --- Reiter 2 ------------------------------------------------------------------------------------------------------------------------------

with reiter_bauen:
    st.subheader("🔬 Welche Pläne machen die Rechnung zu gutgläubig?")
    st.multiselect("Erlaubte Pläne (für jedes Team dieselben)", list(C.ALLE_PLAENE), key="plaene_wahl",
                   help="Sechs Linien A bis F: einzelne Linien und alle 15 Paare.")
    st.radio("Teams", list(C.TEAMS_WAHL), key="teams_wahl", horizontal=True)
    st.caption("Zum Ausprobieren, mit zwei Teams: ein Ring aus drei Linien (AB, BC, AC) und ein Paar aus zwei anderen Linien (etwa DE). Bei AB, CF, DE, DF, EF "
               "ist der gleiche Wunsch möglich, obwohl nicht jeder Wunsch geht.")
    gewaehlt = tuple(st.session_state["plaene_wahl"])
    if not gewaehlt:
        st.info("Wählen Sie mindestens einen erlaubten Plan.")
    else:
        b = _analyse(gewaehlt, st.session_state["teams_wahl"])
        st.markdown("**1. Gleicher Wunsch** auf allen Linien, die in einem Plan vorkommen")
        links, rechts = st.columns(2)
        links.metric("Versprochen", ev.prozent(b.versprochen))
        rechts.metric("Möglich", ev.prozent(b.moeglich))
        art, text = ev.verdict_hoehe(b.versprochen, b.moeglich, b.lam)
        getattr(st, art)(text)
        st.markdown("**2. Ungünstigster Wunsch** der Rechnung")
        art, text = ev.verdict_ungunst(b.lam, b.ring)
        getattr(st, art)(text)
        if b.wunsch is None:
            bild_hoehe(b, C.SECHSECK, "bild_bauen")
            st.caption(f"{STRICHE} In jedem Kreis: versprochen / möglich beim gleichen Wunsch, in Prozent der Tage. Graue Linien kommen in keinem Plan vor.")
        else:
            texte = {n: f"{zahl(c)} / {zahl(b.lam * c)}" for n, c in b.wunsch.items()}
            hover = {n: f"Linie {n}: gewünscht {ev.prozent(c)}, herstellbar {ev.prozent(b.lam * c)}" for n, c in b.wunsch.items()}
            st.plotly_chart(figur_netz(C.SECHSECK, b.plaene, texte, hover, ring=b.ring), width="stretch", key="bild_bauen",
                            config={"displayModeBar": False})
            st.caption(f"{STRICHE} In jedem Kreis beim ungünstigsten Wunsch: gewünscht / herstellbar, in Prozent der Tage. "
                       "Graue Linien kommen in keinem Plan vor.")
            st.markdown(
                "| Linie | gewünscht | herstellbar |\n|---|---|---|\n"
                + "\n".join(f"| {n} | {ev.prozent(c)} | {ev.prozent(b.lam * c)} |" for n, c in b.wunsch.items())
            )
            st.caption("Der ungünstigste Wunsch muss nicht der einzige mit diesem Ergebnis sein. „Herstellbar“: derselbe Bruchteil jedes Wunschs, "
                       "zugleich auf allen Linien. Linien mit Wunsch 0 spielen für diesen Wunsch keine Rolle.")

sync_query_params({"vorgabe_wahl": st.session_state["vorgabe_wahl"], "plaene_wahl": st.session_state["plaene_wahl"],
                   "teams_wahl": st.session_state["teams_wahl"]})

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet |
|---|---|
| **Ein Plan ist nur eine Menge von Linien** | Keine Zeiten, Wege oder Dienstregeln. |
| **Alle Teams dürfen dasselbe** | Bei Teams mit verschiedenen Plänen kann es auch ohne ungeraden Ring scheitern: In einem Beispiel von Korzhyk u. a. (2010) mit vier Linien und zwei Teams verspricht die Rechnung jeder Linie 100 %, an einem Tag sind höchstens drei Linien kontrolliert. |
| **Pläne aus höchstens zwei Linien** | Die Aussage über ungerade Ringe gilt nur für gleiche Teams und Pläne aus einer oder zwei Linien. Mit längeren Plänen zeigen Korzhyk u. a. ebenfalls eine Lücke. |
| **Ein Ring allein genügt nicht** | Mit vier Linien und nur Paaren scheitert keine der 63 Listen, obwohl 23 davon einen Ring aus drei Linien haben. |
| **Ungünstigster Wunsch** | „Nicht jeder Wunsch geht“ heißt: Es gibt mindestens eine Verteilung der Rechnung, die nicht geht. Ob der beste Plan eines bestimmten Spiels betroffen ist, sagt das nicht. |
| **Die gröbere Rechnung liegt hier zufällig richtig** | Wer nur weiß, dass in der Voreinstellung ein Tag höchstens drei Linien deckt, kommt auch auf 75 %. Allgemein kennt diese Regel die Pläne nicht. |
| **Nicht umsetzbar heißt nicht unlösbar** | Für gleiche Teams mit Plänen aus höchstens zwei Linien lässt sich die beste Mischung von Tagen trotzdem in polynomieller Zeit finden (Korzhyk u. a. 2010, Theorem 4). |
"""
)
st.markdown(
    "Verwandt: [wie viel zu freie Wahrscheinlichkeiten den Wert einer Kontrollstrategie überschätzen](https://sebastianhanisch-kontrollspiel-demo.streamlit.app), "
    "[ungerade Ringe beim Matching](https://sebastianhanisch-edmonds-matching-demo.streamlit.app) und "
    "[Streifen im Netz, die sich ihre Pläne selbst suchen](https://sebastianhanisch-streifen-im-netz-demo.streamlit.app)."
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die erlaubten Pläne und die Zahl der Teams. Gefragt ist, welche Kontrollwahrscheinlichkeiten die Rechnung mit Plänen
zulässt ($Q$) und welche eine Folge von Tagen wirklich erreicht ($P$). Ein Tag legt je Team höchstens einen Plan fest.

| Symbol | Bedeutung |
|---|---|
| $t$ | Linie |
| $s \in S$ | erlaubter Plan, eine Menge von Linien |
| $k$ | Zahl der Teams |
| $d \in D$ | Tag: die Linien, die an diesem Tag höchstens kontrolliert werden |
| $y_s$ | Anteil der Tage, an denen Plan $s$ gefahren wird, über die Teams summiert |
| $x_d$ | Anteil der Tage vom Typ $d$ |
| $c_t$ | Kontrollwahrscheinlichkeit der Linie $t$ |
| $\lambda$ | herstellbarer Anteil des ungünstigsten Wunschs |

$$Q = \Big\{ c \in [0,1]^n : c_t \le \sum_{s \ni t} y_s,\ \sum_{s \in S} y_s \le k,\ y \ge 0 \Big\}$$

$$P = \Big\{ c \ge 0 : c_t \le \sum_{d \ni t} x_d,\ \sum_{d \in D} x_d = 1,\ x \ge 0 \Big\}$$

Immer ist $P \subseteq Q$. **Gleicher Wunsch:** größtes $h$ mit $h \in Q$ („versprochen“) bzw. $h \in P$ („möglich“) auf allen Linien, die in
einem Plan vorkommen. **Ungünstigster Wunsch:**

$$\lambda = \min_{c \in Q}\ \max \{\mu \le 1 : \mu c \in P\}$$

$P$ ist nach unten abgeschlossen, seine Seitenflächen sind $a \cdot c \le b$ mit $a \ge 0$. Deshalb ist $\lambda$ das kleinste
$b / \max_{c \in Q} a \cdot c$ über alle Seitenflächen (höchstens 1). Das Ergebnis wird mit einem zweiten Programm über die Tage nachgerechnet.

**Was die Literatur dazu sagt.** Besteht jeder Plan aus einer Linie, liefert der Satz von Birkhoff und von Neumann zu jeder Verteilung eine Mischung
von Tagen, auch bei verschiedenen Teams (Korzhyk u. a., Theorem 2). Für gleiche Teams, Pläne aus zwei Linien und ein Netz ohne ungeraden Ring
(„zweigeteilt“) geben sie an, mit demselben Satz (anders angewandt) eine beste Strategie zu finden; die Einzelheiten lassen sie aus.

**Einordnung.** In der Fachsprache ist das ein **Sicherheitsspiel**, ein **Stackelberg-Spiel**: Erst legt der Betreiber fest, dann wählt der Gegner.
Diese Demo rechnet keine Auszahlungen. Die Arbeit TRUSTS (Yin u. a. 2012) zur Fahrkartenkontrolle rechnet ein anderes Spiel, mit vielen
Fahrgästen, die je entscheiden, ob sie eine Fahrkarte kaufen.

**Literatur.** D. Korzhyk, V. Conitzer, R. Parr: *Complexity of computing optimal Stackelberg strategies in security resource allocation games*,
AAAI 2010 (Gegenbeispiele Figure 3 bis 5; das Bild mit zwei Dreiecken ist Figure 4). C. Kiekintveld, M. Jain, J. Tsai, J. Pita, F. Ordóñez,
M. Tambe: *Computing optimal randomized resource allocations for massive security games*, AAMAS 2009 (die Rechnung mit Plänen kann nicht
umsetzbare Anteile liefern, mit Hinweis auf ungerade Ringe). J. Letchford, V. Conitzer: *Solving security games on graphs via marginal
probabilities*, AAAI 2013 (Gegenbeispiel mit fünf Linien in Reihe und zwei verschiedenen Teams).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
