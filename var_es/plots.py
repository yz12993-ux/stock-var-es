"""Charts for the presentation (16:9 PNG)."""
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats

from .models import HistoricalSimulation, MonteCarloSimulation, ParametricNormal

STOCK_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"]
PORT_COLOR = "#191919"
METHOD_COLOR = {"Historical": "#008a17", "Normal": "#6a4ce2", "Monte Carlo (normal)": "#ee7fac",
                "Monte Carlo (t)": "#f47230"}
INK, INK2 = "#191919", "#666666"
BLUES = LinearSegmentedColormap.from_list(
    "blues", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])
STRESS = [("2020-02-19", "2020-03-23", "COVID crash"),
          ("2022-01-03", "2022-10-12", "2022 rate hikes"),
          ("2025-04-16", "2025-05-15", "UNH guidance cut")]

plt.rcParams.update({
    "figure.figsize": (13.33, 7.5), "savefig.dpi": 200, "font.size": 14,
    "axes.titlesize": 19, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.labelcolor": INK2, "axes.edgecolor": "#bbbbbb", "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2,
    "legend.frameon": False, "legend.fontsize": 13, "lines.linewidth": 2,
    "figure.constrained_layout.use": True,
})


def _pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def _usd(x):
    return f"${x:,.0f}"


