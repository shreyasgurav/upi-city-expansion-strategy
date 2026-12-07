"""Step 9: the GitHub Pages site, reports/index.html.

A Plotly district map of India with a metric dropdown, two interactive charts, and the static charts.
Plotly is loaded from its CDN, so the page is one HTML file plus the images folder and a small
GeoJSON file written next to it.

Also writes data/processed/district_geo_match.csv (how each map shape was matched to Pulse).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from charts import BLUE, GREY, INK, ORANGE, SEQ, SERIES  # noqa: E402
from config import CANDIDATES, EXTERNAL, LATEST, PROCESSED, WEIGHTS  # noqa: E402
from geo_match import load_geo, match  # noqa: E402

REPORTS = ROOT / "reports"
LOG_TICKS = [6, 7, 8, 9]
LOG_TEXT = ["10 lakh", "1 crore", "10 crore", "100 crore"]
METRICS = [
    ("txn_l4q", "PhonePe transactions, last 4 quarters", "log", "{:,.0f}"),
    ("txn_yoy", "Growth vs the 4 quarters before", "pct", "{:.1%}"),
    ("txn_per_user_per_quarter", "Transactions per registered user per quarter", "lin", "{:.1f}"),
    ("merchants_per_1k_users", "Registered merchants per 1,000 registered users", "lin", "{:.0f}"),
    ("avg_txn_value_inr", "Average transaction value (₹)", "lin", "₹{:,.0f}"),
]


def clockwise(geom):
    """Plotly's map (d3-geo) wants outer rings clockwise. GeoJSON files use the opposite, and then
    d3 fills the whole world except the district. Flip the rings."""
    if isinstance(geom, Polygon):
        return orient(geom, sign=-1.0)
    if isinstance(geom, MultiPolygon):
        return MultiPolygon([orient(g, sign=-1.0) for g in geom.geoms])
    return geom


def round_coords(geom, nd=3):
    def r(c):
        if isinstance(c[0], (list, tuple)):
            return [r(x) for x in c]
        return [round(c[0], nd), round(c[1], nd)]
    g = mapping(geom)
    return {"type": g["type"], "coordinates": r(g["coordinates"])}


def build_geo(pulse: pd.DataFrame):
    adm2, adm1 = load_geo(EXTERNAL / "geoboundaries")
    m = match(adm2, adm1, pulse)
    m.to_csv(PROCESSED / "district_geo_match.csv", index=False)
    feats = []
    for f, (_, r) in zip(adm2["features"], m.iterrows()):
        geom = clockwise(shape(f["geometry"]).simplify(0.01, preserve_topology=True))
        key = f"{r.state}|{r.pulse_district}" if isinstance(r.pulse_district, str) else f"nomatch|{r.shape_id}"
        feats.append({"type": "Feature", "id": r.shape_id, "properties": {"key": r.shape_id, "name": r.map_name},
                      "geometry": round_coords(geom)})
    geo = {"type": "FeatureCollection", "features": feats}
    return geo, m


def choropleth(pulse: pd.DataFrame, geo: dict, m: pd.DataFrame) -> go.Figure:
    d = m.merge(pulse, left_on=["state", "pulse_district"], right_on=["state", "district"], how="left")
    d["label"] = d.pulse_district.fillna(d.map_name).str.title() + ", " + d.state.str.replace("-", " ").str.title()
    zs, texts = {}, {}
    for col, lab, scale, fmt in METRICS:
        v = d[col].astype(float)
        zs[col] = np.log10(v) if scale == "log" else v
        texts[col] = [f"{l}<br>{lab}: {fmt.format(x)}" if pd.notna(x) else f"{l}<br>no Pulse match" for l, x in zip(d.label, v)]

    def bounds(col):
        v = zs[col].dropna()
        return float(v.quantile(0.02)), float(v.quantile(0.98))

    colorscale = [[i / (len(SEQ) - 1), c] for i, c in enumerate(SEQ)]
    first = METRICS[0][0]
    lo, hi = bounds(first)
    fig = go.Figure(go.Choropleth(
        geojson=geo, locations=d.shape_id, featureidkey="properties.key", z=zs[first], text=texts[first],
        hovertemplate="%{text}<extra></extra>", colorscale=colorscale, zmin=lo, zmax=hi,
        marker_line_color="white", marker_line_width=0.3,
        colorbar=dict(title=dict(text="Transactions (log scale)", side="right"), thickness=12, len=0.6,
                      tickvals=LOG_TICKS, ticktext=LOG_TEXT)))
    cm = pd.read_csv(PROCESSED / "city_metrics.csv")
    pk = pd.read_csv(PROCESSED / "decision.csv").query("pick").city.tolist()
    centroids = {}
    for f in geo["features"]:
        centroids[f["properties"]["key"]] = shape(f["geometry"]).centroid
    pts = []
    for city, c in CANDIDATES.items():
        ids = d[(d.state == c["state"]) & d.pulse_district.isin(c["districts"])].shape_id
        if len(ids):
            p = centroids[ids.iloc[0]]
            pts.append((city, p.y, p.x, city in pk))
    for flag, color, size in [(True, ORANGE, 11), (False, INK, 7)]:
        sel = [p for p in pts if p[3] == flag]
        fig.add_trace(go.Scattergeo(lat=[p[1] for p in sel], lon=[p[2] for p in sel], text=[p[0] for p in sel],
                                    mode="markers+text",
                                    textposition=[{"Indore": "bottom center", "Bengaluru": "middle left", "Ahmedabad": "top left",
                                                   "Nashik": "bottom center"}.get(p[0], "middle right") for p in sel],
                                    marker=dict(size=size, color=color, line=dict(color="white", width=1.5)),
                                    textfont=dict(size=12 if flag else 10, color=INK,
                                                  shadow="1px 1px 2px white, -1px -1px 2px white, 1px -1px 2px white, -1px 1px 2px white"),
                                    hoverinfo="text", name="Recommended city" if flag else "Other candidate", showlegend=True))
    buttons = []
    for col, lab, scale, fmt in METRICS:
        lo, hi = bounds(col)
        title = "Transactions (log scale)" if scale == "log" else lab
        ticks = dict(tickvals=[LOG_TICKS], ticktext=[LOG_TEXT]) if scale == "log" else dict(tickvals=[None], ticktext=[None])
        tickfmt = {"pct": ".0%", "lin": ""}.get(scale, "")
        buttons.append(dict(label=lab, method="restyle",
                            args=[{"z": [zs[col]], "text": [texts[col]], "zmin": [lo], "zmax": [hi],
                                   "colorbar.title.text": [title], "colorbar.tickvals": ticks["tickvals"],
                                   "colorbar.ticktext": ticks["ticktext"], "colorbar.tickformat": [tickfmt]}, [0]]))
    fig.update_layout(
        updatemenus=[dict(buttons=buttons, direction="down", x=0.0, xanchor="left", y=1.08, yanchor="top",
                          bgcolor="white", bordercolor="#C8CCD2")],
        geo=dict(fitbounds="locations", visible=False, projection_type="mercator"),
        margin=dict(l=0, r=0, t=40, b=0), height=720, paper_bgcolor="white",
        legend=dict(x=0.01, y=0.02, bgcolor="rgba(255,255,255,0.8)"),
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color=INK))
    return fig


def scorecard_fig() -> go.Figure:
    s = pd.read_csv(PROCESSED / "scorecard.csv").sort_values("total_score")
    labels = {"size": "Size", "growth": "Growth", "engagement": "Engagement", "competition": "Competition", "ops_ease": "Ease of ops"}
    fig = go.Figure()
    for i, p in enumerate(["size", "growth", "engagement", "competition", "ops_ease"]):
        fig.add_bar(y=s.city, x=WEIGHTS[p] * s[f"score_{p}"], orientation="h", name=f"{labels[p]} ({WEIGHTS[p]:.0%})",
                    marker=dict(color=SERIES[i], line=dict(color="white", width=1.5)),
                    customdata=s[f"score_{p}"], hovertemplate="%{y}: " + labels[p] + " score %{customdata:.0f} of 100, adds %{x:.1f}<extra></extra>")
    fig.update_layout(barmode="stack", height=420, margin=dict(l=10, r=10, t=10, b=40), plot_bgcolor="white",
                      xaxis=dict(title="Weighted score", gridcolor="#ECEEF1"), legend=dict(orientation="h", y=-0.18, traceorder="normal"),
                      font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color=INK))
    return fig


def cash_fig() -> go.Figure:
    p = pd.read_csv(PROCESSED / "city_pnl_monthly.csv").query("scenario == 'Base'")
    pk = pd.read_csv(PROCESSED / "decision.csv").query("pick").sort_values("rank").city.tolist()
    fig = go.Figure()
    for c in p.city.unique():
        g = p[p.city == c]
        is_pk = c in pk
        fig.add_scatter(x=g.month, y=g.cumulative_cash / 1e5, name=c, mode="lines",
                        line=dict(color=SERIES[pk.index(c)] if is_pk else "#d5d9df", width=3 if is_pk else 1.5),
                        hovertemplate=c + ", month %{x}: ₹%{y:,.1f} lakh<extra></extra>", visible=True if is_pk else "legendonly")
    fig.add_hline(y=0, line_color=GREY, line_width=1)
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=40), plot_bgcolor="white",
                      xaxis=dict(title="Month after launch", gridcolor="#ECEEF1"),
                      yaxis=dict(title="Cumulative cash (₹ lakh)", gridcolor="#ECEEF1"),
                      font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color=INK))
    return fig


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UPI city expansion: which 3 cities next</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js" charset="utf-8"></script>
<style>
  body {{ font-family: Inter, "Segoe UI", Arial, sans-serif; color: #191919; margin: 0; background: #fafbfc; }}
  main {{ max-width: 1060px; margin: 0 auto; padding: 28px 20px 60px; }}
  h1 {{ font-size: 28px; margin: 0 0 6px; }}
  h2 {{ font-size: 20px; margin: 36px 0 8px; }}
  p, li {{ line-height: 1.55; font-size: 15px; }}
  .sub {{ color: #666; margin-top: 0; }}
  .card {{ background: white; border: 1px solid #e3e6ea; border-radius: 10px; padding: 16px 18px; margin: 14px 0; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }}
  .kpi {{ background: white; border: 1px solid #e3e6ea; border-radius: 10px; padding: 12px 14px; }}
  .kpi b {{ display: block; font-size: 24px; margin-top: 4px; }}
  .kpi span {{ color: #666; font-size: 13px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
  th, td {{ text-align: left; padding: 7px 8px; border-bottom: 1px solid #eceef1; }}
  th {{ background: #f2f4f7; }}
  td.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
  tr.pick td {{ font-weight: 600; }}
  img {{ max-width: 100%; border: 1px solid #eceef1; border-radius: 8px; background: white; }}
  .note {{ color: #666; font-size: 13px; }}
  a {{ color: #1757ac; }}
</style>
</head>
<body><main>
<h1>Which 3 cities should a Mumbai soundbox startup open next?</h1>
<p class="sub">A portfolio case study using PhonePe Pulse district data (to {latest}), Census 2011 and an Excel model. The company is fictional; its prices and costs are assumptions.</p>

<div class="card">
<p><b>Answer: Hyderabad, Surat and Ahmedabad.</b> Open Surat first as a test, then Ahmedabad (same state, shared set-up), then Hyderabad (a large market that needs the most cash).
Each city covers its running costs within about 6 to 7 months in the Base case, but the money put in does not come back within 24 months.
It comes back sooner only if price, churn or app take-up beat the Base case, so the plan comes with kill criteria.</p>
</div>

<div class="kpis">
{kpis}
</div>

<h2>District map</h2>
<p class="note">Pick a metric in the menu. Darker = higher. Pulse covers PhonePe only, so levels partly reflect PhonePe's market share in each state. Grey districts have no Pulse match (mostly districts created after 2021). Map: geoBoundaries (ODbL), 2021 boundaries.</p>
<div class="card">{map_div}</div>

<h2>Candidate cities</h2>
<div class="card">{table}</div>

<h2>How the cities were scored</h2>
<p class="note">Five pillars, each scaled 0 to 100 across the 10 candidates, then weighted. Hover a bar for the pillar score.</p>
<div class="card">{score_div}</div>

<h2>Cash per city, Base case</h2>
<p class="note">Click a city in the legend to add it. Includes launch cost, devices, field sales and fixed costs.</p>
<div class="card">{cash_div}</div>

<h2>More charts</h2>
{images}

<h2>Files</h2>
<ul>
<li><a href="{repo}/blob/main/docs/memo.md">Decision memo</a> and <a href="{repo}/blob/main/docs/methodology.md">methodology</a></li>
<li><a href="{repo}/blob/main/model/UPI_City_Expansion_Model.xlsx">Excel model</a> (12 sheets, live formulas, scenario switch)</li>
<li><a href="{repo}/blob/main/deck/UPI_City_Expansion.pptx">6-slide deck</a></li>
<li><a href="{repo}/blob/main/docs/assumptions_and_sources.md">Every assumption and source</a></li>
</ul>
<p class="note">Data: PhonePe Pulse, CDLA-Permissive-2.0. Census 2011 via Wikipedia (CC BY-SA 4.0). MoSPI Sixth Economic Census. District map: geoBoundaries IND ADM2 (ODbL 1.0).</p>
</main></body></html>
"""


