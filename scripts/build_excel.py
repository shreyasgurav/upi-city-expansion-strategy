"""Step 7: build model/UPI_City_Expansion_Model.xlsx with openpyxl, using live formulas.

Python here only lays out the cells. Every number the model works out is an Excel formula, so the
workbook recalculates when an input changes. Data from Pulse and the forecast are typed in as
values (blue) because Excel cannot read JSON or fit Holt-Winters.

Colours: blue text = input or data you can change; black = formula; green = link to another sheet.
Recalculate and check afterwards with `make excel` (LibreOffice headless) and tests/test_model_values.py.
"""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference, Series
from openpyxl.comments import Comment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from assumptions import (EC6_ESTABLISHMENTS, EC6_RETAIL_SHARE, EC_GROWTH_2005_2013, INDIA_POP_2011, METRO,  # noqa: E402
                         ROWS, SCENARIOS, YEARS_SINCE_EC6, scenario)
from config import CANDIDATES, LATEST, PROCESSED, WEIGHTS  # noqa: E402
from metrics import quarters_back  # noqa: E402
from unit_economics import arpu, ltv_to_cac  # noqa: E402

OUT = ROOT / "model" / "UPI_City_Expansion_Model.xlsx"

FONT = "Arial"
BLUE, BLACK, GREEN, GREY = "0000FF", "000000", "008000", "666666"
HEAD_FILL = PatternFill("solid", fgColor="1F3A5F")
SUB_FILL = PatternFill("solid", fgColor="E8EEF5")
KEY_FILL = PatternFill("solid", fgColor="FFFF00")
THIN = Side(style="thin", color="C8CCD2")
BOX = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)

# Indian digit grouping (12,34,567). Excel custom formats can only do this with two conditions,
# so it is used for positive numbers below 100 crore. Bigger numbers are shown in crore or lakh.
IND = '[>=10000000]##\\,##\\,##\\,##0;[>=100000]##\\,##\\,##0;#,##0'
INR = '[>=10000000]"₹"##\\,##\\,##\\,##0;[>=100000]"₹"##\\,##\\,##0;"₹"#,##0'
INR2 = '"₹"#,##0.00'
LAKH = '#,##0.0;(#,##0.0);"-"'
PCT = '0.0#%;-0.0#%;"-"'
DEC1 = '0.0'
DEC2 = '0.00'
MULT = '0.00"x"'

UNIT_FMT = {"INR": INR, "%": PCT, "months": "0", "reps": "0", "shops": "0", "x": DEC2}


def f(cell, value, color=BLACK, fmt=None, bold=False, fill=None, italic=False, size=10):
    cell.value = value
    cell.font = Font(name=FONT, color=color, bold=bold, italic=italic, size=size)
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    return cell


def header(ws, row, labels, col=1, widths=None):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + i)
        f(c, lab, color="FFFFFF", bold=True, fill=HEAD_FILL)
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = BOX
    ws.row_dimensions[row].height = 30


def title(ws, text, sub=None):
    f(ws["A1"], text, bold=True, size=14)
    if sub:
        f(ws["A2"], sub, color=GREY, italic=True)


def widths(ws, w):
    for i, x in enumerate(w, start=1):
        ws.column_dimensions[get_column_letter(i)].width = x


def name(wb, nm, ref):
    wb.defined_names[nm] = DefinedName(nm, attr_text=ref)


def chart_clean(ch):
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
        ch.legend.position = "b"
    if ch.title is not None:
        ch.title.overlay = False
    for ax in (ch.x_axis, ch.y_axis):
        ax.delete = False
        if ax.title is not None:
            ax.title.overlay = False


# ---------------------------------------------------------------------------------------------

def load():
    m = pd.read_csv(PROCESSED / "city_metrics.csv").set_index("city")
    cq = pd.read_csv(PROCESSED / "city_quarter.csv")
    prev_merch = cq[cq.period == quarters_back(LATEST, 4)].set_index("city").registered_merchants
    m["merchants_prev"] = prev_merch
    return {
        "metrics": m,
        "scorecard": pd.read_csv(PROCESSED / "scorecard.csv").set_index("city"),
        "decision": pd.read_csv(PROCESSED / "decision.csv"),
        "tornado": pd.read_csv(PROCESSED / "tornado.csv"),
        "holdout": pd.read_csv(PROCESSED / "forecast_holdout.csv"),
        "backtest": pd.read_csv(PROCESSED / "forecast_backtest.csv"),
        "next4": pd.read_csv(PROCESSED / "forecast_next4.csv"),
        "cityq": cq,
        "national": pd.read_csv(PROCESSED / "national_quarter.csv"),
        "checks": pd.read_csv(PROCESSED / "check_totals.csv"),
    }


