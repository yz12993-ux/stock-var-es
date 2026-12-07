"""Presentation figures (16:9 PNG) from the CSVs in results/. Run after analysis.py."""
from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats

import risk

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
TICKERS = ["JPM", "AAPL", "KO", "UNH"]
ASSETS = TICKERS + ["Portfolio"]

# Colour = identity, fixed across every chart (validated for colour-blind separation).
COLOR = {"JPM": "#257de0", "AAPL": "#f47230", "KO": "#00b894", "UNH": "#f2a600", "Portfolio": "#191919"}
METHOD_COLOR = {"Normal": "#6a4ce2", "Student-t": "#ee7fac", "Historical": "#008a17"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE_RAMP = ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
STRESS = [("2020-02-19", "2020-03-23", "COVID crash"),
          ("2022-01-03", "2022-10-12", "2022 rate hikes"),
          ("2025-04-16", "2025-05-15", "UNH guidance cut")]

plt.rcParams.update({
    "figure.figsize": (13.33, 7.5), "figure.dpi": 100, "savefig.dpi": 200,
    "font.size": 14, "axes.titlesize": 20, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.labelsize": 14, "axes.axisbelow": True, "axes.labelcolor": INK2, "axes.edgecolor": "#bbbbbb",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2,
    "legend.frameon": False, "legend.fontsize": 13, "lines.linewidth": 2,
    "figure.constrained_layout.use": True,
})


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def save(fig, name, note=None):
    if note:
        fig.text(0.01, -0.01, note, fontsize=10.5, color=INK2, ha="left", va="top")
    fig.savefig(FIG / name, facecolor="white", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print("saved", name)


def subtitle(ax, text):
    ax.text(0, 1.015, text, transform=ax.transAxes, fontsize=13.5, color=INK2, va="bottom")


SOURCE = "Data: Alpaca Market Data (SIP), daily bars adjusted for splits and dividends, 2016-01-04 to 2026-12-01. " \
         "Portfolio = 25% each, rebalanced daily. 1-day horizon."


# --------------------------------------------------------------------------- 01
def fig_growth(r):
    w = (1 + r).cumprod()
    fig, ax = plt.subplots()
    for s, e, lab in STRESS:
        ax.axvspan(pd.Timestamp(s), pd.Timestamp(e), color="#f0f0f0", lw=0, zorder=0)
        ax.text(pd.Timestamp(s), 0.985, lab, transform=ax.get_xaxis_transform(), fontsize=11,
                color=INK2, va="top", ha="left")
    for a in ASSETS:
        ax.plot(w.index, w[a], color=COLOR[a], lw=2.6 if a == "Portfolio" else 1.8, label=a)
    # End labels, nudged apart in log space so they never overlap.
    ends = sorted(((np.log(w[a].iloc[-1]), a) for a in ASSETS))
    pos, gap = [], 0.14
    for y, a in ends:
        pos.append(max(y, pos[-1] + gap) if pos else y)
    for (y, a), yl in zip(ends, pos):
        ax.annotate(f"{a}  ${w[a].iloc[-1]:.1f}", (w.index[-1], np.exp(yl)), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=12.5, color=INK)
    ax.set_yscale("log")
    ax.set_yticks([0.5, 1, 2, 4, 8, 16])
    ax.set_yticklabels(["$0.5", "$1", "$2", "$4", "$8", "$16"])
    ax.set_xlim(w.index[0], w.index[-1] + pd.Timedelta(days=330))
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_title("Growth of $1 invested in January 2016 (total return, log scale)", pad=30)
    subtitle(ax, "AAPL compounded fastest; UNH gave back most of its gains in 2025")
    ax.legend(loc="upper left", ncol=5, bbox_to_anchor=(0, 0.94))
    save(fig, "01_growth_of_1.png", SOURCE)


# --------------------------------------------------------------------------- 02
def fig_distributions(r, full):
    fig, axes = plt.subplots(2, 2, sharex=True)
    for ax, a in zip(axes.flat, TICKERS):
        x = r[a]
        row = full[(full.asset == a) & (full.alpha == 0.99)].iloc[0]
        bins = np.linspace(-0.16, 0.16, 129)
        ax.hist(x.clip(-0.16, 0.16), bins=bins, density=True, color=COLOR[a], alpha=0.85, lw=0)
        g = np.linspace(-0.16, 0.16, 400)
        ax.plot(g, stats.norm.pdf(g, x.mean(), x.std()), color=INK, lw=1.6, label="Normal fit")
        ax.axvline(-row.HS_VaR, color=INK, lw=1.4)
        ax.axvline(-row.HS_ES, color=INK, lw=1.4, ls=(0, (4, 3)))
        ymax = ax.get_ylim()[1]
        ax.text(-row.HS_VaR + 0.002, ymax * 0.82, f"VaR99\n{pct(row.HS_VaR)}", fontsize=11.5, color=INK)
        ax.text(-row.HS_ES - 0.002, ymax * 0.55, f"ES99\n{pct(row.HS_ES)}", fontsize=11.5, color=INK, ha="right")
        ax.set_title(f"{a}   excess kurtosis {stats.kurtosis(x):.1f}", fontsize=15)
        ax.set_yticks([])
        ax.xaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
        ax.set_xlim(-0.16, 0.12)
    axes[0, 0].legend(loc="upper right")
    fig.suptitle("Daily returns are fat-tailed: more extreme days than a normal curve predicts",
                 fontsize=20, fontweight="bold", x=0.01, ha="left")
    save(fig, "02_return_distributions.png",
         SOURCE + "  Solid line = historical VaR99, dashed = ES99 (mean loss beyond VaR).")


# --------------------------------------------------------------------------- 03
def fig_qq(r):
    fig, axes = plt.subplots(1, 5, sharey=False, figsize=(13.33, 5.2))
    for ax, a in zip(axes, ASSETS):
        x = np.sort(((r[a] - r[a].mean()) / r[a].std()).to_numpy())
        q = stats.norm.ppf((np.arange(1, len(x) + 1) - 0.5) / len(x))
        ax.plot([-4, 4], [-4, 4], color=INK2, lw=1.2)
        ax.scatter(q, x, s=10, color=COLOR[a], lw=0)
        ax.set_title(a, fontsize=15)
        ax.set_xlim(-4.2, 4.2); ax.set_ylim(-13, 10)
        ax.set_xlabel("Normal quantile")
        ax.set_aspect("auto")
    axes[0].set_ylabel("Observed (standardised)")
    fig.suptitle("Q-Q plots: both tails bend away from the normal line in every stock",
                 fontsize=20, fontweight="bold", x=0.01, ha="left")
    save(fig, "03_qq_plots.png", "Points below the grey line on the left = losses larger than a normal distribution allows (above it on the right = larger gains).")


# --------------------------------------------------------------------------- 04
def fig_methods(full):
    d = full[full.alpha == 0.99].set_index("asset").loc[ASSETS]
    methods = [("Normal", "Normal"), ("Student-t", "t"), ("Historical", "HS")]
    fig, axes = plt.subplots(1, 2, sharey=True)
    x = np.arange(len(ASSETS))
    bw = 0.26
    for ax, kind in zip(axes, ["VaR", "ES"]):
        for i, (lab, key) in enumerate(methods):
            vals = d[f"{key}_{kind}"].to_numpy()
            ax.bar(x + (i - 1) * bw, vals, bw - 0.03, color=METHOD_COLOR[lab], label=lab)
        for j, a in enumerate(ASSETS):
            ax.text(j + bw, d.loc[a, f"HS_{kind}"] + 0.002, pct(d.loc[a, f"HS_{kind}"]),
                    ha="center", fontsize=11, color=INK)
        ax.set_xticks(x, ASSETS)
        ax.set_title(f"99% {kind}", fontsize=17)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("1-day loss, % of position")
    axes[0].legend(loc="upper left")
    under = d["Normal_ES_understatement"]
    fig.suptitle(f"The normal model understates 99% ES by {pct(under.min(), 0)}–{pct(under.max(), 0)} "
                 "versus history", fontsize=20, fontweight="bold", x=0.01, ha="left")
    save(fig, "04_var_es_by_method.png", SOURCE + "  Labels show the historical-simulation value.")


# --------------------------------------------------------------------------- 05
def fig_rolling(bt):
    fc = pd.read_csv(RES / "rolling_forecasts_portfolio_99.csv", index_col=0, parse_dates=True).dropna()
    fig, ax = plt.subplots()
    ax.bar(fc.index, fc["return"], width=1.6, color="#c4c4c4", lw=0, label="Portfolio daily return")
    lines = {"HS": ("Historical, 250-day window", METHOD_COLOR["Historical"]),
             "FHS": ("Filtered historical (EWMA-scaled)", "#0e3d7e")}
    for m, (lab, c) in lines.items():
        ax.plot(fc.index, -fc[f"{m}_VaR"], color=c, lw=1.6, label=f"−VaR99: {lab}")
    hit = fc[-fc["return"] > fc["HS_VaR"]]
    ax.scatter(hit.index, hit["return"], s=34, color=METHOD_COLOR["Historical"], edgecolor="white",
               lw=1, zorder=5, label=f"Breach of historical VaR ({len(hit)})")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
    ax.set_ylim(-0.21, 0.11)
    b = bt[(bt.asset == "Portfolio") & (bt.alpha == 0.99)].set_index("method")
    ax.set_title("Rolling 99% VaR: a fixed window reacts too slowly when volatility jumps", pad=30)
    subtitle(ax, f"Expected {b.loc['HS', 'expected_breaches']:.0f} breaches;  historical window "
                 f"{b.loc['HS', 'actual_breaches']},  filtered historical {b.loc['FHS', 'actual_breaches']}")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    save(fig, "05_rolling_var_backtest.png",
         "One-day-ahead forecasts use only data up to the previous close. First forecast after 250 days (Jan 2017).")


# --------------------------------------------------------------------------- 06
def fig_backtest(bt):
    b = bt[bt.asset == "Portfolio"]
    names = {"HS": "Historical\n250d", "Normal": "Normal\n250d", "EWMA": "EWMA\nλ=0.94", "FHS": "Filtered\nhistorical"}
    fig, axes = plt.subplots(1, 2)
    for ax, a in zip(axes, [0.95, 0.99]):
        d = b[b.alpha == a].set_index("method").loc[list(names)]
        x = np.arange(len(d))
        ax.bar(x, d.actual_breaches, 0.6, color="#338ced")
        exp = d.expected_breaches.iloc[0]
        ax.axhline(exp, color=INK, lw=1.6)
        for i, (m, row) in enumerate(d.iterrows()):
            verdict = "pass" if row.kupiec_p >= 0.05 else "reject"
            pv = f"{row.kupiec_p:.3f}" if row.kupiec_p < 0.1 else f"{row.kupiec_p:.2f}"
            ax.text(i, max(row.actual_breaches, exp) + exp * 0.03, f"{row.actual_breaches:.0f}\np={pv} {verdict}",
                    ha="center", va="bottom", fontsize=11.5, color=INK)
        ax.set_xticks(x, [names[m] for m in d.index])
        ax.set_title(f"{int(a * 100)}% VaR   (black line = expected {exp:.0f})", fontsize=17)
        ax.set_ylim(0, d.actual_breaches.max() * 1.3)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Days the loss exceeded VaR")
    fig.suptitle("Portfolio VaR backtest, Jan 2017 – Dec 2026: only filtered historical simulation passes at both levels",
                 fontsize=19, fontweight="bold", x=0.01, ha="left")
    save(fig, "06_backtest_breaches.png",
         "p = Kupiec proportion-of-failures test; 'reject' means the breach count is inconsistent with the VaR level at 5% significance.")


# --------------------------------------------------------------------------- 07
def fig_yearly(yr):
    m = yr.pivot(index="asset", columns="year", values="ES").loc[ASSETS]
    cmap = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
    fig, ax = plt.subplots(figsize=(13.33, 5.6))
    im = ax.imshow(m.to_numpy(), cmap=cmap, aspect="auto", vmin=0, vmax=m.to_numpy().max())
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v = m.iat[i, j]
            ax.text(j, i, f"{v * 100:.1f}", ha="center", va="center", fontsize=12.5,
                    color="white" if v > m.to_numpy().max() * 0.55 else INK)
    ax.set_xticks(range(m.shape[1]), m.columns)
    ax.set_yticks(range(m.shape[0]), m.index)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01)
    cb.set_label("ES95, % per day")
    cb.ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}")
    ax.set_title("Tail risk by year (historical 95% ES, % per day): 2020 for everyone, 2025 for UNH", pad=14)
    save(fig, "07_yearly_es_heatmap.png", "Each cell uses only that calendar year's ~250 daily returns.")


