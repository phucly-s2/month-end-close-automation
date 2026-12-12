"""Run the month-end close.

  python run_close.py --month 2026-11            # synthetic data -> output/close_2026-11.xlsx
In production, load each table with the queries in sql/ (BigQuery, @close_month parameter) instead of the generator.
"""
import argparse
from pathlib import Path

from close.data import generate
from close.schedules import run_all
from close.workbook import journal_summary, write

ap = argparse.ArgumentParser()
ap.add_argument("--month", default="2026-11", help="month being closed, YYYY-MM")
args = ap.parse_args()
close_month = f"{args.month}-01"

schedules = run_all(generate(close_month), close_month)
out = Path("output") / f"close_{args.month}.xlsx"
out.parent.mkdir(exist_ok=True)
write(schedules, close_month, str(out))
print(journal_summary(schedules).to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
print(f"\nWorkbook: {out}")
