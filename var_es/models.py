"""Step 3: VaR and ES models.

Sign convention: loss L = -r_p. VaR and ES are returned as positive numbers
(fraction of portfolio value, 1-day horizon). alpha = 0.95 or 0.99.

    VaR_alpha = Q_alpha(L)
    ES_alpha  = E[L | L >= VaR_alpha]

Every model has the same interface, so the backtest can swap them freely:

    model = HistoricalSimulation().fit(asset_returns, weights)
    model.var(0.99), model.es(0.99)
"""
import numpy as np
import pandas as pd
from scipy import stats


class RiskModel:
    name = "base"

    def fit(self, asset_returns, weights):
        """asset_returns: DataFrame (days x stocks); weights: array that sums to 1."""
        raise NotImplementedError

    def var(self, alpha):
        raise NotImplementedError

    def es(self, alpha):
        raise NotImplementedError

    def summary(self, alphas=(0.95, 0.99), value=None):
        rows = []
        for a in alphas:
            row = {"method": self.name, "alpha": a, "VaR": self.var(a), "ES": self.es(a)}
            if value:
                row["VaR_$"] = row["VaR"] * value
                row["ES_$"] = row["ES"] * value
            rows.append(row)
        return pd.DataFrame(rows)


class HistoricalSimulation(RiskModel):
    """Empirical distribution of past portfolio losses. No distribution assumption."""

    name = "Historical"

    def fit(self, asset_returns, weights):
        self.asset_returns = pd.DataFrame(asset_returns)
        self.weights = np.asarray(weights, dtype=float)
        self.losses = -(self.asset_returns.to_numpy() @ self.weights)
        return self

    def var(self, alpha):
        return float(np.quantile(self.losses, alpha))

    def es(self, alpha):
        v = self.var(alpha)
        return float(self.losses[self.losses >= v].mean())

    def tail_days(self, alpha):
        """Number of days used for the ES average (about (1-alpha) * n)."""
        return int((self.losses >= self.var(alpha)).sum())

    def contributions(self, alpha):
        """How much each stock adds to portfolio ES (Euler allocation).

        contribution_i = w_i * E[-r_i | L_p >= VaR_p]; they add up to ES.
        """
        tail = self.losses >= self.var(alpha)
        c = self.weights * (-self.asset_returns.to_numpy()[tail]).mean(axis=0)
        return pd.Series(c, index=self.asset_returns.columns)


class ParametricNormal(RiskModel):
    """Portfolio return ~ N(mu_p, sigma_p^2), with sigma_p^2 = w' Sigma w."""

    name = "Normal"

    def fit(self, asset_returns, weights):
        r = pd.DataFrame(asset_returns)
        w = np.asarray(weights, dtype=float)
        self.mu = r.mean().to_numpy()
        self.cov = r.cov().to_numpy()
        self.mu_p = float(w @ self.mu)
        self.sigma_p = float(np.sqrt(w @ self.cov @ w))
        return self

    def var(self, alpha):
        z = stats.norm.ppf(alpha)
        return -self.mu_p + z * self.sigma_p

    def es(self, alpha):
        z = stats.norm.ppf(alpha)
        return -self.mu_p + self.sigma_p * stats.norm.pdf(z) / (1 - alpha)


class MonteCarloSimulation(RiskModel):
    """Step 3c - TODO (teammate).

    Keep the same interface: fit() stores what is needed, then var()/es() work
    like the other two models. Stock correlations must be kept (simulate the
    stocks jointly, not one by one). Use a fixed seed so results repeat.
    """

    name = "Monte Carlo"

    def __init__(self, n_sims=100_000, seed=42):
        self.n_sims = n_sims
        self.seed = seed

    def fit(self, asset_returns, weights):
        raise NotImplementedError("Monte Carlo is not done yet")


def compare(models, asset_returns, weights, alphas=(0.95, 0.99), value=None):
    """Fit each model on the same data and return one table.

    Rows = methods, columns = VaR 95%, VaR 99%, ES 95%, ES 99% (in $ if value is given).
    Add MonteCarloSimulation() to the list once it is done.
    """
    rows = {}
    for m in models:
        m.fit(asset_returns, weights)
        row = {}
        for kind in ["VaR", "ES"]:
            for a in alphas:
                x = getattr(m, kind.lower())(a)
                row[f"{kind} {a:.0%}"] = x * value if value else x
        rows[m.name] = row
    return pd.DataFrame(rows).T