class Charts:
    """Draws every figure for parts 1-3 into `out_dir`."""

    def __init__(self, portfolio, out_dir="figures", source_note=""):
        self.p = portfolio
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.note = source_note
        self.colors = {t: STOCK_COLORS[i] for i, t in enumerate(portfolio.tickers)}
        self.colors["Portfolio"] = PORT_COLOR

    def _save(self, fig, name, note=None):
        note = self.note if note is None else note
        if note:
            fig.text(0.01, -0.01, note, fontsize=10.5, color=INK2, ha="left", va="top")
        fig.savefig(self.out / name, facecolor="white", bbox_inches="tight", pad_inches=0.25)
        plt.close(fig)
        print("saved", name)

    def _suptitle(self, fig, text):
        fig.suptitle(text, fontsize=19, fontweight="bold", x=0.01, ha="left")

    # 01
    def growth(self):
        w = self.p.cumulative()
        cols = list(w.columns)
        fig, ax = plt.subplots()
        for s, e, lab in STRESS:
            ax.axvspan(pd.Timestamp(s), pd.Timestamp(e), color="#f0f0f0", lw=0, zorder=0)
            ax.text(pd.Timestamp(s), 0.985, lab, transform=ax.get_xaxis_transform(), fontsize=11,
                    color=INK2, va="top")
        for c in cols:
            ax.plot(w.index, w[c], color=self.colors[c], lw=2.6 if c == "Portfolio" else 1.8, label=c)
        # end labels, pushed apart so they don't overlap
        ends = sorted((np.log(w[c].iloc[-1]), c) for c in cols)
        pos = []
        for y, _ in ends:
            pos.append(max(y, pos[-1] + 0.14) if pos else y)
        for (_, c), y in zip(ends, pos):
            ax.annotate(f"{c}  ${w[c].iloc[-1]:.1f}", (w.index[-1], np.exp(y)), xytext=(8, 0),
                        textcoords="offset points", va="center", fontsize=12.5)
        ax.set_yscale("log")
        ticks = [0.5, 1, 2, 4, 8, 16]
        ax.set_yticks(ticks, [f"${t:g}" for t in ticks])
        ax.set_xlim(w.index[0], w.index[-1] + pd.Timedelta(days=330))
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.set_title(f"Growth of $1 since {w.index[0]:%b %Y} (total return, log scale)", pad=14)
        ax.legend(loc="upper left", ncol=len(cols), bbox_to_anchor=(0, 0.94))
        self._save(fig, "p1_01_growth_of_1.png")

    # 02
    def return_distributions(self):
        r = self.p.all_returns()
        n = r.shape[1]
        fig, axes = plt.subplots(2, (n + 1) // 2, sharex=True)
        bins = np.linspace(-0.16, 0.16, 129)
        g = np.linspace(-0.16, 0.16, 400)
        for ax, t in zip(axes.flat, r.columns):
            x = r[t]
            hs = HistoricalSimulation().fit(r[[t]], [1.0])
            v, e = hs.var(0.99), hs.es(0.99)
            ax.hist(x.clip(-0.16, 0.16), bins=bins, density=True, color=self.colors[t], alpha=0.85, lw=0)
            ax.plot(g, stats.norm.pdf(g, x.mean(), x.std()), color=INK, lw=1.6, label="Normal fit")
            ax.axvline(-v, color=INK, lw=1.4)
            ax.axvline(-e, color=INK, lw=1.4, ls=(0, (4, 3)))
            top = ax.get_ylim()[1]
            ax.text(-v + 0.002, top * 0.82, f"VaR99\n{_pct(v)}", fontsize=11.5)
            ax.text(-e - 0.002, top * 0.55, f"ES99\n{_pct(e)}", fontsize=11.5, ha="right")
            ax.set_title(f"{t}   excess kurtosis {stats.kurtosis(x):.1f}", fontsize=15)
            ax.set_yticks([])
            ax.xaxis.set_major_formatter(lambda val, _: f"{val * 100:.0f}%")
            ax.set_xlim(-0.16, 0.12)
        for ax in list(axes.flat)[n:]:
            ax.set_visible(False)
        axes.flat[0].legend(loc="upper right")
        self._suptitle(fig, "Daily returns vs a normal curve: taller peak and fatter tails than normal")
        self._save(fig, "p2_01_return_vs_normal.png",
                   self.note + "  Solid line = historical VaR99, dashed = ES99.")

    # 03
    def qq_plots(self):
        r = self.p.all_returns()
        fig, axes = plt.subplots(1, r.shape[1], figsize=(13.33, 5.2))
        for ax, c in zip(axes, r.columns):
            x = np.sort(((r[c] - r[c].mean()) / r[c].std()).to_numpy())
            q = stats.norm.ppf((np.arange(1, len(x) + 1) - 0.5) / len(x))
            ax.plot([-4, 4], [-4, 4], color=INK2, lw=1.2)
            ax.scatter(q, x, s=10, color=self.colors[c], lw=0)
            ax.set_title(c, fontsize=15)
            ax.set_xlim(-4.2, 4.2)
            ax.set_ylim(min(-10, x.min() - 1), max(10, x.max() + 1))
            ax.set_xlabel("Normal quantile")
        axes[0].set_ylabel("Observed (standardised)")
        self._suptitle(fig, "Q-Q plots: both tails bend away from the normal line")
        self._save(fig, "p2_02_qq_plots.png",
                   "Below the grey line on the left = losses bigger than a normal distribution allows.")

    # 04
    def correlation(self):
        c = self.p.correlation()
        avg = self.p.rolling_avg_correlation(250)
        k = len(c)
        mean_corr = c.to_numpy()[np.triu_indices(k, 1)].mean()
        fig, (a1, a2) = plt.subplots(1, 2, gridspec_kw={"width_ratios": [1, 1.7]})
        a1.imshow(c.to_numpy(), cmap=BLUES, vmin=0, vmax=1)
        for i in range(k):
            for j in range(k):
                v = c.iat[i, j]
                a1.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if v > 0.6 else INK)
        a1.set_xticks(range(k), c.columns)
        a1.set_yticks(range(k), c.index)
        a1.grid(False)
        for s in a1.spines.values():
            s.set_visible(False)
        a1.set_title("Full-sample correlation", fontsize=16)
        a2.plot(avg.index, avg, color=INK)
        peak = avg.idxmax()
        a2.annotate(f"peak {avg.max():.2f} ({peak:%b %Y})", (peak, avg.max()), xytext=(25, -10),
                    textcoords="offset points", fontsize=12)
        a2.axhline(mean_corr, color=INK2, lw=1.2)
        a2.text(avg.index[0], mean_corr + 0.02, f"full-sample average {mean_corr:.2f}", fontsize=11.5,
                color=INK2)
        a2.set_title("Average pairwise correlation, rolling 250 days", fontsize=16)
        a2.set_ylim(0, max(0.8, avg.max() + 0.08))
        a2.xaxis.set_major_locator(mdates.YearLocator(2))
        a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        self._suptitle(fig, "Correlations are moderate on average but jump in a market-wide crisis")
        self._save(fig, "p1_02_correlation.png", "")

    # 05
    def drawdowns(self):
        dd = self.p.drawdowns()
        n = len(self.p.tickers)
        fig, axes = plt.subplots(2, (n + 1) // 2, sharex=True, sharey=True)
        low = dd.min().min()
        for ax, t in zip(axes.flat, self.p.tickers):
            ax.fill_between(dd.index, dd[t], 0, color=self.colors[t], alpha=0.85, lw=0, label=t)
            ax.plot(dd.index, dd["Portfolio"], color=INK, lw=1.2, label="Portfolio")
            d = dd[t].idxmin()
            ax.annotate(f"{_pct(dd[t].min(), 0)} ({d:%b %Y})", (d, dd[t].min()), xytext=(10, 4),
                        textcoords="offset points", fontsize=12)
            ax.set_title(t, fontsize=15)
            ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
            ax.set_ylim(low - 0.1, 0.03)
        for ax in list(axes.flat)[n:]:
            ax.set_visible(False)
        axes.flat[0].legend(loc="lower left")
        for ax in axes[-1]:
            ax.xaxis.set_major_locator(mdates.YearLocator(2))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        self._suptitle(fig, f"Drawdown from previous peak: portfolio worst {_pct(dd['Portfolio'].min(), 0)}, "
                            f"worst single stock {_pct(dd[self.p.tickers].min().min(), 0)}")
        self._save(fig, "p1_03_drawdowns.png")

    # 06
    def yearly_es(self, alpha=0.95):
        r = self.p.all_returns()
        m = pd.DataFrame({
            y: {c: HistoricalSimulation().fit(g[[c]], [1.0]).es(alpha) for c in r.columns}
            for y, g in r.groupby(r.index.year)
        })
        fig, ax = plt.subplots(figsize=(13.33, 5.6))
        top = m.to_numpy().max()
        im = ax.imshow(m.to_numpy(), cmap=BLUES, aspect="auto", vmin=0, vmax=top)
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                v = m.iat[i, j]
                ax.text(j, i, f"{v * 100:.1f}", ha="center", va="center", fontsize=12.5,
                        color="white" if v > top * 0.55 else INK)
        ax.set_xticks(range(m.shape[1]), m.columns)
        ax.set_yticks(range(m.shape[0]), m.index)
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
        cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01)
        cb.set_label(f"ES{int(alpha * 100)}, % per day")
        cb.ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}")
        ax.set_title(f"Historical {int(alpha * 100)}% ES by year (% per day): 2020 for everyone, 2025 for UNH",
                     pad=14)
        self._save(fig, "p1_04_yearly_hist_es.png", "Each cell uses only that calendar year's daily returns.")
        return m

    # 07
    def portfolio_tail(self, models):
        """Left tail of the portfolio's daily $ loss with each model's VaR and ES."""
        loss = -self.p.returns * self.p.value
        fig, axes = plt.subplots(1, 2, sharey=True)
        for ax, a in zip(axes, [0.95, 0.99]):
            lo = 0.005 * self.p.value
            hi = loss.max() * 1.05
            bins = np.linspace(lo, hi, 60)
            ax.hist(loss[loss > lo], bins=bins, color="#c4c4c4", lw=0, label="Actual daily losses")
            for i, m in enumerate(models):
                v, e = m.var(a) * self.p.value, m.es(a) * self.p.value
                col = METHOD_COLOR.get(m.name, INK)
                ax.axvline(v, color=col, lw=2, label=f"{m.name} VaR {_usd(v)}")
                ax.axvline(e, color=col, lw=2, ls=(0, (4, 3)), label=f"{m.name} ES {_usd(e)}")
            ax.set_xlim(lo, hi)
            ax.xaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
            ax.set_xlabel(f"Daily loss on a {_usd(self.p.value)} portfolio")
            ax.set_title(f"{int(a * 100)}% level", fontsize=16)
            ax.legend(loc="upper right", fontsize=12)
        axes[0].set_ylabel("Number of days")
        fig.suptitle("Normal vs actual portfolio losses: normal VaR is above history at 95% but below it at 99%; normal ES is below history at both",
                     fontsize=16.5, fontweight="bold", x=0.01, ha="left")
        self._save(fig, "p2_03_normal_vs_actual_tail.png",
                   self.note + "  Only days with a loss above 0.5% are shown. Solid = VaR, dashed = ES.")

    # 09
    def es_contribution(self, alpha=0.99):
        hs = HistoricalSimulation().fit(self.p.asset_returns, self.p.weights)
        contrib = hs.contributions(alpha)
        alone = pd.Series({t: w * HistoricalSimulation().fit(self.p.asset_returns[[t]], [1.0]).es(alpha)
                           for t, w in zip(self.p.tickers, self.p.weights)})
        fig, ax = plt.subplots(figsize=(13.33, 5.4))
        rows = [("Sum of stand-alone ES\n(weight x each stock)", alone),
                (f"Portfolio ES{int(alpha * 100)}\n(contributions)", contrib)]
        for y, (_, s) in enumerate(rows):
            left = 0.0
            for t in self.p.tickers:
                v = s[t]
                ax.barh(y, v, left=left, height=0.55, color=self.colors[t], edgecolor="white", lw=2,
                        label=t if y == 0 else None)
                if v > 0.0025:
                    ax.text(left + v / 2, y, f"{t}\n{_pct(v, 2)}", ha="center", va="center", fontsize=12)
                left += v
            ax.text(left + 0.0008, y, _pct(left, 2), va="center", fontsize=14, fontweight="bold")
        ax.set_yticks([0, 1], [r[0] for r in rows])
        ax.xaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
        ax.set_xlim(0, alone.sum() * 1.12)
        ax.grid(axis="y", visible=False)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=len(self.p.tickers))
        cut = 1 - contrib.sum() / alone.sum()
        big = (contrib / contrib.sum()).idxmax()
        ax.set_title(f"Diversification cuts {int(alpha * 100)}% ES by {_pct(cut, 0)}; "
                     f"{big} is the largest contributor ({_pct(contrib[big] / contrib.sum(), 0)})", pad=14)
        self._save(fig, "p1_05_hist_es_contribution.png",
                   "Contribution = weight x average stock loss on the portfolio's worst days; "
                   "they add up to portfolio ES (historical simulation).")
        return pd.DataFrame({"weighted_standalone_ES": alone, "contribution_to_ES": contrib,
                             "share": contrib / contrib.sum()})

    def tail_probability(self, models):
        """How often a loss bigger than x happens: actual days vs simulated days (log scale)."""
        fig, ax = plt.subplots()
        losses = np.sort(-self.p.returns.to_numpy()) * self.p.value
        n = len(losses)
        ax.scatter(losses, (n - np.arange(n)) / n, s=26, color=METHOD_COLOR["Historical"], lw=0, zorder=3,
                   label=f"Actual ({n:,} days)")
        hi = losses.max() * 1.05
        x = np.linspace(500, hi, 300)
        for m in models:
            sim = np.sort(m.losses) * self.p.value
            count = len(sim) - np.searchsorted(sim, x)
            keep = count >= 30  # too few simulated days beyond this point
            lab = m.name + (f", df = {m.df:.1f}" if np.isfinite(m.df) else "")
            ax.plot(x[keep], count[keep] / len(sim), color=METHOD_COLOR[m.name], lw=2.6, label=lab)
        for a in (0.95, 0.99):
            ax.axhline(1 - a, color=INK2, lw=1, ls=(0, (4, 3)))
            ax.text(hi, (1 - a) * 1.06, f"{a:.0%} VaR level", ha="right", va="bottom", fontsize=12, color=INK2)
        ax.set_yscale("log")
        ax.set_xlim(500, hi)
        ax.set_ylim(1e-4, 0.4)
        ticks = [0.1, 0.01, 0.001, 0.0001]
        ax.set_yticks(ticks, [f"{t:.2%}" if t < 0.001 else f"{t:.1%}" for t in ticks])
        ax.xaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
        ax.set_xlabel(f"Daily loss on a {_usd(self.p.value)} portfolio")
        ax.set_ylabel("Share of days with a bigger loss (log scale)")
        ax.legend(loc="upper right")
        ax.set_title("Large losses: the t simulation stays much closer to actual days than the normal one", pad=14)
        self._save(fig, "p3_01_tail_probability.png")

    def mc_convergence(self, alpha=0.99, sizes=(1_000, 3_000, 10_000, 30_000, 100_000), n_seeds=30):
        """Repeat the t simulation with different seeds and show how much VaR and ES move."""
        r, w = self.p.asset_returns, self.p.weights
        rows = []
        for size in sizes:
            for s in range(n_seeds):
                m = MonteCarloSimulation(size, seed=s, dist="t").fit(r, w)
                rows.append({"n_sims": size, "seed": s, "VaR": m.var(alpha) * self.p.value,
                             "ES": m.es(alpha) * self.p.value})
        d = pd.DataFrame(rows)
        fig, axes = plt.subplots(1, 2, sharey=True)
        for ax, kind in zip(axes, ["VaR", "ES"]):
            g = d.groupby("n_sims")[kind]
            for i, size in enumerate(sizes):
                v = d.loc[d.n_sims == size, kind]
                ax.scatter(np.full(len(v), i), v, s=34, alpha=0.5, lw=0, color=METHOD_COLOR["Monte Carlo (t)"])
                ax.text(i, v.max() + 110, f"\u00b1{_usd(g.std()[size])}", ha="center", fontsize=12)
            ax.plot(range(len(sizes)), g.mean().to_numpy(), color=INK, lw=1.6, label=f"Average of {n_seeds} runs")
            ax.set_xticks(range(len(sizes)), [f"{s:,}" for s in sizes])
            ax.set_xlabel("Simulated days per run")
            ax.set_title(f"{kind} {alpha:.0%}", fontsize=16)
            ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
            ax.grid(axis="x", visible=False)
        axes[0].set_ylabel(f"1-day loss on {_usd(self.p.value)}")
        axes[0].legend(loc="upper right")
        self._suptitle(fig, "Monte Carlo (t) results settle down as the number of simulations grows")
        self._save(fig, "p3_02_mc_convergence.png",
                   f"Each dot = one run with a different random seed. \u00b1 = standard deviation of the {n_seeds} runs.")
        return d

    def method_comparison(self, table):
        """table = models.compare(..., value=...) -> grouped bars, one colour per method."""
        cols = list(table.columns)
        x = np.arange(len(cols))
        bw = 0.8 / len(table)
        fig, ax = plt.subplots()
        top = table.to_numpy().max()
        for i, (name, row) in enumerate(table.iterrows()):
            xs = x + (i - (len(table) - 1) / 2) * bw
            ax.bar(xs, row.to_numpy(), bw * 0.9, color=METHOD_COLOR.get(name, INK), label=name)
            for xi, v in zip(xs, row.to_numpy()):
                ax.text(xi, v + top * 0.01, _usd(v), ha="center", va="bottom", fontsize=12)
        ax.set_xticks(x, cols)
        ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
        ax.set_ylabel(f"1-day loss on {_usd(self.p.value)}")
        ax.grid(axis="x", visible=False)
        ax.legend(loc="upper left")
        ax.set_title("Portfolio VaR and ES by method (1 day)", pad=14)
        self._save(fig, "p2_04_method_comparison.png")
