# Nicht jeder Plan ist erlaubt – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kontrollplaene-demo.streamlit.app/)**

Eine kleine Konzept-Demo zur Fahrkartenkontrolle. Ein Verkehrsbetrieb kontrolliert seine Linien zufällig. Eine Rechnung nennt für jede Linie die **Kontrollwahrscheinlichkeit**, also den Anteil der Tage, an denen sie geprüft wird. **Lässt sich jede so ausgerechnete Verteilung auch als Einsatzplan fahren?**

**Nein, nicht immer.** Bei vier Linien und zwei Teams mit den erlaubten Plänen AB, BC, AC und D verspricht die Rechnung jeder Linie 80 % der Tage, möglich sind 75 %.

**Voraussetzungen:** Jedes Team fährt je Tag höchstens einen erlaubten Plan, zwei Kontrollen derselben Linie zählen einmal, und ein Team darf eine Linie seines Plans auslassen. „Nur bei ungeradem Ring“ gilt nur für gleiche Teams und Pläne aus höchstens zwei Linien. „Nein, nicht immer“ heißt: Es gibt mindestens eine Verteilung der Rechnung, die nicht geht, nicht: der beste Plan eines Spiels ist betroffen.

## Modell

Gegeben sind sechs Linien A bis F, eine Liste erlaubter Pläne (einzelne Linien oder Paare) und die Zahl gleicher Teams (2 oder 3). Die **Rechnung mit Plänen** legt je Plan nur den Anteil der Tage fest (über die Teams summiert höchstens die Teamzahl); die Kontrollwahrscheinlichkeit einer Linie ist die Summe der Anteile ihrer Pläne, höchstens 1. Die **Wahrheit** ist eine Mischung aller Tage, an denen jedes Team höchstens einen Plan fährt. Verglichen werden zwei Größen:

- **Gleicher Wunsch:** der größte gemeinsame Anteil für alle Linien, die in einem Plan vorkommen, „versprochen“ (Rechnung) gegen „möglich“ (Tage).
- **Ungünstigster Wunsch:** der Bruchteil λ, der vom ungünstigsten Wunsch der Rechnung auf allen Linien zugleich herstellbar ist (1 = jeder Wunsch geht).

Die Formeln stehen im Expander „📐 Mathematische Formulierung“ der App. In der App ist nichts gewürfelt; alles wird live gerechnet (Messung auf dem Entwicklungsrechner, nicht im Test: meist unter 0,5 s je Liste, einzelne Listen bis rund 1 s; in der Cloud länger).

## Die vier Vorgaben (Werte je Linie)

| Vorgabe | Linien, Teams | versprochen | möglich |
|---|---|---|---|
| Dreieck plus Linie | 4, 2 | 80 % | 75 % |
| Zwei Dreiecke (Korzhyk u. a.) | 6, 3 | 100 % | 83,3 % |
| Schichtblöcke AB, BC, CD, DE | 5, 2 | 66,7 % | 66,7 % |
| Jede Linie einzeln | 4, 2 | 50 % | 50 % |

Beim „Dreieck plus Linie“ ist der ungünstigste Wunsch nur zu 6/7 herstellbar. Vier Tage zu je einem Viertel (ABD, BCD, ACD, ABC) geben jeder Linie 75 %. Das Bild mit zwei Dreiecken stammt im Kern von Korzhyk, Conitzer und Parr (2010, Figure 4); neu ist es hier nicht, und auch für das Beispiel mit vier Linien wird keine Neuheit behauptet.

## Befunde (vollständige Zählungen, in `tests/test_claims.py` nachgerechnet)

Listen erlaubter Pläne ohne Auszahlungen; „scheitert“ heißt λ < 1.

| Vorgaben (gleiche Teams) | Listen | scheitern mit 2 Teams | scheitern mit 3 Teams |
|---|---|---|---|
| 4 Linien, Paare | 63 | 0 | 0 |
| 5 Linien, Paare | 1.023 | 150 | 0 |
| 6 Linien, Paare | 32.767 | 14.905 | 490 |
| 4 Linien, Paare und Einzellinien | 1.023 | 32 | 0 |
| 5 Linien, Paare und Einzellinien | 32.767 | 6.560 | 80 |

- **Ohne ungeraden Ring** aus Linienpaaren scheitert keine dieser Listen. Ein Ring allein genügt aber nicht: Mit vier Linien und nur Paaren scheitert keine der 63 Listen, obwohl 23 davon einen Dreierring haben. Bei sechs Linien und drei Teams scheitern 490 der 27.591 Listen mit ungeradem Ring.
- Das kleinste λ der Zählungen mit Paaren ist 6/7 (5 und 6 Linien, 2 Teams) und 5/6 (6 Linien, 3 Teams).
- **Schichtblöcke** (zusammenhängende Teilstücke einer Strecke mit mindestens zwei Linien, 5 und 6 Linien, 2 und 3 Teams): 172 Blocklisten je Teamzahl, in denen kein Block in einem anderen liegt; keine scheitert.
- **Zwei verschiedene Teams** mit eigener Liste aus Paaren auf vier Linien (nicht Teil der App): 72 von 2.016 Listenpaaren scheitern.

