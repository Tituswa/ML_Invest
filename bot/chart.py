"""
Diagramm: Depotwert des Bots gegen SPY (reports/performance.svg).

Beide Linien starten bei 100, damit man sie auf einer Achse vergleichen kann
(+5 % = 105). Das Diagramm ist eine einfache SVG Datei, die GitHub direkt im
Bericht anzeigt. Die Zahlen dazu stehen in reports/equity_log.csv.

Farben: geprüft mit dem Palettenprüfer (farbenblindensicher). Weil das Orange
auf Weiß wenig Kontrast hat, steht an jedem Linienende eine Beschriftung.
"""

from __future__ import annotations

from html import escape

import pandas as pd

W, H = 720, 340
LEFT, RIGHT, TOP, BOTTOM = 56, 150, 64, 40

STYLE = """
  svg { --ring: #ffffff; } .surface { fill: #ffffff; } .grid { stroke: #e6e6e6; } .axis { stroke: #cccccc; }
  .t1 { fill: #191919; } .t2 { fill: #666666; }
  .s1 { stroke: #257de0; } .s2 { stroke: #f47230; } .k1 { fill: #257de0; } .k2 { fill: #f47230; }
  .leader { stroke: #999999; }
  @media (prefers-color-scheme: dark) {
    svg { --ring: #191919; } .surface { fill: #191919; } .grid { stroke: #333333; } .axis { stroke: #4d4d4d; }
    .t1 { fill: #efefef; } .t2 { fill: #9c9c9c; }
    .s1 { stroke: #338ced; } .s2 { stroke: #e76624; } .k1 { fill: #338ced; } .k2 { fill: #e76624; }
    .leader { stroke: #777777; }
  }
  text { font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; }
"""


def _fmt_pct(v: float) -> str:
    return f"{v:+.1f} %".replace(".", ",").replace("-", "−")


def _nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    span = max(hi - lo, 1e-9)
    raw = span / n
    step = min((s for s in [0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5, 10, 20, 25, 50] if s >= raw), default=100)
    start = (lo // step) * step
    ticks, t = [], start
    while not ticks or ticks[-1] < hi:  # bis der höchste Wert abgedeckt ist
        ticks.append(round(t, 4))
        t += step
    return ticks


def performance_svg(log: pd.DataFrame) -> str | None:
    """SVG Text aus equity_log (Spalten date, equity, benchmark). None bei weniger als 2 Tagen."""
    df = log.dropna(subset=["equity"]).copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    if len(df) < 2:
        return None
    series = {"ML Bot": df["equity"] / df["equity"].iloc[0] * 100}
    if df["benchmark"].notna().all():
        series["SPY (S&P 500)"] = df["benchmark"] / df["benchmark"].iloc[0] * 100

    lo = min(min(s.min() for s in series.values()), 100)
    hi = max(max(s.max() for s in series.values()), 100)
    pad = max((hi - lo) * 0.08, 0.3)
    ticks = _nice_ticks(lo - pad, hi + pad)
    y_lo, y_hi = ticks[0], ticks[-1]
    pw, ph = W - LEFT - RIGHT, H - TOP - BOTTOM
    n = len(df)

    def x(i: int) -> float:
        return LEFT + pw * i / (n - 1)

    def y(v: float) -> float:
        return TOP + ph * (1 - (v - y_lo) / (y_hi - y_lo))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'role="img" aria-label="Depotwert des ML Bots gegen SPY, Start gleich 100">',
           f"<style>{STYLE}</style>", f'<rect class="surface" width="{W}" height="{H}" rx="8"/>',
           f'<text class="t1" x="{LEFT}" y="26" font-size="16" font-weight="600">'
           f"Depotwert gegen SPY (Start = 100)</text>"]
    # Legende (immer da, zusätzlich zu den Beschriftungen am Linienende)
    lx = LEFT
    for k, name in enumerate(series, start=1):
        out.append(f'<rect class="k{k}" x="{lx}" y="38" width="14" height="3" rx="1.5"/>')
        out.append(f'<text class="t2" x="{lx + 20}" y="44" font-size="12">{escape(name)}</text>')
        lx += 20 + 8 * len(name) + 24
    # Raster und y Achse
    for t in ticks:
        out.append(f'<line class="grid" x1="{LEFT}" x2="{LEFT + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke-width="1"/>')
        label = f"{t:g}".replace(".", ",")
        out.append(f'<text class="t2" x="{LEFT - 8}" y="{y(t) + 4:.1f}" font-size="11" text-anchor="end">'
                   f"{label}</text>")
    out.append(f'<line class="axis" x1="{LEFT}" x2="{LEFT + pw}" y1="{y(100):.1f}" y2="{y(100):.1f}" stroke-width="1"/>')
    # x Achse: Anfang, Ende und bis zu 4 Daten dazwischen
    idx = sorted({0, n - 1, *[round(i * (n - 1) / 5) for i in range(1, 5)]}) if n > 6 else list(range(n))
    for i in idx:
        out.append(f'<text class="t2" x="{x(i):.1f}" y="{H - 14}" font-size="11" text-anchor="middle">'
                   f'{df["date"].iloc[i].strftime("%d.%m.%y")}</text>')
    # Linien (2px, runde Enden), danach Beschriftungen am Ende
    ends = []
    for k, (name, s) in enumerate(series.items(), start=1):
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s))
        out.append(f'<polyline class="s{k}" points="{pts}" fill="none" stroke-width="2" '
                   f'stroke-linejoin="round" stroke-linecap="round"/>')
        out.append(f'<circle class="k{k}" cx="{x(n - 1):.1f}" cy="{y(s.iloc[-1]):.1f}" r="4" '
                   f'style="stroke: var(--ring)" stroke-width="2"/>')
        ends.append([y(s.iloc[-1]), k, name, s.iloc[-1] - 100])
    # Beschriftungen bei Bedarf auseinanderschieben, mit Verbindungslinie zum Linienende
    ends.sort()
    label_y = [e[0] for e in ends]
    for j in range(1, len(label_y)):
        label_y[j] = max(label_y[j], label_y[j - 1] + 30)
    for (end_y, k, name, change), ly in zip(ends, label_y):
        lx = LEFT + pw + 14
        if abs(ly - end_y) > 1:
            out.append(f'<line class="leader" x1="{LEFT + pw + 6}" y1="{end_y:.1f}" x2="{lx - 2}" '
                       f'y2="{ly:.1f}" stroke-width="1"/>')
        out.append(f'<rect class="k{k}" x="{lx}" y="{ly - 9:.1f}" width="10" height="3" rx="1.5"/>')
        out.append(f'<text class="t1" x="{lx + 14}" y="{ly - 3:.1f}" font-size="12" font-weight="600">'
                   f'{escape(name)}</text>')
        out.append(f'<text class="t2" x="{lx + 14}" y="{ly + 12:.1f}" font-size="12">{_fmt_pct(change)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def write_performance_chart(log: pd.DataFrame, path) -> bool:
    svg = performance_svg(log)
    if svg is None:
        return False
    path.write_text(svg, encoding="utf-8")
    return True
