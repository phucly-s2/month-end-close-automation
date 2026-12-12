"""Shared chart style: thin marks, recessive axes, direct labels, colour-blind-safe palette."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, AQUA, RED, VIOLET, GRAY = "#257de0", "#f47230", "#00b894", "#ec4647", "#6a4ce2", "#9a9a9a"
SERIES = [BLUE, ORANGE, AQUA, VIOLET]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


def setup(figsize=(8, 4.5)):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
                         "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titleweight": "bold", "axes.titlesize": 12,
                         "axes.titlecolor": TEXT, "axes.titlelocation": "left", "text.parse_math": False})
    fig, ax = plt.subplots(figsize=figsize)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    return fig, ax


def save(fig, path, note=None):
    if note:
        fig.text(0.01, 0.01, note, fontsize=8, color=TEXT2)
    fig.tight_layout(rect=(0, 0.03 if note else 0, 1, 1))
    fig.savefig(path, dpi=160); plt.close(fig)