def city_table() -> str:
    m = pd.read_csv(PROCESSED / "city_metrics.csv").query("is_candidate").set_index("city")
    d = pd.read_csv(PROCESSED / "decision.csv").set_index("city").sort_values("rank")
    rows = []
    for city, r in d.iterrows():
        mm = m.loc[city]
        be = "not in 24 months" if pd.isna(r.breakeven_month) else f"month {int(r.breakeven_month)}"
        rows.append(f"<tr class='{'pick' if r.pick else ''}'><td>{int(r['rank'])}</td><td>{city}{' (pick)' if r.pick else ''}</td>"
                    f"<td class='n'>{r.total_score:.1f}</td><td class='n'>{mm.txn_yoy:.1%}</td>"
                    f"<td class='n'>{mm.urban_pop_2011 / 1e6:.1f}</td><td class='n'>{mm.registered_merchants / 1e5:.1f}</td>"
                    f"<td class='n'>{r.som_shops:,.0f}</td><td>{be}</td><td class='n'>{r.peak_cash_need / 1e5:,.0f}</td></tr>")
    head = ("<tr><th>Rank</th><th>City</th><th>Score</th><th>Txn growth</th><th>Urban pop. 2011 (mn)</th>"
            "<th>PhonePe merchants (lakh)</th><th>Shops we can hold (SOM)</th><th>Covers running costs</th><th>Peak cash (₹ lakh)</th></tr>")
    return f"<table>{head}{''.join(rows)}</table>"