# --------------------------------------------------------------------------- 08
def fig_contribution(comp, head):
    d = comp[comp.alpha == 0.99].set_index("asset").loc[TICKERS]
    fig, ax = plt.subplots(figsize=(13.33, 5.4))
    rows = [("Sum of stand-alone ES\n(25% × each stock)", "weighted_standalone_ES"),
            ("Portfolio ES99\n(Euler contributions)", "component_ES")]
    for y, (lab, col) in enumerate(rows):
        left = 0.0
        for a in TICKERS:
            v = d.loc[a, col]
            ax.barh(y, v, left=left, height=0.55, color=COLOR[a], edgecolor="white", lw=2,
                    label=a if y == 0 else None)
            if v > 0.0025:
                ax.text(left + v / 2, y, f"{a}\n{pct(v, 2)}", ha="center", va="center", fontsize=12,
                        color=INK)
            left += v
        ax.text(left + 0.0008, y, pct(left, 2), va="center", fontsize=14, fontweight="bold", color=INK)
    ax.set_yticks([0, 1], [r[0] for r in rows])
    ax.xaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
    ax.set_xlim(0, d.weighted_standalone_ES.sum() * 1.12)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4)
    share = d.share_of_portfolio_ES
    ax.set_title(f"Diversification cuts 99% ES by {pct(head['diversification_benefit_ES_99'], 0)}; "
                 f"UNH is the largest contributor ({pct(share['UNH'], 0)})", pad=14)
    save(fig, "08_es_contribution.png",
         "Contribution = weight × average stock loss on the portfolio's worst 1% of days; contributions add up to portfolio ES.")


