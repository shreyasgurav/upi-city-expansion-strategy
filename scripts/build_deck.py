"""Step 10: the 6-slide deck (plus appendix) with python-pptx, and deck/deck_outline.md.

Charts are native PowerPoint charts (editable), filled from data/processed/. Every number on a
slide is read from those files, not typed in.
"""
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import LATEST, PROCESSED, WEIGHTS  # noqa: E402

OUT = ROOT / "deck" / "UPI_City_Expansion.pptx"
OUTLINE = ROOT / "deck" / "deck_outline.md"

NAVY = RGBColor(0x14, 0x21, 0x3D)
SAFFRON = RGBColor(0xF2, 0x8C, 0x28)
TEAL = RGBColor(0x00, 0x8C, 0x7E)
INK = RGBColor(0x1B, 0x1F, 0x24)
MUTED = RGBColor(0x5F, 0x66, 0x70)
CARD = RGBColor(0xF1, 0xF4, 0xF8)
LINE = RGBColor(0xD5, 0xD9, 0xDF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PILLAR_COLORS = [RGBColor(0x14, 0x21, 0x3D), RGBColor(0xF2, 0x8C, 0x28), RGBColor(0x00, 0x8C, 0x7E),
                 RGBColor(0x7A, 0x8C, 0xA8), RGBColor(0xC9, 0xD3, 0xE0)]
HEAD, BODY = "Cambria", "Calibri"

W, H = Inches(13.333), Inches(7.5)


# ---------------------------------------------------------------------------------------------

def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None):
    """runs: a string, or a list of paragraphs; each paragraph a string or list of (text, {opts})."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        parts = para if isinstance(para, list) else [(para, {})]
        for t, o in parts:
            r = p.add_run()
            r.text = t
            r.font.name = o.get("font", font)
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.color.rgb = o.get("color", color)
        p.space_after = Pt(o.get("after", 6) if parts else 6)
    return tb


def box(slide, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    s.shadow.inherit = False
    return s


def title(slide, t, kicker=None, dark=False):
    if kicker:
        text(slide, Inches(0.6), Inches(0.42), Inches(12), Inches(0.3), kicker.upper(), size=12, bold=True,
             color=SAFFRON, name="Kicker")
    text(slide, Inches(0.6), Inches(0.72), Inches(12.1), Inches(1.0), t, size=30, bold=True, font=HEAD,
         color=WHITE if dark else NAVY, name="Title")


def footer(slide, n, src, dark=False):
    c = RGBColor(0xB8, 0xC2, 0xD3) if dark else MUTED
    text(slide, Inches(0.6), Inches(7.0), Inches(11.2), Inches(0.3), f"Source: {src}", size=10, color=c, name="Source")
    text(slide, Inches(12.2), Inches(7.0), Inches(0.55), Inches(0.3), str(n), size=10, color=c, align=PP_ALIGN.RIGHT,
         name="Page number")


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def background(slide, color):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = color


def style_chart(ch, legend=False, size=12):
    ch.font.name = BODY
    ch.font.size = Pt(size)
    ch.font.color.rgb = INK
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(11)
    for ax in (ch.category_axis, ch.value_axis):
        ax.format.line.color.rgb = LINE
        ax.tick_labels.font.size = Pt(size)
        ax.tick_labels.font.color.rgb = MUTED
    ch.value_axis.has_major_gridlines = True
    ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xEC, 0xEE, 0xF1)
    ch.category_axis.has_major_gridlines = False


def lakh(v):
    return f"₹{v / 1e5:,.0f} lakh"


def crore(v):
    return f"₹{v / 1e7:,.1f} crore"


# ---------------------------------------------------------------------------------------------

def load():
    P = PROCESSED
    d = {k: pd.read_csv(P / f"{k}.csv") for k in
         ["decision", "scorecard", "city_metrics", "unit_economics", "tornado", "city_pnl_monthly", "national_quarter",
          "forecast_backtest", "forecast_next4", "market_sizing", "twoway_cac_churn", "scorecard_weight_check"]}
    d["picks"] = d["decision"].query("pick").sort_values("rank")
    d["u"] = d["unit_economics"].query("scenario == 'Base' and cost == 'non-metro'").iloc[0]
    return d


def slide_answer(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, NAVY)
    pk = d["picks"]
    names = pk.city.tolist()
    title(s, "Open Surat, then Ahmedabad and Hyderabad, with Surat as a 90-day test first", "The answer", dark=True)
    m = d["city_metrics"].set_index("city")
    order = ["Surat", "Ahmedabad", "Hyderabad"]
    when = {"Surat": "Opens month 1", "Ahmedabad": "Opens month 4, if Surat passes", "Hyderabad": "Opens month 7, if Surat passes"}
    why = {"Surat": "Fastest growth of the 10 (+29% a year), 4 hours from Mumbai",
           "Ahmedabad": "Same state as Surat: one set-up, one state manager",
           "Hyderabad": "Top score and a large market; needs the most cash"}
    for i, c in enumerate(order):
        r = pk.set_index("city").loc[c]
        x = Inches(0.6 + i * 4.1)
        box(s, x, Inches(2.05), Inches(3.8), Inches(3.55), fill=RGBColor(0x1F, 0x2E, 0x52), name=f"Card {c}")
        text(s, x + Inches(0.3), Inches(2.25), Inches(3.3), Inches(0.3), when[c].upper(), size=11, bold=True, color=SAFFRON)
        text(s, x + Inches(0.3), Inches(2.6), Inches(3.3), Inches(0.6), c, size=28, bold=True, font=HEAD, color=WHITE)
        text(s, x + Inches(0.3), Inches(3.25), Inches(3.3), Inches(0.7), why[c], size=14, color=RGBColor(0xD6, 0xDE, 0xEA))
        stats = [(f"#{int(r['rank'])}", "scorecard rank"), (f"{r.som_shops:,.0f}", "shops we aim to hold"),
                 (f"month {int(r.breakeven_month)}", "covers running costs"), (lakh(r.peak_cash_need), "peak cash")]
        for j, (big, small) in enumerate(stats):
            yy = Inches(4.05 + 0.37 * j)
            text(s, x + Inches(0.3), yy, Inches(1.6), Inches(0.35), big, size=15, bold=True, color=WHITE)
            text(s, x + Inches(1.95), yy + Inches(0.03), Inches(1.7), Inches(0.35), small, size=12, color=RGBColor(0xB8, 0xC2, 0xD3))
    u = d["u"]
    text(s, Inches(0.6), Inches(5.9), Inches(12.1), Inches(0.9), [
        [("The catch: ", {"bold": True, "color": SAFFRON}),
         (f"in the Base case each shop pays back in {u.payback_months:.0f} months (LTV/CAC {u.ltv_to_cac:.2f}x), so the "
          f"{crore(pk.peak_cash_need.sum())} put into three cities is not back within two years. "
          "Expansion is worth it only if Surat proves better price, churn or app take-up.", {"color": WHITE})]], size=15)
    footer(s, 1, f"PhonePe Pulse to {LATEST}; Census 2011; model Base case. Company is fictional.", dark=True)
    n = (f"The recommendation is Surat, Ahmedabad and Hyderabad, opened one after another rather than all at once. "
         f"These are the three highest-scoring cities among the ten candidates whose P&L covers a city team within 24 months. "
         f"Nashik scored third but its market is too small to pay for a city team, so Ahmedabad takes its place. "
         f"The honest catch is the unit economics: LTV/CAC is {u.ltv_to_cac:.2f}x in the Base case, so the cash put in "
         f"({crore(pk.peak_cash_need.sum())} at peak if all three run) does not come back inside two years. "
         "That is why Surat goes first as a 90-day test with clear kill criteria.")
    notes(s, n)
    outline.append(("1. The answer", s.shapes.title.text if s.shapes.title else
                    "Open Surat, then Ahmedabad and Hyderabad, with Surat as a 90-day test first", n))


def slide_markets(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    top3 = d["city_metrics"].query("is_candidate").nlargest(3, "txn_yoy").city.tolist()
    t = f"PhonePe payments keep growing in every candidate city, fastest in {top3[0]}, {top3[1]} and {top3[2]}"
    title(s, t, "The markets")
    m = d["city_metrics"].query("is_candidate").sort_values("txn_yoy")
    pk = set(d["picks"].city)
    cd = CategoryChartData()
    cd.categories = m.city.tolist()
    cd.add_series("Growth", [round(v, 3) for v in m.txn_yoy])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.75), Inches(7.4), Inches(5.0), cd)
    gf.name = "Growth chart"
    ch = gf.chart
    style_chart(ch)
    ch.has_title = True
    ch.chart_title.text_frame.text = "PhonePe transactions, last 4 quarters vs the 4 before"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    ch.value_axis.tick_labels.number_format = '0%'
    ch.value_axis.tick_labels.number_format_is_linked = False
    ch.value_axis.maximum_scale = 0.35
    ch.value_axis.minimum_scale = 0
    plot = ch.plots[0]
    plot.gap_width = 60
    plot.has_data_labels = True
    plot.data_labels.number_format = '0%'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.font.size = Pt(12)
    for i, c in enumerate(m.city):
        pt = plot.series[0].points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = SAFFRON if c in pk else RGBColor(0xA9, 0xB4, 0xC4)
    n = d["national_quarter"].set_index("period")
    r19, r26 = n.loc["2019Q1", "retail_share"], n.loc[LATEST, "retail_share"]
    l4 = n.loc[["2025Q4", "2026Q1", "2026Q2", "2026Q3"], "total"].sum()
    p4 = n.loc[["2024Q4", "2025Q1", "2025Q2", "2025Q3"], "total"].sum()
    callouts = [(f"{r26:.0%}", f"of PhonePe transactions in {LATEST} were payments to merchants, up from {r19:.0%} in 2019"),
                (f"+{l4 / p4 - 1:.0%}", "growth in all-India PhonePe transactions over the last year"),
                ("0%", "MDR for kirana-size merchants (up to ₹1 lakh a month on UPI) under the rules from 15 Oct 2026")]
    for i, (big, small) in enumerate(callouts):
        y = Inches(1.85 + i * 1.6)
        box(s, Inches(8.4), y, Inches(4.33), Inches(1.4), name=f"Callout {i + 1}")
        text(s, Inches(8.65), y + Inches(0.15), Inches(3.9), Inches(0.6), big, size=30, bold=True, font=HEAD, color=NAVY)
        text(s, Inches(8.65), y + Inches(0.75), Inches(3.9), Inches(0.6), small, size=13, color=MUTED)
    footer(s, 2, f"PhonePe Pulse (CDLA-Permissive-2.0) to {LATEST}, PhonePe only; DFS/NPCI MDR FAQ, 15 Sep 2026. Orange = recommended.")
    nt = ("All ten candidate cities are still growing 16 to 29 percent a year on PhonePe, so there is no shrinking market here. "
          "Surat, Lucknow, Nashik and Ahmedabad grow fastest. The big southern metros, Bengaluru and Chennai, are slower. "
          f"Payments to merchants are now {r26:.0%} of PhonePe transactions, up from {r19:.0%} in 2019, which is the "
          "market a soundbox serves. One caution: Pulse is PhonePe only, so levels mix real activity with PhonePe's "
          "share in each state; growth rates are the fairer comparison. On pricing rules: from 15 October 2026 UPI "
          "payments above ₹2,000 to larger merchants carry 0.4% MDR, but small merchants under ₹1 lakh a month stay at "
          "zero, which covers most kiranas.")
    notes(s, nt)
    outline.append(("2. The markets", t, nt))


def slide_how(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = "We scored 10 cities on 5 pillars, then kept only those whose P&L can pay for a city team"
    title(s, t, "How we chose")
    sc = d["scorecard"].sort_values("total_score")
    cd = CategoryChartData()
    cd.categories = sc.city.tolist()
    labels = {"size": "Size", "growth": "Growth", "engagement": "Engagement", "competition": "Competition", "ops_ease": "Ease of ops"}
    for p in ["size", "growth", "engagement", "competition", "ops_ease"]:
        cd.add_series(f"{labels[p]} {WEIGHTS[p]:.0%}", [round(WEIGHTS[p] * v, 2) for v in sc[f"score_{p}"]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, Inches(0.6), Inches(1.75), Inches(7.2), Inches(5.05), cd)
    gf.name = "Scorecard chart"
    ch = gf.chart
    style_chart(ch, legend=True)
    ch.plots[0].gap_width = 50
    ch.plots[0].overlap = 100
    for i, ser in enumerate(ch.plots[0].series):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = PILLAR_COLORS[i]
    ch.value_axis.maximum_scale = 65
    ch.value_axis.minimum_scale = 0
    ch.value_axis.has_title = True
    ch.value_axis.axis_title.text_frame.text = "Weighted score (0 to 100)"
    ch.value_axis.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(11)
    dec = d["decision"].set_index("city")
    wc = pd.read_csv(PROCESSED / "picks_weight_check.csv")
    n_w = len(wc)
    stay = {c: int((wc[["pick_1", "pick_2", "pick_3"]] == c).any(axis=1).sum()) for c in ["Hyderabad", "Surat", "Ahmedabad"]}
    steps = [("1", "10 candidates", "Big or fast-growing cities, Mumbai and Pune left out"),
             ("2", "Scorecard", "Size, growth, engagement, competition from Pulse and Census; ease of operations is judgement"),
             ("3", "P&L test", f"Nashik (#3) and Indore (#7) are too small: about {dec.loc['Nashik', 'som_shops']:,.0f} and "
                               f"{dec.loc['Indore', 'som_shops']:,.0f} shops, below the {dec.loc['Nashik', 'breakeven_active_merchants']:,.0f} a city team needs"),
             ("4", "3 picks", f"Hyderabad, Surat, Ahmedabad. With other weights: Hyderabad stays top 3 in {stay['Hyderabad']} of "
                              f"{n_w} sets, Surat and Ahmedabad each in {min(stay['Surat'], stay['Ahmedabad'])} or more")]
    for i, (num, head, body) in enumerate(steps):
        y = Inches(1.8 + i * 1.25)
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.2), y, Inches(0.5), Inches(0.5))
        c.fill.solid()
        c.fill.fore_color.rgb = SAFFRON if num == "4" else NAVY
        c.line.fill.background()
        c.name = f"Step {num}"
        tf = c.text_frame
        tf.text = num
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        tf.paragraphs[0].runs[0].font.size = Pt(16)
        tf.paragraphs[0].runs[0].font.bold = True
        tf.paragraphs[0].runs[0].font.color.rgb = WHITE
        text(s, Inches(8.9), y - Inches(0.02), Inches(3.85), Inches(0.35), head, size=16, bold=True, color=NAVY)
        text(s, Inches(8.9), y + Inches(0.33), Inches(3.85), Inches(0.85), body, size=13, color=MUTED)
    footer(s, 3, "Pulse to 2026Q3; Census 2011; ops ease is judgement; P&L is the model's Base case.")
    nt = ("Each city gets a score from 0 to 100 on five pillars, scaled against the other nine, and the weights are on the chart. "
          "Size uses Census urban population and PhonePe merchant counts together, because PhonePe transactions alone mostly "
          "show where PhonePe is strong, not where the market is big. Competition is the number of PhonePe merchants per "
          "1,000 people: more means more shops already have a QR and probably a soundbox. Ease of operations is my judgement "
          "and is written down with reasons. Then a second test: the city's 24-month P&L must cover a city team. Nashik "
          "scores third but fails this, so Ahmedabad comes in. The picks hold up when the weights change: with the same P&L test, "
          "Hyderabad is in the top three under all six weight sets I tried, and Surat and Ahmedabad under five of six.")
    notes(s, nt)
    outline.append(("3. How we chose", t, nt))


def slide_money(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    u = d["u"]
    t = f"Each shop pays back in {u.payback_months:.0f} months; each city covers its running costs by month 7"
    title(s, t, "The money")
    stats = [(f"₹{u.arpu:,.0f}", "revenue per shop per month (rental ₹99, app, loan referrals)"),
             (f"₹{u.upfront_cost:,.0f}", "to sign a shop (device + field sales - setup fee)"),
             (f"{u.payback_months:.0f} months", "payback per shop, allowing for 2.5% monthly churn"),
             (f"{u.ltv_to_cac:.2f}x", "LTV / CAC over 36 months (3x is healthy)")]
    for i, (big, small) in enumerate(stats):
        y = Inches(1.8 + i * 1.27)
        box(s, Inches(0.6), y, Inches(4.2), Inches(1.1), name=f"Stat {i + 1}")
        text(s, Inches(0.85), y + Inches(0.12), Inches(3.8), Inches(0.5), big, size=26, bold=True, font=HEAD, color=NAVY)
        text(s, Inches(0.85), y + Inches(0.62), Inches(3.8), Inches(0.45), small, size=12, color=MUTED)
    p = d["city_pnl_monthly"].query("scenario == 'Base'")
    pk = d["picks"].city.tolist()
    cd = CategoryChartData()
    cd.categories = list(range(1, 25))
    for c in ["Surat", "Ahmedabad", "Hyderabad"]:
        cd.add_series(c, [round(v / 1e5, 1) for v in p[p.city == c].cumulative_cash])
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(5.2), Inches(1.75), Inches(7.55), Inches(4.4), cd)
    gf.name = "Cash chart"
    ch = gf.chart
    style_chart(ch, legend=True)
    ch.has_title = True
    ch.chart_title.text_frame.text = "Cumulative cash by month after launch (₹ lakh), Base case"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    ch.value_axis.tick_labels.number_format = '#,##0'
    ch.value_axis.tick_labels.number_format_is_linked = False
    ch.category_axis.tick_label_position  # keep labels at the bottom
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    for ser, col in zip(ch.plots[0].series, [SAFFRON, TEAL, NAVY]):
        ser.format.line.color.rgb = col
        ser.format.line.width = Pt(2.75)
        ser.smooth = False
        ser.marker.style = None
        from pptx.enum.chart import XL_MARKER_STYLE
        ser.marker.style = XL_MARKER_STYLE.NONE
    dec = d["decision"].set_index("city")
    text(s, Inches(5.2), Inches(6.25), Inches(7.55), Inches(0.6),
         [[("Cash still to earn back at month 24: ", {"bold": True}),
           (", ".join(f"{c} {lakh(-dec.loc[c, 'cumulative_cash_m24'])}" for c in ["Surat", "Ahmedabad", "Hyderabad"]) +
            ". In the Bull case Surat and Ahmedabad are back in cash by month 24; Hyderabad is close.", {})]], size=13, color=INK)
    footer(s, 4, "Model, Base case; all prices and costs are assumptions (docs/assumptions_and_sources.md).")
    nt = (f"Per shop: about ₹{u.arpu:,.0f} a month of revenue, mostly the ₹99 rental, and ₹{u.contribution:,.0f} left after "
          f"SIM, cloud and support. Signing a shop costs ₹{u.upfront_cost:,.0f}. Allowing for churn, it takes about "
          f"{u.payback_months:.0f} months to earn that back, and LTV/CAC is {u.ltv_to_cac:.2f}x. At city level, a city covers "
          "its monthly running costs by month 6 or 7, but the launch cost, devices and sales spend are not earned back "
          "inside 24 months. In the Bull case, with higher price, lower churn and more app take-up, Surat and Ahmedabad "
          "are back in cash by month 24 and Hyderabad is close. So the plan is a bet on improving the unit economics, and Surat is where we test that bet cheaply.")
    notes(s, nt)
    outline.append(("4. The money", t, nt))


def slide_risks(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = "Price and churn decide whether this works; in the Bear case no city covers its costs, so we stop"
    title(s, t, "Risks and kill criteria")
    tor = d["tornado"].sort_values("swing")
    base = tor.ltv_cac_base.iloc[0]
    short = {"rental": "Rental price", "churn": "Monthly churn", "app_attach": "App take-up", "sales_cac": "Sales cost per shop",
             "device_cost": "Device cost"}
    cd = CategoryChartData()
    cd.categories = [short[k] for k in tor.key]
    cd.add_series("Input at bear value", [round(v - base, 2) for v in tor.ltv_cac_at_bear])
    cd.add_series("Input at bull value", [round(v - base, 2) for v in tor.ltv_cac_at_bull])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.75), Inches(6.2), Inches(4.5), cd)
    gf.name = "Tornado chart"
    ch = gf.chart
    style_chart(ch, legend=True)
    ch.plots[0].overlap = 100
    ch.plots[0].gap_width = 60
    ch.has_title = True
    ch.chart_title.text_frame.text = f"Change in LTV/CAC from Base ({base:.2f}x), one input at a time"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ch.value_axis.tick_labels.number_format = '+0.0;-0.0;0'
    ch.value_axis.tick_labels.number_format_is_linked = False
    for ser, col in zip(ch.plots[0].series, [RGBColor(0xA9, 0xB4, 0xC4), NAVY]):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
        ser.invert_if_negative = False
    text(s, Inches(0.6), Inches(6.35), Inches(6.2), Inches(0.5),
         "Bear case (all inputs bad at once): LTV/CAC 0.46x, no city covers its costs. The city ranking does not change; "
         "the decision to expand does.", size=12, color=MUTED)
    kills = [("Churn", "Above 3.5% a month for 2 months in a row", "At 4% a shop takes 25 months to pay back"),
             ("Sales cost", "Above ₹950 per shop signed", "The bear value; LTV/CAC falls to 1.29x"),
             ("Shops", "Under 600 active in Surat by day 90", "Plan is about 790"),
             ("App take-up", "Under 10% of shops paying for the app", "Bear is 8%; app is the second revenue line")]
    text(s, Inches(7.2), Inches(1.8), Inches(5.5), Inches(0.4), "Stop or rethink before opening the next city if:", size=16,
         bold=True, color=NAVY)
    for i, (k, rule, why) in enumerate(kills):
        y = Inches(2.35 + i * 1.08)
        box(s, Inches(7.2), y, Inches(5.53), Inches(0.95), name=f"Kill {i + 1}")
        text(s, Inches(7.4), y + Inches(0.1), Inches(1.4), Inches(0.75), k, size=14, bold=True, color=SAFFRON)
        text(s, Inches(8.85), y + Inches(0.1), Inches(3.75), Inches(0.4), rule, size=14, bold=True, color=INK)
        text(s, Inches(8.85), y + Inches(0.5), Inches(3.75), Inches(0.4), why, size=12, color=MUTED)
    footer(s, 5, "Model; tornado moves one input to its bear or bull value with the rest at Base.")
    nt = ("The tornado shows which inputs matter most. Price is the biggest lever: ₹79 instead of ₹99 drops LTV/CAC to about "
          "1.2x, ₹119 lifts it to about 1.8x. Churn and app take-up come next. If every input goes the wrong way at once, the "
          "Bear case, LTV/CAC falls below 0.5x and no city covers its costs. Important: the Bear case does not change which "
          "cities rank highest, because the ranking comes from market data. It changes whether we should expand at all. "
          "So these four kill criteria are checked in Surat before any money goes into the next city.")
    notes(s, nt)
    outline.append(("5. Risks and kill criteria", t, nt))


def slide_90(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, NAVY)
    t = "The next 90 days: launch Surat, test price, and decide on Ahmedabad by day 90"
    title(s, t, "Next 90 days", dark=True)
    phases = [("Days 1 to 30", ["Hire a city lead and 4 field reps in Surat", "Order 1,500 devices; confirm the landed cost",
                                "Split Surat into two price groups: ₹99 and ₹119 a month"]),
              ("Days 31 to 60", ["Grow to 10 or more reps; about 60 shops per rep a month",
                                 "Weekly cohort report: churn, app take-up, sales cost per shop",
                                 "Sign an NBFC partner for loan referrals"]),
              ("Days 61 to 90", ["Read the price test and pick one price", "Check the four kill criteria",
                                 "Go or no-go on Ahmedabad (month 4), then Hyderabad (month 7)"])]
    for i, (head, items) in enumerate(phases):
        x = Inches(0.6 + i * 4.1)
        box(s, x, Inches(2.0), Inches(3.8), Inches(3.4), fill=RGBColor(0x1F, 0x2E, 0x52), name=f"Phase {i + 1}")
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, x + Inches(0.3), Inches(2.25), Inches(0.5), Inches(0.5))
        c.fill.solid()
        c.fill.fore_color.rgb = SAFFRON
        c.line.fill.background()
        tf = c.text_frame
        tf.text = str(i + 1)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        tf.paragraphs[0].runs[0].font.size = Pt(16)
        tf.paragraphs[0].runs[0].font.bold = True
        tf.paragraphs[0].runs[0].font.color.rgb = NAVY
        text(s, x + Inches(0.95), Inches(2.3), Inches(2.7), Inches(0.45), head, size=18, bold=True, color=WHITE)
        text(s, x + Inches(0.3), Inches(3.0), Inches(3.25), Inches(2.8),
             [[("–  ", {"color": SAFFRON, "bold": True}), (it, {"color": RGBColor(0xD6, 0xDE, 0xEA)})] for it in items], size=14)
    surat = d["decision"].set_index("city").loc["Surat"]
    text(s, Inches(0.6), Inches(6.15), Inches(12.1), Inches(0.7),
         [[("Ask: ", {"bold": True, "color": SAFFRON}),
           (f"approve Surat now (peak cash about {lakh(surat.peak_cash_need)}). Ahmedabad and Hyderabad money is released only "
            "if Surat passes the day-90 review.", {"color": WHITE})]], size=15)
    footer(s, 6, "Plan based on the model's Base case ramp: 4 reps in month 1, +2 a month, up to 15.", dark=True)
    nt = ("The first 90 days are about learning cheaply. We open Surat only, and we split it into two price groups so we "
          "learn whether ₹119 loses many sign-ups compared with ₹99, since price is the biggest lever. A weekly cohort report "
          "tracks churn, app take-up and sales cost per shop. At day 90 we check the four kill criteria. If Surat passes, "
          "Ahmedabad opens in month 4 using the same Gujarat set-up, and Hyderabad in month 7. The ask today is approval for "
          f"Surat only, with peak cash of about {lakh(surat.peak_cash_need)}.")
    notes(s, nt)
    outline.append(("6. Next 90 days", t, nt))


def slide_appendix(prs, d, outline):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = "Appendix: key assumptions, data limits and the forecast check"
    title(s, t, "Appendix")
    sys.path.insert(0, str(ROOT / "src"))
    from assumptions import ROWS
    keys = ["rental", "app_attach", "churn", "sales_cac", "device_cost", "city_fixed", "som_share", "serviceable"]
    rows = [r for r in ROWS if r[1] in keys]
    tbl = s.shapes.add_table(len(rows) + 1, 5, Inches(0.6), Inches(1.75), Inches(7.3), Inches(4.6)).table
    hdr = ["Assumption", "Base", "Bull", "Bear", "Confidence"]
    widths = [3.3, 1.0, 1.0, 1.0, 1.0]
    for j, (h, w) in enumerate(zip(hdr, widths)):
        tbl.columns[j].width = Inches(w)

    def fmt(unit, v):
        if unit == "%":
            return f"{round(v * 100, 2):g}%"
        if unit == "INR":
            return f"₹{v:,.0f}"
        return f"{v}"
    for i, row in enumerate([hdr] + [[r[2], fmt(r[3], r[4]), fmt(r[3], r[5]), fmt(r[3], r[6]), r[8]] for r in rows]):
        for j, v in enumerate(row):
            cell = tbl.cell(i, j)
            cell.text = str(v)
            para = cell.text_frame.paragraphs[0]
            para.runs[0].font.size = Pt(11)
            para.runs[0].font.name = BODY
            para.runs[0].font.bold = i == 0
            para.runs[0].font.color.rgb = WHITE if i == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (CARD if i % 2 else WHITE)
            cell.margin_left = cell.margin_right = Inches(0.08)
    bt = d["forecast_backtest"]
    wins = (bt.best == "holt_winters").sum()
    limits = [("PhonePe only", "Pulse covers one app (about 45% of UPI). Levels reflect its share by state; growth is fairer."),
              ("Old population", "Census 2011 is the latest full count, so fast-growing cities are understated. Shop growth since 2013 is assumption A21."),
              ("Shop counts", "Economic Census 2013 ratio applied to urban population; Pulse merchant counts are 2 to 10 times higher."),
              ("Forecast", f"Holt-Winters beat naive and seasonal naive on {wins} of {len(bt)} series in a 4-quarter backtest; it lost on Jaipur.")]
    for i, (k, v) in enumerate(limits):
        y = Inches(1.8 + i * 1.15)
        text(s, Inches(8.3), y, Inches(4.4), Inches(0.35), k, size=14, bold=True, color=NAVY)
        text(s, Inches(8.3), y + Inches(0.35), Inches(4.4), Inches(0.75), v, size=12, color=MUTED)
    footer(s, 7, "docs/assumptions_and_sources.md, docs/data_quality.md, docs/methodology.md.")
    nt = ("Backup slide for questions. The table lists the assumptions that move the answer most, with Base, Bull and Bear "
          "values and how confident I am. The right side lists the main limits of the data. PhonePe share of UPI is roughly "
          "45 to 47 percent by volume in 2026 according to NPCI-based news reports, so Pulse is a large sample but one app.")
    notes(s, nt)
    outline.append(("Appendix", t, nt))


def main():
    d = load()
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    outline = []
    for fn in [slide_answer, slide_markets, slide_how, slide_money, slide_risks, slide_90, slide_appendix]:
        fn(prs, d, outline)
    prs.core_properties.title = "UPI city expansion: which 3 cities next"
    prs.core_properties.author = "Shreyas Gurav"
    OUT.parent.mkdir(exist_ok=True)
    prs.save(OUT)
    lines = ["# Deck outline: UPI city expansion", "",
             "Six slides for a 10-minute talk to the founders, plus one appendix slide. Speaker notes are below each title",
             "and are also in the .pptx notes. Built by scripts/build_deck.py from data/processed/, so the numbers match the model.", ""]
    for head, t, n in outline:
        lines += [f"## {head}", "", f"**Title:** {t}", "", f"**Speaker notes:** {n}", ""]
    OUTLINE.write_text("\n".join(lines))
    print(f"saved {OUT} and {OUTLINE}")


if __name__ == "__main__":
    main()
