"""Render the clinic simulation figure from the published evidence (matplotlib)."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

folder = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=folder / "holdout.png", help="Destination PNG path.")
args = parser.parse_args()
data = json.loads((folder / "evidence.json").read_text(encoding="utf-8"))
metrics = [
    ("preference_match_rate", "Preferences matched", "% of appointments", 100, 2),
    ("fragmentation_gap_minutes", "Average schedule gap", "Minutes", 1, 2),
    ("mean_wait_days", "Average wait", "Days", 1, 3),
]
fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.2))
fig.subplots_adjust(left=.07, right=.98, top=.74, bottom=.21, wspace=.43)
fig.suptitle("Clinic scheduling on held-out simulations", x=.07, ha="left", fontsize=18, weight="bold")
for ax, (key, title, units, scale, digits) in zip(axes, metrics):
    values = [data[group][key] * scale for group in ("baseline_metrics", "candidate_metrics")]
    bars = ax.bar(["Baseline", "Selected"], values, color=["#80959e", "#087b73"], width=.56)
    ax.bar_label(bars, labels=[f"{v:.{digits}f}" for v in values], padding=4, fontsize=10)
    ax.set(title=title, ylabel=units, ylim=(0, max(values) * 1.25))
    ax.yaxis.set_major_locator(MaxNLocator(4))
    if scale == 100:
        ax.set_ylim(0, 110)
        ax.set_yticks([0, 25, 50, 75, 100])
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.15)
    ax.set_axisbelow(True)
fig.text(.07, .055, "SGC Research Lab   /   PROB-002   /   Separate axis scale for each metric", color="#485a60")
fig.savefig(args.output, dpi=160, facecolor="white")
