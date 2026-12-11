"""Compact figures for the merged Historical vs Normal slide (data from stock-var-es results/)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

REPO = Path.home() / "Claude/Artifacts/stock-var-es"
OUT = Path(sys.argv[1])
COLORS = {"JPM": "#257de0", "AAPL": "#f47230", "KO": "#00b894", "UNH": "#f2a600"}
INK, INK2 = "#24313C", "#62717E"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#bbbbbb",
                     "axes.spines.top": False, "axes.spines.right": False, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.labelcolor": INK2})

# ---- ES99 contributions: portfolio vs weighted stand-alone ----
c = pd.read_csv(REPO / "results/part1/historical_es99_contribution.csv", index_col=0)
fig, ax = plt.subplots(figsize=(5.95, 1.9), dpi=300)
rows = [("Portfolio ES99", c["contribution_to_ES"]), ("Weighted stand-alone", c["weighted_standalone_ES"])]
for yi, (label, ser) in enumerate(rows):
    left = 0.0
    y = 1 - yi
    for t, v in ser.items():
        ax.barh(y, v * 100, left=left, color=COLORS[t], height=0.62, edgecolor="white", linewidth=1.2)
        ax.text(left + v * 50, y, f"{t}\n{v*100:.2f}%", ha="center", va="center", fontsize=8.5, color="black")
        left += v * 100
    ax.text(left + 0.08, y, f"{left:.2f}%", ha="left", va="center", fontsize=11, fontweight="bold", color=INK)
ax.set_yticks([1, 0], [r[0] for r in rows], fontsize=10, color=INK2)
ax.set_xlim(0, 7.6)
ax.set_xticks(range(0, 8), [f"{i}%" for i in range(8)], fontsize=9)
ax.grid(axis="x", color="#e6e6e6", lw=0.8)
ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.2)
fig.savefig(OUT / "fig_es_contrib.png", facecolor="white")
plt.close(fig)

# ---- portfolio Q-Q plot (standardised daily returns vs normal) ----
r = pd.read_csv(REPO / "results/part1/daily_returns.csv", index_col=0)["Portfolio"]
x = np.sort(((r - r.mean()) / r.std()).to_numpy())
q = stats.norm.ppf((np.arange(1, len(x) + 1) - 0.5) / len(x))
fig, ax = plt.subplots(figsize=(3.45, 1.5), dpi=300)
ax.plot([-4, 4], [-4, 4], color=INK2, lw=1.1)
ax.scatter(q, x, s=4, color="#191919", lw=0)
ax.set_xlim(-4.2, 4.2)
ax.set_ylim(min(-10, x.min() - 1), max(10, x.max() + 1))
ax.set_xlabel("Normal quantile", fontsize=9, labelpad=1)
ax.set_ylabel("Observed (std.)", fontsize=9, labelpad=1)
ax.tick_params(labelsize=8)
ax.grid(color="#e6e6e6", lw=0.6)
ax.set_axisbelow(True)
fig.tight_layout(pad=0.15)
fig.savefig(OUT / "fig_qq.png", facecolor="white")
plt.close(fig)
print("figures ok; n =", len(x), "diversification",
      round(1 - c["contribution_to_ES"].sum() / c["weighted_standalone_ES"].sum(), 4),
      "UNH share", round(c.loc["UNH", "share"], 4))