# --------------------------------------------------------------------------- 09
def fig_correlation(r):
    c = r[TICKERS].corr()
    avg = pd.read_csv(RES / "rolling_avg_correlation_250d.csv", index_col=0, parse_dates=True).iloc[:, 0]
    fig, (a1, a2) = plt.subplots(1, 2, gridspec_kw={"width_ratios": [1, 1.7]})
    cmap = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
    a1.imshow(c.to_numpy(), cmap=cmap, vmin=0, vmax=1)
    for i in range(4):
        for j in range(4):
            v = c.iat[i, j]
            a1.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=14, color="white" if v > 0.6 else INK)
    a1.set_xticks(range(4), TICKERS); a1.set_yticks(range(4), TICKERS)
    a1.grid(False)
    for s in a1.spines.values():
        s.set_visible(False)
    a1.set_title("Full-sample correlation", fontsize=16)
    a2.plot(avg.index, avg, color=INK, lw=2)
    peak = avg.idxmax()
    a2.annotate(f"peak {avg.max():.2f}\n({peak:%b %Y})", (peak, avg.max()), xytext=(25, -10),
                textcoords="offset points", fontsize=12, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=1))
    a2.axhline(c.to_numpy()[np.triu_indices(4, 1)].mean(), color=INK2, lw=1.2)
    a2.text(avg.index[0], c.to_numpy()[np.triu_indices(4, 1)].mean() + 0.02, "full-sample average",
            fontsize=11.5, color=INK2, va="bottom")
    a2.set_title("Average pairwise correlation, rolling 250 days", fontsize=16)
    a2.set_ylim(0, max(0.8, avg.max() + 0.08))
    a2.xaxis.set_major_locator(mdates.YearLocator(2))
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.suptitle("Correlations are moderate on average but jump in a market-wide crisis",
                 fontsize=20, fontweight="bold", x=0.01, ha="left")
    save(fig, "09_correlation.png", "Diversification is weakest exactly when it is needed most.")