def build():
    d = load()
    wb = Workbook()
    names = ["README", "Assumptions", "Scenario_Switch", "Market_Data", "City_Scorecard", "Market_Sizing",
             "Unit_Economics", "City_PnL_Y1", "Sensitivity", "Forecast", "Checks", "Summary"]
    ws0 = wb.active
    ws0.title = names[0]
    for n in names[1:]:
        wb.create_sheet(n)
    S = {n: wb[n] for n in names}
    cities = list(CANDIDATES)
    n_c = len(cities)

    # ---------------- Scenario_Switch ----------------
    ws = S["Scenario_Switch"]
    title(ws, "Scenario switch", "Pick Base, Bull or Bear in the yellow cell. Every sheet follows it.")
    f(ws["B4"], "Scenario in use", bold=True)
    f(ws["C4"], "Base", color=BLUE, bold=True, fill=KEY_FILL)
    for i, s in enumerate(SCENARIOS):
        f(ws.cell(row=4 + i, column=5), s, color=BLUE)
    f(ws["E3"], "Allowed values", color=GREY, italic=True)
    dv = DataValidation(type="list", formula1="$E$4:$E$6", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("C4")
    f(ws["B6"], "Scenario number (1 = Base, 2 = Bull, 3 = Bear)")
    f(ws["C6"], "=MATCH(C4,$E$4:$E$6,0)", fmt="0")
    name(wb, "scenario_no", "Scenario_Switch!$C$6")
    widths(ws, [2, 44, 18, 2, 12])

    # ---------------- Assumptions ----------------
    ws = S["Assumptions"]
    title(ws, "Assumptions", "Blue cells are inputs. Column G (Live) picks Base, Bull or Bear using CHOOSE and the scenario switch.")
    f(ws["A3"], "Scenario in use:", bold=True)
    f(ws["C3"], "=Scenario_Switch!C4", color=GREEN, bold=True)
    header(ws, 5, ["ID", "Item", "Unit", "Base", "Bull", "Bear", "Live", "Type", "Confidence", "Note"])
    arow = {}
    for i, r in enumerate(ROWS):
        row = 6 + i
        id_, key, label, unit, base, bull, bear, typ, conf, note = r
        arow[key] = row
        fmt = UNIT_FMT.get(unit, DEC2)
        f(ws.cell(row=row, column=1), id_)
        f(ws.cell(row=row, column=2), label)
        f(ws.cell(row=row, column=3), unit)
        for j, v in enumerate([base, bull, bear]):
            f(ws.cell(row=row, column=4 + j), v, color=BLUE, fmt=fmt)
        f(ws.cell(row=row, column=7), f"=CHOOSE(scenario_no,D{row},E{row},F{row})", fmt=fmt, bold=True)
        f(ws.cell(row=row, column=8), typ)
        f(ws.cell(row=row, column=9), conf)
        f(ws.cell(row=row, column=10), note, color=GREY)
        name(wb, f"in_{key}", f"Assumptions!$G${row}")
        name(wb, f"base_{key}", f"Assumptions!$D${row}")
    for key in ["app_attach", "churn", "som_share", "rental"]:
        ws.cell(row=arow[key], column=4).fill = KEY_FILL
    fr = 6 + len(ROWS) + 2
    f(ws.cell(row=fr, column=1), "Facts and derived values used for market sizing", bold=True)
    header(ws, fr + 1, ["ID", "Item", "Unit", "Value", "", "", "", "Type", "Confidence", "Source"])
    facts = [
        ("F01", "Establishments in India (6th Economic Census, 2013)", "count", EC6_ESTABLISHMENTS, IND, "FACT", "High",
         "MoSPI, Sixth Economic Census, All India Report, Highlights"),
        ("F02", "Retail trade share of non-agricultural establishments", "%", EC6_RETAIL_SHARE, PCT, "FACT", "High",
         "MoSPI, Sixth Economic Census, Highlights (35.41%)"),
        ("F03", "India population, Census 2011", "people", INDIA_POP_2011, '#,##0', "FACT", "High", "Census of India 2011"),
        ("F04", "Growth in establishments, EC 2005 to EC 2013", "%", EC_GROWTH_2005_2013, PCT, "FACT", "High",
         "MoSPI, Sixth Economic Census, Highlights (41.79%)"),
        ("F05", "Years from the 2013 census to 2026", "years", YEARS_SINCE_EC6, "0", "FACT", "High", "2026 minus 2013"),
    ]
    for i, (id_, lab, unit, val, fmt, typ, conf, src) in enumerate(facts):
        row = fr + 2 + i
        for col, v in [(1, id_), (2, lab), (3, unit), (8, typ), (9, conf)]:
            f(ws.cell(row=row, column=col), v)
        f(ws.cell(row=row, column=4), val, color=BLUE, fmt=fmt)
        f(ws.cell(row=row, column=10), src, color=GREY)
    r1 = fr + 2
    der = fr + 2 + len(facts)
    f(ws.cell(row=der, column=1), "D01")
    f(ws.cell(row=der, column=2), "Establishments per 1,000 people (F01 / F03 x 1,000)")
    f(ws.cell(row=der, column=3), "per 1,000")
    f(ws.cell(row=der, column=4), f"=D{r1}/D{r1 + 2}*1000", fmt=DEC2)
    f(ws.cell(row=der, column=8), "DERIVED")
    f(ws.cell(row=der, column=9), "Medium")
    f(ws.cell(row=der, column=10), "Mixes 2013 establishments with 2011 population; national ratio, so likely low for cities", color=GREY)
    f(ws.cell(row=der + 1, column=1), "D02")
    f(ws.cell(row=der + 1, column=2), "Yearly growth in establishments 2005 to 2013 ((1 + F04)^(1/8) - 1)")
    f(ws.cell(row=der + 1, column=3), "%")
    f(ws.cell(row=der + 1, column=4), f"=(1+D{r1 + 3})^(1/8)-1", fmt='0.00%')
    f(ws.cell(row=der + 1, column=8), "DERIVED")
    f(ws.cell(row=der + 1, column=9), "High")
    f(ws.cell(row=der + 1, column=10), "Used as the bull value of A21", color=GREY)
    name(wb, "f_estab_per_1000", f"Assumptions!$D${der}")
    name(wb, "f_retail_share", f"Assumptions!$D${r1 + 1}")
    name(wb, "f_years", f"Assumptions!$D${r1 + 4}")
    widths(ws, [6, 58, 9, 12, 12, 12, 12, 12, 11, 90])
    ws.freeze_panes = "C6"

    # ---------------- Market_Data ----------------
    ws = S["Market_Data"]
    m = d["metrics"]
    title(ws, "Market data from PhonePe Pulse and Census 2011",
          f"Pulse counts PhonePe only. L4Q = last four quarters ({quarters_back(LATEST, 3)} to {LATEST}). Blue = data typed in; black = formulas.")
    cols = ["City", "State", "Pulse districts", "Population 2011", "Urban population 2011",
            "Txn L4Q (crore)", "Txn previous L4Q (crore)", "Txn L4Q three years earlier (crore)", "Amount L4Q (₹ crore)",
            f"Registered users {LATEST}", f"Registered merchants {LATEST}", f"Registered merchants {quarters_back(LATEST, 4)}",
            "Ops ease (1 to 5, judgement)", "Ops note", "Txn YoY growth", "Txn 3-year CAGR", "Average txn value (₹)",
            "Txn per user per quarter", "Merchant base YoY growth", "Merchants per 1,000 people (2011)",
            "State Retail share of txns (L4Q)", "Est. merchant (Retail) txn L4Q (crore)"]
    header(ws, 4, cols)
    allrows = cities + ["Mumbai", "Pune"]
    mrow = {}
    for i, city in enumerate(allrows):
        row = 5 + i if city in CANDIDATES else 5 + n_c + 1 + (allrows.index(city) - n_c)
        mrow[city] = row
        r = m.loc[city]
        vals = [city, r.state, r.districts, int(r.population_2011),
                int(r.urban_pop_2011) if pd.notna(r.urban_pop_2011) else None,
                r.txn_l4q / 1e7, r.txn_prev_l4q / 1e7, r.txn_l4q_3y_ago / 1e7, r.amount_l4q_inr / 1e7,
                int(r.registered_users), int(r.registered_merchants), int(r.merchants_prev),
                int(r.ops_ease) if pd.notna(r.ops_ease) else None, r.ops_note if pd.notna(r.ops_note) else "home city (benchmark)"]
        fmts = [None, None, None, IND, IND, '#,##0.00', '#,##0.00', '#,##0.00', '#,##0', IND, IND, IND, "0", None]
        for j, (v, fm) in enumerate(zip(vals, fmts)):
            f(ws.cell(row=row, column=1 + j), v, color=BLUE if j >= 3 else BLACK, fmt=fm)
        f(ws.cell(row=row, column=15), f"=F{row}/G{row}-1", fmt=PCT)
        f(ws.cell(row=row, column=16), f"=(F{row}/H{row})^(1/3)-1", fmt=PCT)
        f(ws.cell(row=row, column=17), f"=I{row}/F{row}", fmt=INR2)
        f(ws.cell(row=row, column=18), f"=F{row}*10000000/4/J{row}", fmt=DEC1)
        f(ws.cell(row=row, column=19), f"=K{row}/L{row}-1", fmt=PCT)
        f(ws.cell(row=row, column=20), f"=1000*K{row}/D{row}", fmt=DEC1)
        f(ws.cell(row=row, column=21), float(r.state_retail_share), color=BLUE, fmt=PCT)
        f(ws.cell(row=row, column=22), f"=F{row}*U{row}", fmt='#,##0.00')
    f(ws.cell(row=5 + n_c, column=1), "Home cities (benchmark only, not candidates)", italic=True, color=GREY)
    note_row = 5 + n_c + 4
    notes = [
        "Source: PhonePe Pulse (github.com/PhonePe/pulse, CDLA-Permissive-2.0), data to Q3 2026. District rows add up exactly to Pulse's state totals (see Checks).",
        "Population: Census 2011 via Wikipedia 'List of districts in India' (rev. 1388070484); urban share from each district's article. See docs/assumptions_and_sources.md.",
        "State Retail share: Pulse gives P2P / Retail / Utility only at state level, so the city's merchant transactions assume the state mix.",
        "Txn per user and merchants per 1,000 people reflect PhonePe's market share as much as real activity. Read them as relative signals.",
    ]
    for i, t in enumerate(notes):
        f(ws.cell(row=note_row + i, column=1), t, color=GREY, italic=True)
    widths(ws, [12, 15, 38, 14, 14, 11, 11, 12, 12, 14, 14, 14, 10, 50, 10, 10, 11, 11, 11, 12, 11, 13])
    ws.freeze_panes = "B5"
    md_first, md_last = 5, 4 + n_c

    def md(col):
        return f"Market_Data!${col}${md_first}:${col}${md_last}"

    def xl(col, row_city):
        return f"=_xlfn.XLOOKUP($A{row_city},{md('A')},{md(col)})"

    # ---------------- Unit_Economics ----------------
    ws = S["Unit_Economics"]
    title(ws, "Unit economics per merchant", "Live scenario. Rupees per merchant per month unless stated. Metro = Bengaluru, Hyderabad, Chennai.")
    f(ws["A3"], "Scenario in use:", bold=True)
    f(ws["C3"], "=Scenario_Switch!C4", color=GREEN, bold=True)
    header(ws, 5, ["Line", "Non-metro", "Metro", "How it is worked out"])
    ue = [
        ("Cost index", "1", "=in_metro_index", "Metro cities cost more (A20)", DEC2),
        ("Soundbox rental", "=in_rental", "=in_rental", "A01", INR2),
        ("App subscription (price x attach)", "=in_app_price*in_app_attach", "=in_app_price*in_app_attach", "A03 x A04", INR2),
        ("Lending referral", "=in_loan_take_rate*in_avg_loan*in_referral_fee/12", "=in_loan_take_rate*in_avg_loan*in_referral_fee/12",
         "A05 x A06 x A07 / 12", INR2),
        ("Revenue per merchant (ARPU)", "=SUM(B7:B9)", "=SUM(C7:C9)", "Sum of the three lines", INR2),
        ("Variable cost", "=in_sim_cloud+in_support", "=in_sim_cloud+in_support", "A10 + A11", INR2),
        ("Contribution", "=B10-B11", "=C10-C11", "ARPU minus variable cost", INR2),
        ("Gross margin", "=B12/B10", "=C12/C10", "Contribution / ARPU", PCT),
        ("Device cost", "=in_device_cost", "=in_device_cost", "A08", INR),
        ("Field sales cost", "=in_sales_cac*B6", "=in_sales_cac*C6", "A09 x cost index", INR),
        ("Less setup fee collected", "=-in_setup_fee", "=-in_setup_fee", "A02", '"₹"#,##0;-"₹"#,##0;"-"'),
        ("Upfront cost to sign a merchant (CAC)", "=SUM(B14:B16)", "=SUM(C14:C16)", "Device + sales cost - setup fee", INR),
        ("Payback, ignoring churn (months)", "=B17/B12", "=C17/C12", "CAC / contribution", DEC1),
        ("Payback, allowing for churn (months)",
         '=IF(1-B17*in_churn/B12<=0,"Never",LN(1-B17*in_churn/B12)/LN(1-in_churn))',
         '=IF(1-C17*in_churn/C12<=0,"Never",LN(1-C17*in_churn/C12)/LN(1-in_churn))',
         "Solve c x (1-(1-churn)^n)/churn = CAC for n", DEC1),
        ("LTV, 36-month cap", "=B12*(1-(1-in_churn)^in_ltv_cap)/in_churn", "=C12*(1-(1-in_churn)^in_ltv_cap)/in_churn",
         "Contribution over 36 months allowing for churn, not discounted", INR),
        ("LTV / CAC", "=B20/B17", "=C20/C17", "Rule of thumb: want 3x; below 1x loses money", MULT),
        ("Active merchants to cover city fixed cost", "=in_city_fixed*B6/B12", "=in_city_fixed*C6/C12",
         "A14 x cost index / contribution", IND),
    ]
    for i, (lab, b, c, how, fm) in enumerate(ue):
        row = 6 + i
        f(ws.cell(row=row, column=1), lab, bold=lab in ("Revenue per merchant (ARPU)", "Contribution", "LTV / CAC",
                                                         "Upfront cost to sign a merchant (CAC)"))
        f(ws.cell(row=row, column=2), b if b != "1" else 1, fmt=fm, color=BLUE if b == "1" else BLACK)
        f(ws.cell(row=row, column=3), c, fmt=fm)
        f(ws.cell(row=row, column=4), how, color=GREY)
    name(wb, "ue_arpu", "Unit_Economics!$B$10")
    name(wb, "ue_var", "Unit_Economics!$B$11")
    name(wb, "ue_contrib", "Unit_Economics!$B$12")
    widths(ws, [42, 14, 14, 60])

    # ---------------- Market_Sizing ----------------
    ws = S["Market_Sizing"]
    title(ws, "Market sizing: top-down, with a Pulse cross-check",
          "TAM = urban population x establishments per 1,000 x retail share x (1 + growth)^13. SAM = TAM x serviceable share. SOM = SAM x share we can win in 24 months.")
    f(ws["A3"], "Scenario in use:", bold=True)
    f(ws["C3"], "=Scenario_Switch!C4", color=GREEN, bold=True)
    header(ws, 5, ["City", "Urban population 2011", "TAM: retail shops", "SAM: shops that fit a soundbox", "SOM: shops we can hold",
                   "TAM revenue (₹ crore a year)", "SAM revenue (₹ crore a year)", "SOM revenue (₹ crore a year)",
                   "Pulse registered merchants", "Pulse merchants / TAM"])
    srow = {}
    for i, city in enumerate(cities):
        row = 6 + i
        srow[city] = row
        f(ws.cell(row=row, column=1), f"=Market_Data!A{mrow[city]}", color=GREEN)
        f(ws.cell(row=row, column=2), xl("E", row), color=GREEN, fmt=IND)
        f(ws.cell(row=row, column=3), f"=B{row}*f_estab_per_1000/1000*f_retail_share*(1+in_estab_growth)^f_years", fmt=IND)
        f(ws.cell(row=row, column=4), f"=C{row}*in_serviceable", fmt=IND)
        f(ws.cell(row=row, column=5), f"=D{row}*in_som_share", fmt=IND)
        for col, src in [(6, "C"), (7, "D"), (8, "E")]:
            f(ws.cell(row=row, column=col), f"={src}{row}*12*ue_arpu/10000000", fmt='#,##0.00')
        f(ws.cell(row=row, column=9), xl("K", row), color=GREEN, fmt=IND)
        f(ws.cell(row=row, column=10), f"=I{row}/C{row}", fmt=DEC2 + '"x"')
    tr = 6 + n_c
    f(ws.cell(row=tr, column=1), "All 10", bold=True)
    for col in range(2, 10):
        L = get_column_letter(col)
        f(ws.cell(row=tr, column=col), f"=SUM({L}6:{L}{tr - 1})", fmt=IND if col in (2, 3, 4, 5, 9) else '#,##0.00', bold=True)
    for i, t in enumerate([
        "How to read the cross-check: Pulse counts every merchant ever registered on PhonePe in the whole district (towns and villages,",
        "shops, street vendors, service businesses, duplicates and inactive ones). So it should be well above our TAM of urban retail shops.",
        "A ratio of 3x to 6x says the top-down TAM is cautious, not too big. SOM is what drives the P&L, and it is an assumption (A23).",
    ]):
        f(ws.cell(row=tr + 2 + i, column=1), t, color=GREY, italic=True)
    widths(ws, [14, 14, 13, 14, 13, 13, 13, 13, 14, 12])

    # ---------------- City_PnL_Y1 ----------------
    ws = S["City_PnL_Y1"]
    title(ws, "City P&L: 24-month ramp for each candidate city (Year 1 and Year 2)",
          "₹ lakh unless stated. Live scenario. Each block below is one city; the table at the top sums them up.")
    f(ws["A3"], "Scenario in use:", bold=True)
    f(ws["C3"], "=Scenario_Switch!C4", color=GREEN, bold=True)
    sum_cols = ["City", "Metro?", "Cost index", "SOM (shops)", "Operating breakeven month", "Active shops, month 24",
                "Revenue Year 1", "Revenue Year 2", "Operating profit, month 24", "Cumulative cash, month 24",
                "Peak cash needed", "Covers its costs within 24 months?", "Active never above SOM?"]
    header(ws, 5, sum_cols)
    block0 = 6 + n_c + 3
    BL = 28   # rows per block
    pcols = ["Month", "Sales reps", "Can sign", "Kept from last month", "New shops", "Active shops", "Revenue",
             "Variable cost", "Acquisition cost", "Fixed cost", "Operating profit", "Net cash", "Cumulative cash",
             "Covers costs from here on?"]
    prow = {}
    for i, city in enumerate(cities):
        b = block0 + i * BL
        srow_ = 6 + i
        prow[city] = b
        f(ws.cell(row=b, column=1), city, bold=True, size=11)
        f(ws.cell(row=b, column=3), "SOM:")
        f(ws.cell(row=b, column=4), f"=Market_Sizing!E{srow[city]}", color=GREEN, fmt=IND)
        f(ws.cell(row=b, column=5), "Cost index:")
        f(ws.cell(row=b, column=6), "=in_metro_index" if city in METRO else 1, color=BLACK if city in METRO else BLUE, fmt=DEC2)
        header(ws, b + 1, pcols)
        r0, rN = b + 2, b + 25
        for mth in range(1, 25):
            r = b + 1 + mth
            f(ws.cell(row=r, column=1), mth, color=BLUE)
            f(ws.cell(row=r, column=2), f"=MIN(in_reps_start+in_reps_add*(A{r}-1),in_reps_max)", fmt="0")
            f(ws.cell(row=r, column=3), f"=B{r}*in_rep_productivity*MIN(1,A{r}/3)", fmt=IND)
            f(ws.cell(row=r, column=4), "=0" if mth == 1 else f"=F{r - 1}*(1-in_churn)", fmt=IND)
            f(ws.cell(row=r, column=5), f"=MAX(0,MIN(C{r},$D${b}-D{r}))", fmt=IND)
            f(ws.cell(row=r, column=6), f"=D{r}+E{r}", fmt=IND)
            f(ws.cell(row=r, column=7), f"=(F{r}*ue_arpu+E{r}*in_setup_fee)/100000", fmt=LAKH)
            f(ws.cell(row=r, column=8), f"=F{r}*ue_var/100000", fmt=LAKH)
            f(ws.cell(row=r, column=9), f"=E{r}*(in_device_cost+in_sales_cac*$F${b})/100000", fmt=LAKH)
            f(ws.cell(row=r, column=10), f"=(in_city_fixed*$F${b}+IF(A{r}=1,in_launch_cost,0))/100000", fmt=LAKH)
            f(ws.cell(row=r, column=11), f"=(F{r}*ue_contrib-in_city_fixed*$F${b})/100000", fmt=LAKH)
            f(ws.cell(row=r, column=12), f"=G{r}-H{r}-I{r}-J{r}", fmt=LAKH)
            f(ws.cell(row=r, column=13), f"=L{r}" if mth == 1 else f"=M{r - 1}+L{r}", fmt=LAKH)
            f(ws.cell(row=r, column=14), f"=K{r}>=0" if mth == 24 else f"=AND(K{r}>=0,N{r + 1})")
        # summary row for this city
        f(ws.cell(row=srow_, column=1), city, bold=True)
        f(ws.cell(row=srow_, column=2), "Yes" if city in METRO else "No")
        f(ws.cell(row=srow_, column=3), f"=F{b}", fmt=DEC2)
        f(ws.cell(row=srow_, column=4), f"=D{b}", fmt=IND)
        f(ws.cell(row=srow_, column=5), f'=IFERROR(INDEX(A{r0}:A{rN},MATCH(TRUE,N{r0}:N{rN},0)),"Not in 24 months")', fmt="0")
        f(ws.cell(row=srow_, column=6), f"=F{rN}", fmt=IND)
        f(ws.cell(row=srow_, column=7), f"=SUM(G{r0}:G{r0 + 11})", fmt=LAKH)
        f(ws.cell(row=srow_, column=8), f"=SUM(G{r0 + 12}:G{rN})", fmt=LAKH)
        f(ws.cell(row=srow_, column=9), f"=K{rN}", fmt=LAKH)
        f(ws.cell(row=srow_, column=10), f"=M{rN}", fmt=LAKH)
        f(ws.cell(row=srow_, column=11), f"=MAX(0,-MIN(M{r0}:M{rN}))", fmt=LAKH)
        f(ws.cell(row=srow_, column=12), f'=IF(ISNUMBER(E{srow_}),"Yes","No")', bold=True)
        f(ws.cell(row=srow_, column=13), f"=MAX(F{r0}:F{rN})<=D{b}+0.001")
    f(ws.cell(row=6 + n_c + 1, column=1),
      "Operating profit = active shops x contribution - city fixed cost (before spend on new shops and launch). Net cash includes everything.",
      color=GREY, italic=True)
    widths(ws, [16, 10, 10, 12, 12, 12, 11, 11, 12, 12, 12, 12, 13, 13])
    ws.freeze_panes = "B6"
    picks = d["decision"][d["decision"].pick].sort_values("rank").city.tolist()
    ch = LineChart()
    ch.title = "Cumulative cash, recommended cities (₹ lakh)"
    ch.y_axis.title = "₹ lakh"
    ch.x_axis.title = "Month"
    for city in picks:
        b = prow[city]
        s = Series(Reference(ws, min_col=13, min_row=b + 2, max_row=b + 25), title=city)
        ch.series.append(s)
    ch.set_categories(Reference(ws, min_col=1, min_row=prow[picks[0]] + 2, max_row=prow[picks[0]] + 25))
    ch.height, ch.width = 8, 16
    chart_clean(ch)
    ws.add_chart(ch, "O5")

    # ---------------- City_Scorecard ----------------
    ws = S["City_Scorecard"]
    title(ws, "City scorecard", "Each pillar is scaled 0 to 100 across the 10 candidates (best = 100). Weights are inputs (yellow) and must add to 100%.")
    header(ws, 4, ["Pillar", "Weight", "Metric", "Better when"])
    pillars = [("Size", "size", "Average of scaled urban population and scaled Pulse registered merchants", "higher"),
               ("Growth", "growth", "Txn YoY growth (L4Q vs previous L4Q)", "higher"),
               ("Engagement", "engagement", "Txn per registered user per quarter", "higher"),
               ("Competition", "competition", "Pulse merchants per 1,000 people (more = more shops already signed up)", "lower"),
               ("Ease of operations", "ops_ease", "Judgement, 1 to 5 (reasons on Market_Data)", "higher")]
    wrow = {}
    for i, (lab, key, met, better) in enumerate(pillars):
        row = 5 + i
        wrow[key] = row
        f(ws.cell(row=row, column=1), lab)
        f(ws.cell(row=row, column=2), WEIGHTS[key], color=BLUE, fmt=PCT, fill=KEY_FILL)
        f(ws.cell(row=row, column=3), met, color=GREY)
        f(ws.cell(row=row, column=4), better)
    f(ws["A10"], "Total", bold=True)
    f(ws["B10"], "=SUM(B5:B9)", fmt=PCT, bold=True)
    f(ws["C10"], '=IF(ABS(B10-1)<0.000001,"OK: weights add to 100%","Weights must add to 100%")', bold=True)
    sc_h = 12
    header(ws, sc_h, ["City", "Urban population 2011", "Pulse registered merchants", "Txn YoY growth", "Txn per user per quarter",
                      "Merchants per 1,000 people", "Ops ease (1 to 5)", "Score: size", "Score: growth", "Score: engagement",
                      "Score: competition", "Score: ops ease", "Total score", "Rank", "Covers costs in 24 months? (P&L)",
                      "Score if it covers costs", "Pick order", "Pick?"])
    a0, aN = sc_h + 1, sc_h + n_c

    def mm(col, row, higher=True):
        rng = f"{col}${a0}:{col}${aN}"
        core = f"100*({col}{row}-MIN({rng}))/(MAX({rng})-MIN({rng}))"
        core = core if higher else f"100-{core}"
        return f"IF(MAX({rng})=MIN({rng}),50,{core})"

    for i, city in enumerate(cities):
        row = a0 + i
        f(ws.cell(row=row, column=1), f"=Market_Data!A{mrow[city]}", color=GREEN)
        for col, src, fm in [(2, "E", IND), (3, "K", IND), (4, "O", PCT), (5, "R", DEC1), (6, "T", DEC1), (7, "M", "0")]:
            f(ws.cell(row=row, column=col), xl(src, row), color=GREEN, fmt=fm)
        f(ws.cell(row=row, column=8), f"=({mm('B', row)}+{mm('C', row)})/2", fmt=DEC1)
        f(ws.cell(row=row, column=9), f"={mm('D', row)}", fmt=DEC1)
        f(ws.cell(row=row, column=10), f"={mm('E', row)}", fmt=DEC1)
        f(ws.cell(row=row, column=11), f"={mm('F', row, higher=False)}", fmt=DEC1)
        f(ws.cell(row=row, column=12), f"=100*(G{row}-1)/4", fmt=DEC1)
        f(ws.cell(row=row, column=13),
          f"=H{row}*$B${wrow['size']}+I{row}*$B${wrow['growth']}+J{row}*$B${wrow['engagement']}"
          f"+K{row}*$B${wrow['competition']}+L{row}*$B${wrow['ops_ease']}", fmt=DEC1, bold=True)
        f(ws.cell(row=row, column=14), f"=RANK(M{row},M${a0}:M${aN})", fmt="0")
        f(ws.cell(row=row, column=15), f"=City_PnL_Y1!L{6 + i}", color=GREEN)
        f(ws.cell(row=row, column=16), f'=IF(O{row}="Yes",M{row},-1)', fmt=DEC1)
        f(ws.cell(row=row, column=17), f'=IF(P{row}<0,"",RANK(P{row},P${a0}:P${aN}))', fmt="0")
        f(ws.cell(row=row, column=18), f'=IF(Q{row}="","No",IF(Q{row}<=3,"Yes","No"))', bold=True)
    f(ws.cell(row=aN + 2, column=1),
      "Picks: the 3 highest scores among cities whose P&L covers its running costs within 24 months in the scenario in use.",
      color=GREY, italic=True)
    f(ws.cell(row=aN + 3, column=1),
      "Min-max scaling only ranks the 10 cities against each other. Adding or removing a city changes every score.",
      color=GREY, italic=True)
    widths(ws, [14, 13, 13, 10, 10, 11, 9, 9, 9, 10, 11, 9, 10, 7, 12, 11, 8, 7])
    ws.freeze_panes = f"B{a0}"
    bc = BarChart()
    bc.type = "bar"
    bc.title = "Total score by city"
    bc.add_data(Reference(ws, min_col=13, min_row=sc_h, max_row=aN), titles_from_data=True)
    bc.set_categories(Reference(ws, min_col=1, min_row=a0, max_row=aN))
    bc.legend = None
    bc.height, bc.width = 8, 14
    chart_clean(bc)
    ws.add_chart(bc, f"A{aN + 5}")

    # ---------------- Sensitivity ----------------
    ws = S["Sensitivity"]
    title(ws, "Sensitivity around the Base case",
          "These tables always start from the Base column of Assumptions, whatever the scenario switch says, so they do not move when you flip it.")
    mk = ["rental", "app_attach", "app_price", "loan_take_rate", "avg_loan", "referral_fee", "sim_cloud", "support",
          "churn", "device_cost", "sales_cac", "setup_fee", "ltv_cap"]
    header(ws, 4, ["Case"] + mk + ["ARPU", "Contribution", "CAC", "LTV", "LTV / CAC", "Payback (months, with churn)"])
    cases = [("Base", None, "D"), ("Bull (all inputs)", None, "E"), ("Bear (all inputs)", None, "F")]
    tor = d["tornado"]
    for k in tor.key:
        cases.append((f"{k} at bear", k, "F"))
        cases.append((f"{k} at bull", k, "E"))
    crow = {}
    for i, (lab, flex, col) in enumerate(cases):
        row = 5 + i
        crow[lab] = row
        f(ws.cell(row=row, column=1), lab, bold=i < 3)
        for j, key in enumerate(mk):
            src_col = col if (flex is None or flex == key) else "D"
            if flex is None and col == "D":
                src_col = "D"
            ref = f"=Assumptions!{src_col}{arow[key]}"
            unit = next(r[3] for r in ROWS if r[1] == key)
            f(ws.cell(row=row, column=2 + j), ref, color=GREEN, fmt=UNIT_FMT.get(unit, DEC2))
        c = {key: f"{get_column_letter(2 + j)}{row}" for j, key in enumerate(mk)}
        o = 2 + len(mk)
        A, C_, U, L_, R = (get_column_letter(o + k) for k in range(5))
        f(ws.cell(row=row, column=o), f"={c['rental']}+{c['app_attach']}*{c['app_price']}+{c['loan_take_rate']}*{c['avg_loan']}*{c['referral_fee']}/12", fmt=INR2)
        f(ws.cell(row=row, column=o + 1), f"={A}{row}-{c['sim_cloud']}-{c['support']}", fmt=INR2)
        f(ws.cell(row=row, column=o + 2), f"={c['device_cost']}+{c['sales_cac']}-{c['setup_fee']}", fmt=INR)
        f(ws.cell(row=row, column=o + 3), f"={C_}{row}*(1-(1-{c['churn']})^{c['ltv_cap']})/{c['churn']}", fmt=INR)
        f(ws.cell(row=row, column=o + 4), f"={L_}{row}/{U}{row}", fmt=MULT, bold=True)
        f(ws.cell(row=row, column=o + 5),
          f'=IF(1-{U}{row}*{c["churn"]}/{C_}{row}<=0,"Never",LN(1-{U}{row}*{c["churn"]}/{C_}{row})/LN(1-{c["churn"]}))', fmt=DEC1)
    ltv_col = get_column_letter(2 + len(mk) + 4)
    t0 = 5 + len(cases) + 2
    f(ws.cell(row=t0, column=1), "Tornado: LTV / CAC when one input moves to its bear or bull value (others at Base)", bold=True)
    header(ws, t0 + 1, ["Input", "LTV/CAC at bear value", "LTV/CAC at bull value", "Base LTV/CAC", "Change at bear", "Change at bull", "Swing"])
    lookup = {r[1]: r for r in ROWS}
    for i, k in enumerate(tor.key):
        row = t0 + 2 + i
        f(ws.cell(row=row, column=1), lookup[k][2])
        f(ws.cell(row=row, column=2), f"={ltv_col}{crow[f'{k} at bear']}", fmt=MULT)
        f(ws.cell(row=row, column=3), f"={ltv_col}{crow[f'{k} at bull']}", fmt=MULT)
        f(ws.cell(row=row, column=4), f"={ltv_col}{crow['Base']}", fmt=MULT)
        f(ws.cell(row=row, column=5), f"=B{row}-D{row}", fmt='+0.00;-0.00')
        f(ws.cell(row=row, column=6), f"=C{row}-D{row}", fmt='+0.00;-0.00')
        f(ws.cell(row=row, column=7), f"=ABS(C{row}-B{row})", fmt=DEC2)
    tN = t0 + 1 + len(tor)
    bc = BarChart()
    bc.type = "bar"
    bc.grouping = "clustered"
    bc.overlap = 100
    bc.title = "Tornado: change in LTV/CAC from Base"
    bc.add_data(Reference(ws, min_col=5, max_col=6, min_row=t0 + 1, max_row=tN), titles_from_data=True)
    bc.set_categories(Reference(ws, min_col=1, min_row=t0 + 2, max_row=tN))
    bc.y_axis.title = "Change in LTV/CAC"
    bc.height, bc.width = 8, 16
    chart_clean(bc)
    ws.add_chart(bc, f"I{t0}")

    w0 = tN + 12
    f(ws.cell(row=w0, column=1), "Two-way table: payback in months (allowing for churn) for field sales cost x monthly churn. Other inputs at Base.", bold=True)
    f(ws.cell(row=w0 + 1, column=1), "Sales cost ↓ / churn →", bold=True)
    cac_grid = [400, 550, 700, 850, 1000, 1150]
    churn_grid = [0.010, 0.015, 0.020, 0.025, 0.030, 0.040, 0.050]
    for j, chv in enumerate(churn_grid):
        f(ws.cell(row=w0 + 1, column=2 + j), chv, color=BLUE, fmt=PCT, bold=True)
    base_contrib = f"$P${crow['Base']}"
    for i, cac in enumerate(cac_grid):
        row = w0 + 2 + i
        f(ws.cell(row=row, column=1), cac, color=BLUE, fmt=INR, bold=True)
        for j in range(len(churn_grid)):
            chc = f"{get_column_letter(2 + j)}${w0 + 1}"
            up = f"(base_device_cost+$A{row}-base_setup_fee)"
            f(ws.cell(row=row, column=2 + j),
              f'=IF(1-{up}*{chc}/{base_contrib}<=0,"Never",LN(1-{up}*{chc}/{base_contrib})/LN(1-{chc}))', fmt=DEC1)
    rng = f"B{w0 + 2}:{get_column_letter(1 + len(churn_grid))}{w0 + 1 + len(cac_grid)}"
    ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=12, start_color="63BE7B",
                                                      mid_type="num", mid_value=24, mid_color="FFEB84",
                                                      end_type="num", end_value=40, end_color="F8696B"))
    f(ws.cell(row=w0 + 2 + len(cac_grid), column=1),
      "Green = pays back within about a year; red = takes more than three years or never. 'Never' = the shop is expected to leave before paying back.",
      color=GREY, italic=True)
    widths(ws, [24] + [10] * (len(mk) + 6))
    ws.freeze_panes = "B5"
    # sanity: the contribution column letter must be P (2 + 13 + 1 = 16)
    assert get_column_letter(2 + len(mk) + 1) == "P"

    # ---------------- Forecast ----------------
    ws = S["Forecast"]
    title(ws, "Forecast: quarterly PhonePe transactions (crore)",
          "Holt-Winters (damped trend, quarterly seasons, on log scale) fitted in Python with statsmodels. Values below come from that run; MAPE is recalculated here.")
    series = ["India"] + picks
    nat = d["national"].set_index("period")["total"]
    cq = d["cityq"]
    hist_periods = [p for p in nat.index if p >= "2021Q1"]
    fc = d["next4"]
    hcols = ["Quarter", "Actual or forecast"]
    for s in series:
        hcols += [f"{s} actual", f"{s} forecast", f"{s} low (95%)", f"{s} high (95%)"]
    header(ws, 4, hcols)
    row = 5
    for p in hist_periods:
        f(ws.cell(row=row, column=1), p)
        f(ws.cell(row=row, column=2), "Actual")
        for k, s in enumerate(series):
            v = nat[p] if s == "India" else cq[(cq.city == s) & (cq.period == p)].txn_count.iloc[0]
            f(ws.cell(row=row, column=3 + 4 * k), v / 1e7, color=BLUE, fmt='#,##0.0')
        row += 1
    last_actual = row - 1
    for p in fc.period.unique():
        f(ws.cell(row=row, column=1), p)
        f(ws.cell(row=row, column=2), "Forecast")
        for k, s in enumerate(series):
            r = fc[(fc.series == s) & (fc.period == p)].iloc[0]
            for j, colname in enumerate(["forecast", "lo95", "hi95"]):
                f(ws.cell(row=row, column=4 + 4 * k + j), r[colname] / 1e7, color=BLUE, fmt='#,##0.0')
        row += 1
    # join the lines: last actual also shown as the forecast start
    for k in range(len(series)):
        f(ws.cell(row=last_actual, column=4 + 4 * k), f"={get_column_letter(3 + 4 * k)}{last_actual}", fmt='#,##0.0')
    fN = row - 1
    lc = LineChart()
    lc.title = "India: PhonePe transactions per quarter (crore), with 95% interval"
    for colx in [3, 4, 5, 6]:
        lc.series.append(Series(Reference(ws, min_col=colx, min_row=5, max_row=fN), title=ws.cell(row=4, column=colx).value))
    lc.set_categories(Reference(ws, min_col=1, min_row=5, max_row=fN))
    lc.height, lc.width = 8, 18
    chart_clean(lc)
    ws.add_chart(lc, f"A{fN + 3}")

    b0 = fN + 22
    f(ws.cell(row=b0, column=1), "Backtest: fit up to 2025Q3, forecast the 4 held-out quarters (2025Q4 to 2026Q3), compare with what happened", bold=True)
    header(ws, b0 + 1, ["Series", "Quarter", "Actual", "Holt-Winters", "Naive (last quarter)", "Seasonal naive (same quarter last year)"])
    ho = d["holdout"]
    row = b0 + 2
    brow = {}
    for s in ho.series.unique():
        g = ho[ho.series == s]
        brow[s] = (row, row + len(g) - 1)
        for _, r in g.iterrows():
            f(ws.cell(row=row, column=1), s)
            f(ws.cell(row=row, column=2), r.period)
            for j, colname in enumerate(["actual", "holt_winters", "naive", "seasonal_naive"]):
                f(ws.cell(row=row, column=3 + j), r[colname] / 1e7, color=BLUE, fmt='#,##0.0')
            row += 1
    m0 = row + 1
    header(ws, m0, ["Series", "MAPE Holt-Winters", "MAPE naive", "MAPE seasonal naive", "Best method"])
    for i, s in enumerate(brow):
        r = m0 + 1 + i
        a, z = brow[s]
        f(ws.cell(row=r, column=1), s)
        for j, col in enumerate(["D", "E", "F"]):
            f(ws.cell(row=r, column=2 + j), f"=SUMPRODUCT(ABS({col}{a}:{col}{z}-C{a}:C{z})/C{a}:C{z})/COUNT(C{a}:C{z})", fmt='0.0%')
        f(ws.cell(row=r, column=5), f'=INDEX($B${m0}:$D${m0},MATCH(MIN(B{r}:D{r}),B{r}:D{r},0))')
    f(ws.cell(row=m0 + 2 + len(brow), column=1),
      "Holt-Winters wins on 10 of 11 series. It loses on Jaipur, where growth slowed sharply in 2025 to 2026 and the naive method was closer.",
      color=GREY, italic=True)
    widths(ws, [10, 12] + [11] * (4 * len(series)))
    ws.freeze_panes = "C5"
    mape_rows = (m0 + 1, m0 + len(brow))

    # ---------------- Summary ----------------
    ws = S["Summary"]
    title(ws, "Summary: which 3 cities next, and is it worth it?", "Everything here is a formula and follows the scenario switch and the scorecard weights.")
    f(ws["A4"], "Scenario in use:", bold=True)
    f(ws["C4"], "=Scenario_Switch!C4", color=GREEN, bold=True)
    header(ws, 6, ["Pick", "City", "Total score", "SOM (shops)", "Operating breakeven month", "Peak cash needed (₹ lakh)",
                   "Cumulative cash at month 24 (₹ lakh)", "Active shops at month 24"])
    sc_rng = f"City_Scorecard!$A${a0}:$A${aN}"
    pick_rng = f"City_Scorecard!$Q${a0}:$Q${aN}"
    pnl_rng = "City_PnL_Y1!$A$6:$A$" + str(5 + n_c)
    for k in range(1, 4):
        r = 6 + k
        f(ws.cell(row=r, column=1), k, color=BLUE)
        f(ws.cell(row=r, column=2), f'=IFERROR(INDEX({sc_rng},MATCH(A{r},{pick_rng},0)),"No city qualifies")', bold=True)
        f(ws.cell(row=r, column=3), f'=IFERROR(INDEX(City_Scorecard!$M${a0}:$M${aN},MATCH(B{r},{sc_rng},0)),"-")', fmt=DEC1)
        for col, src, fm in [(4, "D", IND), (5, "E", "0"), (6, "K", LAKH), (7, "J", LAKH), (8, "F", IND)]:
            f(ws.cell(row=r, column=col), f'=IFERROR(INDEX(City_PnL_Y1!${src}$6:${src}${5 + n_c},MATCH($B{r},{pnl_rng},0)),"-")', fmt=fm)
    f(ws["A10"], "Total for the picks", bold=True)
    f(ws["F10"], "=SUM(F7:F9)", fmt=LAKH, bold=True)
    f(ws["G10"], "=SUM(G7:G9)", fmt=LAKH, bold=True)
    f(ws["A12"], "Unit economics (non-metro)", bold=True)
    for i, (lab, ref, fm) in enumerate([("Revenue per merchant per month (₹)", "Unit_Economics!B10", INR2),
                                         ("Contribution per merchant per month (₹)", "Unit_Economics!B12", INR2),
                                         ("Upfront cost to sign a merchant (₹)", "Unit_Economics!B17", INR),
                                         ("Payback allowing for churn (months)", "Unit_Economics!B19", DEC1),
                                         ("LTV / CAC (36-month cap)", "Unit_Economics!B21", MULT)]):
        f(ws.cell(row=13 + i, column=1), lab)
        f(ws.cell(row=13 + i, column=4), f"={ref}", color=GREEN, fmt=fm)
    f(ws["A19"], "Cities that cover their costs within 24 months in this scenario", bold=True)
    f(ws["D19"], f'=COUNTIF(City_PnL_Y1!L6:L{5 + n_c},"Yes")', fmt="0")
    f(ws["A20"], "Model checks", bold=True)
    f(ws["D20"], "=Checks!B4", color=GREEN, bold=True)
    notes = [
        "Reading the result:",
        "1. The scorecard ranks cities on data that does not change with the scenario, so the same cities stay on top in Base, Bull and Bear.",
        "2. Nashik ranks 3rd on the scorecard but its market is too small to cover a city team in the Base case, so Ahmedabad (4th) takes its place.",
        "3. In the Base case each pick covers its running costs within about 6 to 7 months, but paying back all the cash put in takes more than 5 years.",
        "4. In the Bull case Surat and Ahmedabad are back in cash by month 24 and Hyderabad is close. In the Bear case no city covers its costs, so the answer becomes 'do not expand'.",
        "5. So: open Surat first as a test, and open Ahmedabad and Hyderabad only if Surat's first cohorts beat the kill criteria in docs/memo.md.",
    ]
    for i, t in enumerate(notes):
        f(ws.cell(row=22 + i, column=1), t, bold=i == 0, color=BLACK if i == 0 else GREY)
    widths(ws, [8, 20, 11, 12, 14, 14, 16, 14])

    # ---------------- Checks ----------------
    ws = S["Checks"]
    title(ws, "Checks", "Each row should say TRUE. B4 sums them up.")
    f(ws["A4"], "Overall", bold=True)
    base_a = scenario("Base")
    sc = d["scorecard"]
    chk_rows = [
        ("Scorecard weights add to 100%", "=City_Scorecard!B10", "=ABS(B{r}-1)<0.000001", PCT),
        ("Scenario name is valid", "=Scenario_Switch!C6", "=ISNUMBER(B{r})", "0"),
        ("All 10 cities found in Pulse data", f"=COUNTIF(Market_Data!F{md_first}:F{md_last},\">0\")", f"=B{{r}}={n_c}", "0"),
        ("SAM never above TAM, SOM never above SAM",
         f"=SUMPRODUCT(--(Market_Sizing!D6:D{5 + n_c}>Market_Sizing!C6:C{5 + n_c}))+SUMPRODUCT(--(Market_Sizing!E6:E{5 + n_c}>Market_Sizing!D6:D{5 + n_c}))",
         "=B{r}=0", "0"),
        ("Active shops never above SOM in any city", f'=COUNTIF(City_PnL_Y1!M6:M{5 + n_c},FALSE)', "=B{r}=0", "0"),
        ("Contribution per merchant is positive", "=Unit_Economics!B12", "=B{r}>0", INR2),
        ("Pulse districts add up to Pulse state totals (largest gap, %)",
         float(d["checks"].district_vs_state_pct.abs().max()), "=B{r}<0.001", '0.000000'),
        ("Pulse P2P + Retail + Utility add up to state totals (largest gap, %)",
         float(d["checks"].types_vs_state_pct.abs().max()), "=B{r}<0.001", '0.000000'),
        ("Excel Base ARPU matches Python (₹ gap)", f"=Sensitivity!{get_column_letter(15)}{crow['Base']}-{arpu(base_a)}",
         "=ABS(B{r})<0.001", '0.000000'),
        ("Excel Base LTV/CAC matches Python (gap)", f"=Sensitivity!{ltv_col}{crow['Base']}-{ltv_to_cac(base_a)}",
         "=ABS(B{r})<0.000001", '0.000000'),
        ("Excel scorecard totals match Python (largest gap, points)",
         "=MAX(" + ",".join(f"ABS(INDEX(City_Scorecard!$M${a0}:$M${aN},MATCH(\"{c}\",City_Scorecard!$A${a0}:$A${aN},0))-{sc.loc[c, 'total_score']})" for c in cities) + ")",
         "=B{r}<0.000001", '0.000000'),
        ("Forecast MAPE here matches Python (largest gap, % points)",
         "=MAX(" + ",".join(
             f"ABS(Forecast!B{mape_rows[0] + i}*100-{row_.mape_holt_winters})" for i, row_ in enumerate(d["backtest"].itertuples())) + ")",
         "=B{r}<0.0001", '0.000000'),
    ]
    header(ws, 6, ["Check", "Value", "Pass?"])
    for i, (lab, val, test, fm) in enumerate(chk_rows):
        r = 7 + i
        f(ws.cell(row=r, column=1), lab)
        f(ws.cell(row=r, column=2), val, fmt=fm, color=BLUE if not str(val).startswith("=") else BLACK)
        f(ws.cell(row=r, column=3), test.format(r=r), bold=True)
    last = 6 + len(chk_rows)
    f(ws["B4"], f'=IF(COUNTIF(C7:C{last},FALSE)=0,"ALL {len(chk_rows)} CHECKS PASS",COUNTIF(C7:C{last},FALSE)&" CHECK(S) FAILED")', bold=True)
    f(ws.cell(row=last + 2, column=1),
      "The two Pulse rows are typed in from scripts/build_tables.py (data/processed/check_totals.csv), which does the sum over every state and quarter.",
      color=GREY, italic=True)
    f(ws.cell(row=last + 3, column=1),
      "The scorecard check holds only with the default weights; if you change the weights it will say FALSE, which is expected.",
      color=GREY, italic=True)
    widths(ws, [66, 18, 10])

    # ---------------- README ----------------
    ws = S["README"]
    title(ws, "UPI city expansion model", "Which 3 cities should a Mumbai soundbox startup open next, and does the money work?")
    lines = [
        ("Status of checks", "=Checks!B4"),
        ("", ""),
        ("How to use", ""),
        ("1.", "Pick a scenario (Base, Bull, Bear) in the yellow cell on Scenario_Switch."),
        ("2.", "Change any blue input on Assumptions (Base, Bull and Bear columns). Column G is what the model uses."),
        ("3.", "Change the scorecard weights (yellow) on City_Scorecard. They must add to 100%."),
        ("4.", "Read the answer on Summary. Check that Checks says all checks pass."),
        ("", ""),
        ("Colours", ""),
        ("Blue text", "Input or data you can change"),
        ("Black text", "Formula"),
        ("Green text", "Link to another sheet"),
        ("Yellow fill", "Key input worth testing first"),
        ("", ""),
        ("Sheets", ""),
        ("Assumptions", "Every money and sizing input, with type (FACT, DERIVED, ASSUMPTION), confidence and note"),
        ("Scenario_Switch", "The Base / Bull / Bear switch (CHOOSE uses it)"),
        ("Market_Data", "PhonePe Pulse and Census 2011 numbers for the 10 candidates (and Mumbai, Pune as benchmarks)"),
        ("City_Scorecard", "Five pillars, scaled 0 to 100, weighted; XLOOKUP pulls the data; picks the top 3 that also pass the P&L"),
        ("Market_Sizing", "TAM, SAM, SOM in shops and rupees, with a Pulse cross-check"),
        ("Unit_Economics", "Revenue, contribution, CAC, payback, LTV (36-month cap), LTV/CAC"),
        ("City_PnL_Y1", "24-month ramp for every city (Year 1 and Year 2), summary at the top"),
        ("Sensitivity", "Tornado on 5 inputs and a two-way table of sales cost x churn on payback"),
        ("Forecast", "Holt-Winters forecast from Python, with the backtest MAPE recalculated here"),
        ("Checks", "Sums, limits and Python vs Excel cross-checks"),
        ("Summary", "The answer"),
        ("", ""),
        ("Units", "₹ lakh = 1,00,000 rupees; ₹ crore = 1,00,00,000 rupees. Transactions in crore. Indian digit grouping (12,34,567)."),
        ("Data", "PhonePe Pulse (CDLA-Permissive-2.0), data to Q3 2026, PhonePe only. Census 2011. MoSPI Sixth Economic Census (2013)."),
        ("Company", "The startup is fictional. All prices and costs for it are assumptions, labelled as such."),
        ("Built by", "scripts/build_excel.py (openpyxl). Recalculated with LibreOffice and checked by tests/test_model_values.py."),
    ]
    for i, (a, b) in enumerate(lines):
        r = 4 + i
        f(ws.cell(row=r, column=1), a, bold=a in ("How to use", "Colours", "Sheets", "Status of checks"))
        cell = f(ws.cell(row=r, column=2), b, color=GREEN if str(b).startswith("=") else BLACK, bold=str(b).startswith("="))
    ws["A13"].font = Font(name=FONT, color=BLUE)
    ws["A15"].font = Font(name=FONT, color=GREEN)
    ws["A16"].fill = KEY_FILL
    widths(ws, [18, 120])

    for wsx in wb.worksheets:
        wsx.sheet_view.showGridLines = False
    S["Assumptions"]["D6"].comment = Comment("Base values are our central guess. Bull and Bear are the ends of a fair range, not extremes.", "model")
    from openpyxl.workbook.properties import CalcProperties
    for sheet in wb.worksheets:
        for chart in sheet._charts:
            chart.x_axis.tickLblPos = "low"        # axis labels outside the plot, clear of negative values
            for ser in chart.series:
                ser.smooth = False
                ser.invertIfNegative = False   # keep negative bars pointing left / down
    wb.calculation = CalcProperties(fullCalcOnLoad=True)   # Excel recalculates everything on open
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    build()
