"""Step 2: stock and portfolio returns, plus basic stock analysis."""
import numpy as np
import pandas as pd
from scipy import stats


class Portfolio:
    """Fixed-weight portfolio built from adjusted close prices.

    Weights are held constant every day, i.e. the portfolio is rebalanced daily:
        r_p,t = sum_i w_i * r_i,t
    """

    def __init__(self, prices, weights=None, value=100_000):
        self.prices = prices.sort_index()
        self.tickers = list(prices.columns)
        n = len(self.tickers)
        w = np.full(n, 1 / n) if weights is None else np.asarray(weights, dtype=float)
        if len(w) != n or not np.isclose(w.sum(), 1):
            raise ValueError("weights must match the tickers and sum to 1")
        self.weights = w
        self.value = value  # dollar value, used to turn % losses into $

    # ---- returns
    @property
    def asset_returns(self):
        """Simple daily returns r_t = P_t / P_{t-1} - 1."""
        return self.prices.pct_change().dropna()

    @property
    def returns(self):
        """Daily portfolio returns."""
        r = self.asset_returns
        return pd.Series(r.to_numpy() @ self.weights, index=r.index, name="Portfolio")

    def all_returns(self):
        """Stock returns plus a 'Portfolio' column."""
        r = self.asset_returns.copy()
        r["Portfolio"] = self.returns
        return r

    def cumulative(self):
        """Growth of $1 for each stock and the portfolio."""
        return (1 + self.all_returns()).cumprod()

    def drawdowns(self):
        w = self.cumulative()
        return w / w.cummax() - 1

    # ---- stock analysis
    def summary_stats(self):
        r = self.all_returns()
        dd = self.drawdowns()
        years = len(r) / 252
        out = pd.DataFrame({
            "ann_return": (1 + r).prod() ** (1 / years) - 1,
            "ann_vol": r.std() * np.sqrt(252),
            "skew": r.apply(stats.skew),
            "excess_kurtosis": r.apply(stats.kurtosis),
            "worst_day": r.min(),
            "worst_day_date": r.idxmin().dt.date,
            "best_day": r.max(),
            "max_drawdown": dd.min(),
            "jarque_bera_p": r.apply(lambda x: stats.jarque_bera(x).pvalue),
        })
        out.index.name = "asset"
        return out

    def correlation(self):
        return self.asset_returns.corr()

    def rolling_avg_correlation(self, window=250):
        """Average of the pairwise correlations over a rolling window."""
        r = self.asset_returns
        k = r.shape[1]
        rc = r.rolling(window).corr().dropna()
        avg = rc.groupby(level=0).apply(lambda m: (m.to_numpy().sum() - k) / (k * k - k))
        return avg.rename("avg_pairwise_corr")

    def __repr__(self):
        w = ", ".join(f"{t} {x:.0%}" for t, x in zip(self.tickers, self.weights))
        return f"Portfolio({w}; ${self.value:,.0f}; {len(self.prices)} days)"
