"""Usage: python make_charts.py  -> docs/time_saved.png

Hours per monthly run, manual process vs this pipeline.
ILLUSTRATIVE ESTIMATES: replace with your own measurements in STEPS below.
"""
from pathlib import Path

import numpy as np

from close.viz import BLUE, GRAY, TEXT, save, setup

TITLE = "Month-end close"
STEPS = [
    ("Pull data (7 queries, exports)", 3.0, 0.1),
    ("Build schedules in Excel", 3.0, 0.1),
    ("Reconcile & fix formula errors", 2.0, 0.5),
    ("Format workbook & JE summary", 1.5, 0.0),
    ("Accountant review", 1.0, 1.0),
]  # (step, manual hours, automated hours)

out = Path("docs"); out.mkdir(exist_ok=True)
labels = [s[0] for s in STEPS][::-1]
manual = np.array([s[1] for s in STEPS][::-1]); auto = np.array([s[2] for s in STEPS][::-1])
fig, ax = setup((8, 0.55 * len(STEPS) + 1.6))
y = np.arange(len(STEPS)); h = 0.38
ax.barh(y + h / 2, manual, h, color=GRAY, label="Manual")
ax.barh(y - h / 2, auto, h, color=BLUE, label="Automated")
for yi, m, a in zip(y, manual, auto):
    ax.text(m, yi + h / 2, f"  {m:g} h", va="center", fontsize=8, color=TEXT)
    ax.text(a, yi - h / 2, f"  {a:g} h", va="center", fontsize=8, color=TEXT)
ax.set_yticks(y, labels); ax.grid(axis="y", visible=False); ax.grid(axis="x", color="#e6e6e6")
ax.set_xlim(0, manual.max() * 1.25); ax.set_xlabel("Hours per month-end")
ax.legend(frameon=False, loc="lower right")
ax.set_title(f"{TITLE}: {manual.sum():g} h → {auto.sum():g} h per month (−{1 - auto.sum() / manual.sum():.0%})")
save(fig, out / "time_saved.png", "Illustrative estimates – no company data")
print("Chart written to docs/time_saved.png")
