"""Das Bild: Linien als Kreise, erlaubte Pläne als Striche. Alle Achsen sind gesperrt (fixedrange)."""

import plotly.graph_objects as go

import kpl_constants as C


def _ring_kanten(ring) -> set:
    if not ring:
        return set()
    return {"".join(sorted((ring[i], ring[(i + 1) % len(ring)]))) for i in range(len(ring))}


def figur_netz(lage: dict, plaene, texte: dict, hover: dict, ring=None, hoehe: int = 320) -> go.Figure:
    """`lage`: Linie -> (x, y); `texte`: Zahlen im Kreis je abgedeckter Linie (fehlende Linien erscheinen grau)."""
    fig = go.Figure()
    markiert = _ring_kanten(ring)
    for plan in plaene:
        if len(plan) != 2:
            continue
        (x0, y0), (x1, y1) = lage[plan[0]], lage[plan[1]]
        farbe, breite = (C.COLOR_RING, 7) if plan in markiert else (C.COLOR_PLAN, 3)
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", line=dict(color=farbe, width=breite), hoverinfo="skip", name=plan))
    einzeln = [p for p in plaene if len(p) == 1]
    if einzeln:
        fig.add_trace(go.Scatter(x=[lage[p][0] for p in einzeln], y=[lage[p][1] for p in einzeln], mode="markers", hoverinfo="skip",
                                 marker=dict(size=88, symbol="circle-open", color=C.COLOR_PLAN, line=dict(width=3)), name="Plan aus einer Linie"))
    namen = list(lage)
    fig.add_trace(go.Scatter(
        x=[lage[n][0] for n in namen], y=[lage[n][1] for n in namen], mode="markers+text", name="Linien",
        marker=dict(size=74, color=[C.COLOR_KNOTEN if n in texte else C.COLOR_KNOTEN_LEER for n in namen],
                    line=dict(width=2, color=C.COLOR_KNOTEN_RAND)),
        text=[f"<b>{n}</b><br>{texte.get(n, '–')}" for n in namen], textposition="middle center",
        textfont=dict(color=C.COLOR_TEXT, size=11),
        customdata=[hover.get(n, f"Linie {n}: in keinem Plan") for n in namen], hovertemplate="%{customdata}<extra></extra>",
    ))
    xs, ys = [p[0] for p in lage.values()], [p[1] for p in lage.values()]
    fig.update_xaxes(visible=False, range=[min(xs) - 0.75, max(xs) + 0.75], fixedrange=True)
    fig.update_yaxes(visible=False, range=[min(ys) - 0.6, max(ys) + 0.6], fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    return fig
