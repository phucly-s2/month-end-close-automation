"""Usage: python make_charts.py  -> PNG charts in docs/ (synthetic data)."""
from pathlib import Path

from close.data import generate
from close.schedules import run_all
from close.viz import BLUE, GRAY, ORANGE, TEXT, TEXT2, save, setup
from close.workbook import journal_summary

M = "2026-11-01"
s = run_all(generate(M), M)
out = Path("docs"); out.mkdir(exist_ok=True)
NOTE = "Synthetic data – illustrative only"

# 1. Entries to book this month
je = journal_summary(s).iloc[::-1]
fig, ax = setup((8, 3.8))
ax.barh(je.Item, je.Amount, color=BLUE, height=0.55)
for y, v in enumerate(je.Amount):
    ax.text(v, y, f"  ${v:,.0f}", va="center", color=TEXT, fontsize=9)
ax.set_xlim(0, je.Amount.max() * 1.2); ax.grid(axis="y", visible=False); ax.grid(axis="x", color="#e6e6e6")
ax.xaxis.set_major_formatter(lambda v, _: f"${v/1000:,.0f}k")
ax.set_title("Month-end entries prepared by the pipeline – Nov 2026")
save(fig, out / "close_entries.png", NOTE)

# 2. Subscription box receivable: estimate per month
b = s["box_revenue"]
fig, ax = setup((8, 3.8))
x = range(len(b))
ax.plot(x, b.receivable_est, color=BLUE, lw=2, marker="o", ms=5)
ax.axhline(0, color=GRAY, lw=0.8)
ax.annotate("booked this month", (len(b) - 1, b.receivable_est.iloc[-1]), xytext=(-150, -25), textcoords="offset points",
            color=TEXT, fontsize=9, arrowprops={"arrowstyle": "-", "color": TEXT2})
ax.text(1.5, b.receivable_est.iloc[:6].max(), "mature months ≈ 0\n(charging complete)", color=TEXT2, fontsize=9, va="bottom")
ax.set_xticks(list(x), [str(i)[:7] for i in b.index], rotation=0, fontsize=8)
ax.yaxis.set_major_formatter(lambda v, _: f"${v/1000:,.0f}k")
ax.set_title("Subscription box receivable by box month")
save(fig, out / "box_receivable.png", NOTE)

# 3. Loyalty liability by points bracket
lt = s["loyalty"].drop("Total")
fig, ax = setup((8, 3.8))
ax.bar(lt.index.astype(str), lt.liability, color=ORANGE, width=0.6)
ax.yaxis.set_major_locator(__import__("matplotlib").ticker.MultipleLocator(5000))
ax.yaxis.set_major_formatter(lambda v, _: f"${v/1000:,.0f}k")
ax.set_xlabel("Points bracket (top bracket = capped)")
ax.set_title(f"Loyalty liability by bracket – total ${lt.liability.sum():,.0f}")
save(fig, out / "loyalty_liability.png", NOTE)
print("Charts written to docs/")