# --------------------------------------------------------------------------- 10
def fig_drawdowns(r):
    dd = (1 + r).cumprod()
    dd = dd / dd.cummax() - 1
    fig, axes = plt.subplots(2, 2, sharex=True, sharey=True)
    for ax, a in zip(axes.flat, TICKERS):
        ax.fill_between(dd.index, dd[a], 0, color=COLOR[a], alpha=0.85, lw=0, label=a)
        ax.plot(dd.index, dd["Portfolio"], color=INK, lw=1.2, label="Portfolio")
        t = dd[a].idxmin()
        ax.annotate(f"{pct(dd[a].min(), 0)} ({t:%b %Y})", (t, dd[a].min()), xytext=(10, 4),
                    textcoords="offset points", fontsize=12, color=INK)
        ax.set_title(a, fontsize=15)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
        ax.set_ylim(-0.72, 0.03)
    axes[0, 0].legend(loc="lower left")
    for ax in axes[1]:
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.suptitle("Drawdown from previous peak: the portfolio's worst was "
                 f"{pct(dd['Portfolio'].min(), 0)} vs {pct(dd[TICKERS].min().min(), 0)} for the worst stock",
                 fontsize=20, fontweight="bold", x=0.01, ha="left")
    save(fig, "10_drawdowns.png", SOURCE)


def main():
    FIG.mkdir(exist_ok=True)
    r = pd.read_csv(RES / "daily_returns.csv", index_col=0, parse_dates=True)
    full = pd.read_csv(RES / "var_es_full_sample.csv")
    bt = pd.read_csv(RES / "backtest.csv")
    yr = pd.read_csv(RES / "yearly_var_es_95.csv")
    comp = pd.read_csv(RES / "component_es.csv")
    import json
    head = json.loads((RES / "headline.json").read_text())

    fig_growth(r)
    fig_distributions(r, full)
    fig_qq(r)
    fig_methods(full)
    fig_rolling(bt)
    fig_backtest(bt)
    fig_yearly(yr)
    fig_contribution(comp, head)
    fig_correlation(r)
    fig_drawdowns(r)


if __name__ == "__main__":
    main()
