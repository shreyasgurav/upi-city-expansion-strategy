"""Shared chart style. Blue for the main data, grey for context, more colours only when groups must
be told apart (fixed order, never cycled). A source note sits under each chart."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
YELLOW = "#f2a600"
MAGENTA = "#ee7fac"
SERIES = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA]
GREY = "#9aa0a8"
LIGHT = "#d5d9df"
INK = "#191919"
INK2 = "#666666"
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

IMAGES = Path(__file__).resolve().parents[1] / "reports" / "images"


def style() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "font.size": 10, "font.family": "DejaVu Sans",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#C8CCD2", "axes.labelcolor": INK, "axes.titlesize": 12,
        "axes.titleweight": "bold", "axes.titlelocation": "left",
        "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": "#ECEEF1",
        "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False,
    })


def save(fig, name: str, source: str) -> Path:
    IMAGES.mkdir(parents=True, exist_ok=True)
    fig.text(0.01, 0.005, f"Source: {source}", fontsize=8, color=INK2, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    path = IMAGES / f"{name}.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def lakh(v: float) -> str:
    """Indian grouping: 1234567 -> '12,34,567'."""
    neg, v = v < 0, abs(int(round(v)))
    s = str(v)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if neg else "") + s