def main():
    pulse = pd.read_csv(PROCESSED / "district_latest.csv")
    geo, m = build_geo(pulse)
    fig = choropleth(pulse, geo, m)
    u = pd.read_csv(PROCESSED / "unit_economics.csv").query("scenario == 'Base' and cost == 'non-metro'").iloc[0]
    dec = pd.read_csv(PROCESSED / "decision.csv").query("pick")
    kpis = "".join(f"<div class='kpi'><span>{a}</span><b>{b}</b></div>" for a, b in [
        ("Picks", ", ".join(dec.sort_values("rank").city)),
        ("Revenue per shop per month", f"₹{u.arpu:,.0f}"),
        ("Payback per shop (with churn)", f"{u.payback_months:.0f} months"),
        ("LTV / CAC, Base case", f"{u.ltv_to_cac:.2f}x"),
        ("Peak cash, 3 cities", f"₹{dec.peak_cash_need.sum() / 1e7:.1f} crore"),
    ])
    imgs = [("scorecard", "Scorecard"), ("growth_vs_size", "Growth vs size"), ("unit_economics", "Unit economics"),
            ("tornado", "Tornado"), ("payback_grid", "Payback grid"), ("city_cash", "City cash"),
            ("forecast", "Forecast"), ("national_mix", "Payment mix")]
    images = "".join(f"<div class='card'><img src='images/{n}.png' alt='{a}'></div>" for n, a in imgs)
    cfg = {"displaylogo": False, "responsive": True}
    html = PAGE.format(
        latest=LATEST, kpis=kpis, table=city_table(), images=images,
        repo="https://github.com/shreyasgurav/upi-city-expansion-strategy",
        map_div=fig.to_html(full_html=False, include_plotlyjs=False, config=cfg),
        score_div=scorecard_fig().to_html(full_html=False, include_plotlyjs=False, config=cfg),
        cash_div=cash_fig().to_html(full_html=False, include_plotlyjs=False, config=cfg))
    (REPORTS / "index.html").write_text(html)
    print(f"wrote reports/index.html ({(REPORTS / 'index.html').stat().st_size / 1e6:.1f} MB); "
          f"map shapes matched {(m.method != 'no match').sum()} of {len(m)}")


if __name__ == "__main__":
    main()