## Ehrliche Grenzen

- Höchstens sechs Linien in der App; die Zählungen gelten nur für die genannten Größen.
- λ ist eine Aussage über den ungünstigsten Wunsch, nicht über den besten Plan eines bestimmten Spiels.
- Keine Zeiten, Wege oder Dienstregeln: Ein „Plan“ ist nur eine Menge von Linien.
- **In Euro** bringt die Lücke im Fahrkarten-Beispiel (fünf Linien mit Gewinn 9, 7, 5, 4, 2 Euro je Fahrt, Folgeschaden 0,5, Verzicht, zwei Teams) bei Strafe 10 in keiner der 1.023 Listen aus Linienpaaren einen Unterschied im Wert. Bei Strafe 1 liegt die Rechnung in den 150 Listen, die scheitern, über der Wahrheit (größter Unterschied 0,57 Euro je Tag). Andere Gewinne können anders ausfallen.
- Die Rechnung mit Plänen kann trotzdem richtig liegen. Für gleiche Teams mit Plänen aus höchstens zwei Linien findet man die beste Mischung von Tagen in polynomieller Zeit (Korzhyk u. a. 2010, Theorem 4): „Nicht umsetzbar“ heißt nicht „schwer“.

## Quellen

- D. Korzhyk, V. Conitzer, R. Parr (2010): *Complexity of computing optimal Stackelberg strategies in security resource allocation games*, AAAI-10. Gegenbeispiele (Figure 3 bis 5), Theorem 2 und 4 (Volltext gelesen).
- C. Kiekintveld, M. Jain, J. Tsai, J. Pita, F. Ordóñez, M. Tambe (2009): *Computing optimal randomized resource allocations for massive security games*, AAMAS 2009. Die Rechnung mit Plänen kann nicht umsetzbare Anteile liefern, mit Hinweis auf ungerade Ringe (Volltext gelesen).
- J. Letchford, V. Conitzer (2013): *Solving security games on graphs via marginal probabilities*, AAAI 2013. Gegenbeispiel mit fünf Linien in Reihe und zwei verschiedenen Teams (in Teilen gelesen).
- TRUSTS (Yin u. a. 2012) zur Fahrkartenkontrolle rechnet ein anderes Spiel, mit vielen Fahrgästen, die je entscheiden, ob sie eine Fahrkarte kaufen (in Teilen gelesen).

## Verifikation

**135 Tests**:

- **Handrechnung:** die Vorgabe „Dreieck plus Linie“ Schritt für Schritt (`tests/test_algorithm.py`).
- **Orakel** (`tests/test_oracle_kontrollplaene.py`): ein zweiter Rechenweg ohne die Kernmodule, ein LP über alle Tage für „versprochen“, „möglich“ und λ, gezogene Wünsche der Rechnung mit Plänen, und die Zählungen für 4 Linien und 5 Linien mit Paaren über die Ecken des Gegenpolyeders statt der konvexen Hülle.
- **Zahlen** (`tests/test_claims.py`): die Ergebniszahlen aus README und App (ohne Rechenzeit).
- **Verdikte, Randfälle, Presets, Layout, AppTest, Footer, Laufzeit-Importe, Modul-Neuladen.**

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `kpl_constants.py` | Linien, Pläne, Vorgaben, Presets, Farben |
| `kpl_plaene.py` | erlaubte Pläne als Linienmengen, Aufzählung der Tage |
| `kpl_rechnung.py` | die beiden linearen Programme (versprochen, möglich) |
| `kpl_umsetzbar.py` | λ und ungünstigster Wunsch über die Seitenflächen, ungerader Ring |
| `kpl_evaluation.py` | Kennzahlen und Verdikte |
| `kpl_visualization.py` | das Bild (Plotly, Achsen gesperrt) |
| `kpl_pdf_export.py` | PDF-Bericht der gewählten Vorgabe |
| `kpl_presets.py`, `kpl_layout.py` | Schnellstart und Permalink, fester Kopf |
| `kpl_rng.py` | SplitMix64 (nur für die Zufallsstichproben der Tests) |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

- Keine Auszahlungen in der App und keine verschiedenen Teams im Baukasten (beides hätte mehr Bedienelemente gebraucht; die Zählungen dazu stehen oben).
- Keine Zeiten, Wege oder Dienstregeln. Wie man Pläne für Streifen in einem Netz sucht, zeigt [streifen-im-netz-demo](https://github.com/sebastianhanisch-net/streifen-im-netz-demo).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 17831
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
