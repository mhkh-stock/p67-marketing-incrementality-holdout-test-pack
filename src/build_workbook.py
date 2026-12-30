"""Live-formula Excel workbook (P67 SAMPLE).

Dashboard cells are formulas over the PairResults / Weekly /
Channels sheets, never pasted values, so editing an input flows
through. Only long-standing Excel functions are used (SUM, AVERAGE,
IF) so LibreOffice and Excel calculate identically.
"""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
HEAD = PatternFill("solid", fgColor="1F4E79")
HEAD_FONT = Font(color="FFFFFF", bold=True)
TITLE = Font(size=14, bold=True)
MONEY = '#,##0'
PCT = '0.00%'
NUM = '0.00'


def _sheet(wb, title, df):
    ws = wb.create_sheet(title)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=1, column=j, value=col)
        c.fill, c.font = HEAD, HEAD_FONT
        ws.column_dimensions[get_column_letter(j)].width = max(
            13, min(34, len(str(col)) + 4))
    for i, (_, r) in enumerate(df.iterrows(), 2):
        for j, col in enumerate(df.columns, 1):
            v = r[col]
            ws.cell(row=i, column=j,
                    value=float(v) if isinstance(v, (int, float)) and
                    not isinstance(v, bool) else str(v))
    ws.freeze_panes = "A2"
    return ws


def build():
    s = json.loads((OUT / "incrementality_summary_SAMPLE.json").read_text())
    pairs = pd.read_csv(OUT / "pair_results_SAMPLE.csv")
    channels = pd.read_csv(OUT / "channel_results_SAMPLE.csv")
    weekly = pd.read_csv(OUT / "weekly_totals_SAMPLE.csv")
    est = pd.read_csv(OUT / "estimator_comparison_SAMPLE.csv")
    wb = Workbook()
    ws = wb.active
    ws.title = "Dashboard"
    _sheet(wb, "PairResults", pairs)
    _sheet(wb, "Channels", channels)
    _sheet(wb, "Weekly", weekly)
    _sheet(wb, "Estimators", est)
    n = len(pairs) + 1          # last PairResults row
    pc = {c: get_column_letter(i + 1) for i, c in enumerate(pairs.columns)}
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 44
    ws["A1"] = "P67 Marketing Incrementality & Holdout Test — SAMPLE"
    ws["A1"].font = TITLE
    ws["A2"] = ("Okara Fresh & Home Online (fictional) · 10 matched geo "
                "pairs · 8 pre + 6 test weeks · seed 67")
    rows = [
        ("Gross margin assumption", s["gross_margin_assumption"], PCT,
         "Input: change this and profit/break-even update"),
        ("Break-even iROAS (=1/margin)", "=IF(B4=0,0,1/B4)", NUM,
         "Live formula"),
        ("Total treatment spend, test (PKR)",
         f"=SUM(PairResults!{pc['treatment_spend_pkr']}2:"
         f"{pc['treatment_spend_pkr']}{n})", MONEY, "Live formula"),
        ("Total incremental revenue, DiD (PKR)",
         f"=SUM(PairResults!{pc['incremental_revenue_pkr']}2:"
         f"{pc['incremental_revenue_pkr']}{n})", MONEY, "Live formula"),
        ("iROAS (incremental revenue / spend)", "=IF(B6=0,0,B7/B6)", NUM,
         "Live formula"),
        ("Incremental profit (PKR)", "=B7*B4-B6", MONEY, "Live formula"),
        ("Mean pair lift (%)",
         f"=AVERAGE(PairResults!{pc['lift_pct']}2:{pc['lift_pct']}{n})/100",
         PCT, "Live formula (unweighted pair mean)"),
        ("Headline DiD lift (%)", s["headline"]["lift_pct"] / 100, PCT,
         "From summary JSON (counterfactual-weighted)"),
        ("Holdout spillover spend (PKR)",
         f"=SUM(PairResults!{pc['holdout_spend_pkr']}2:"
         f"{pc['holdout_spend_pkr']}{n})", MONEY, "Live formula"),
        ("Placebo lift, pre-period split (%)",
         s["placebo"]["lift_pct"] / 100, PCT, "Should be near zero"),
        ("MDE lift at 80% power (%)", s["power"]["mde_lift_pct"] / 100, PCT,
         "Design MDE from pre-period pair noise"),
        ("Verification checks", s["verification_checks"], '0',
         "src/checks.py total"),
    ]
    for i, (label, value, fmt, note) in enumerate(rows, 4):
        ws.cell(row=i, column=1, value=label).font = Font(bold=True)
        c = ws.cell(row=i, column=2, value=value)
        c.number_format = fmt
        ws.cell(row=i, column=3, value=note)
    ws["A17"] = ("SAMPLE synthetic data with planted lift by channel; "
                 "see README limitations. Formulas in column B are live.")
    path = OUT / "incrementality_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build())
