"""Write all schedules to one audit-ready Excel workbook: a summary of the entries to book, then one sheet per
schedule with its context, method and source query, and amounts kept as numbers (formatted, not converted to text)."""
from __future__ import annotations

import pandas as pd

from .config import Policy

NOTES = {
    "return_reserve": ("Return reserve – web orders",
        ["Context: web orders can be returned within a return window, and returns take additional time to process.",
         "Method: reserve x% of this month's and y% of last month's revenue; z% and w% of COGS (rates in close/config.py).",
         "Each month the estimate is trued up against actual returns in the revenue reconciliation."]),
    "styling_fee": ("Styling fee deferral – subscription boxes",
        ["Context: the non-refundable styling fee is charged when the customer checks out the box.",
         "Revenue is recognised when ownership of the box transfers (at the end of the try-at-home period).",
         "Method: fees already charged for boxes whose ownership transfers next month are deferred."]),
    "box_revenue": ("Subscription box revenue estimate",
        ["Context: customers can return items for some time after the try-at-home period, so charges continue after month-end.",
         "Method: estimated receivable = average of two methods vs. the trailing N-month average of mature months:",
         "  M1 = items sent x (average charge per item - this month's charge per item)",
         "  M2 = initial charges x (average follow-up-charge % - this month's follow-up-charge %)",
         "Estimated revenue = amount charged + estimated receivable + add-on purchases."]),
    "store_credit": ("Store credit movements",
        ["Store credit issued (member auto-charge, refunds) and used on orders during the month, excluding test accounts.",
         "Feeds the store-credit liability roll-forward and the breakage estimate."]),
    "loyalty": ("Loyalty program liability",
        ["Context: members earn points on purchases kept; P points are worth one reward of $V.",
         "Balances are grouped in P-point brackets (bracket K = K rewards or more).",
         "Method: liability = $ value of point balances at month-end x trailing-12-month redemption rate of the bracket.",
         "Redemption rate = $ of points redeemed in the last 12 months / $ of balances 12 months ago (table below)."]),
    "revenue_cogs": ("Revenue & COGS by stream – last 13 months", ["Used to reconcile estimates booked in prior months with actuals."]),
    "gift_cards": ("E-gift card sales", ["E-gift cards sold by month and channel: a liability until redeemed."]),
}
SOURCES = {
    "revenue_cogs": "sql/revenue_cogs_by_stream.sql", "return_reserve": "sql/revenue_cogs_by_stream.sql",
    "styling_fee": "sql/subscription_boxes.sql", "box_revenue": "sql/subscription_boxes.sql",
    "store_credit": "sql/store_credit_movements.sql", "loyalty": "sql/loyalty_balances.sql", "gift_cards": "sql/gift_card_sales.sql",
}


def journal_summary(s: dict) -> pd.DataFrame:
    rr, lt = s["return_reserve"], s["loyalty"]
    last = s["box_revenue"].iloc[-1]
    rows = [
        ("Return reserve – revenue", "Dr Revenue / Cr Refund liability", rr.loc["Total", "revenue_reserve"]),
        ("Return reserve – COGS", "Dr Inventory (returns asset) / Cr COGS", rr.loc["Total", "cogs_reserve"]),
        ("Styling fee deferral", "Dr Revenue / Cr Deferred revenue", s["styling_fee"]["styling_fee_deferred"].iloc[0]),
        ("Subscription box receivable", "Dr Accounts receivable / Cr Revenue", last["receivable_est"]),
        ("Loyalty program liability (balance)", "Adjust Deferred revenue – loyalty to this balance", lt.loc["Total", "liability"]),
        ("Store credit – net change", "Roll-forward of store credit liability", s["store_credit"].loc["net change in balance", "amount"]),
    ]
    return pd.DataFrame(rows, columns=["Item", "Entry", "Amount"])


def write(s: dict, close_month: str, path: str, policy: Policy = Policy()) -> None:
    with pd.ExcelWriter(path, engine="xlsxwriter") as xw:
        wb = xw.book
        title = wb.add_format({"bold": True, "font_size": 14})
        bold = wb.add_format({"bold": True})
        note = wb.add_format({"italic": True, "font_color": "#555555"})
        money = wb.add_format({"num_format": "#,##0.00"})
        pct = wb.add_format({"num_format": "0.0%"})

        summ = journal_summary(s)
        summ.to_excel(xw, sheet_name="Summary", startrow=4, index=False)
        ws = xw.sheets["Summary"]
        ws.write(0, 0, policy.company_name, title)
        ws.write(1, 0, f"Month-end close – {pd.Timestamp(close_month):%B %Y}", bold)
        ws.write(2, 0, "Entries to book, from the schedules in this workbook. Each sheet documents its method and source query.", note)
        ws.set_column(0, 0, 38); ws.set_column(1, 1, 50); ws.set_column(2, 2, 16, money)
        ws.set_landscape(); ws.fit_to_pages(1, 0)

        fmt_cols = {"rate": pct, "pct": pct}
        sheet_names = {"return_reserve": "Return reserve", "styling_fee": "Styling fee deferral", "box_revenue": "Box revenue estimate",
                       "store_credit": "Store credit", "loyalty": "Loyalty liability", "revenue_cogs": "Revenue & COGS 13M",
                       "gift_cards": "E-gift cards"}
        for key, (name, lines) in NOTES.items():
            sheet = sheet_names[key]
            df = s[key]
            start = len(lines) + 4
            df.to_excel(xw, sheet_name=sheet, startrow=start)
            w = xw.sheets[sheet]
            w.write(0, 0, name, title)
            for i, line in enumerate(lines):
                w.write(1 + i, 0, line, note)
            w.write(len(lines) + 2, 0, f"Source: {SOURCES[key]}", note)
            w.set_column(0, 0, 44)
            w.set_landscape(); w.fit_to_pages(1, 0)
            for j, col in enumerate(df.columns, start=1):
                f = next((v for k, v in fmt_cols.items() if k in str(col)), money)
                w.set_column(j, j, 18, f)
            if key == "loyalty":
                r = s["loyalty_rates"]
                r0 = start + len(df) + 3
                w.write(r0 - 1, 0, "Trailing-12-month redemption rate by bracket", bold)
                r.to_excel(xw, sheet_name=sheet, startrow=r0)
