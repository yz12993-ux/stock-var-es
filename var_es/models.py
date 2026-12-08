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
from scipy import optimize, stats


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


def fit_multivariate_t(x, df=None):
    """Maximum-likelihood fit of a multivariate Student-t. Returns (mu, scale, df).

    For a fixed df, mu and the scale matrix come from the EM fixed point, which gives
    extreme days a smaller weight. If df is None, it is the value with the highest likelihood.
    Note: scale is not the covariance. cov = scale * df / (df - 2), for df > 2.
    """
    x = np.asarray(x, dtype=float)
    n, k = x.shape

    def em(nu):
        mu, scale = x.mean(axis=0), np.cov(x, rowvar=False).reshape(k, k)
        for _ in range(500):
            d = x - mu
            u = (nu + k) / (nu + np.sum(d @ np.linalg.inv(scale) * d, axis=1))
            mu_new = u @ x / u.sum()
            d = x - mu_new
            scale_new = (u[:, None] * d).T @ d / n
            done = np.abs(scale_new - scale).max() < 1e-7 * np.abs(scale).max()
            mu, scale = mu_new, scale_new
            if done:
                break
        return mu, scale

    if df is None:
        def neg_loglik(nu):
            mu, scale = em(nu)
            return -stats.multivariate_t.logpdf(x, mu, scale, df=nu).sum()
        df = float(optimize.minimize_scalar(neg_loglik, bounds=(2.1, 50), method="bounded",
                                            options={"xatol": 0.01}).x)
    return (*em(df), df)


class MonteCarloSimulation(RiskModel):
    """Simulate the stocks jointly, then read VaR and ES from the simulated portfolio losses.

    dist="t"       multivariate Student-t (fat tails), fitted by maximum likelihood
    dist="normal"  multivariate normal; gives about the same answer as ParametricNormal

    Both start from correlated normal shocks: Y = Z C', with C C' = Sigma (Cholesky).
      normal:  r = mu + Y
      t:       r = mu + Y * sqrt(df / W), W ~ chi2(df). All stocks share the same W on a
               simulated day, so a large shock hits them together.
    The seed is fixed, so results repeat.
    """

    def __init__(self, n_sims=100_000, seed=42, dist="t", df=None):
        if dist not in ("t", "normal"):
            raise ValueError("dist must be 't' or 'normal'")
        self.n_sims = n_sims
        self.seed = seed
        self.dist = dist
        self.df_input = df  # None = estimate it from the data
        self.name = f"Monte Carlo ({dist})"

    def fit(self, asset_returns, weights):
        r = pd.DataFrame(asset_returns)
        w = np.asarray(weights, dtype=float)
        if self.dist == "t":
            self.mu, self.scale, self.df = fit_multivariate_t(r, self.df_input)
        else:
            self.mu, self.scale, self.df = r.mean().to_numpy(), r.cov().to_numpy(), np.inf

        rng = np.random.default_rng(self.seed)
        z = rng.standard_normal((self.n_sims, r.shape[1]))
        y = z @ np.linalg.cholesky(self.scale).T
        if self.dist == "t":
            y *= np.sqrt(self.df / rng.chisquare(self.df, self.n_sims))[:, None]
        self.losses = -((self.mu + y) @ w)
        return self

    def var(self, alpha):
        return float(np.quantile(self.losses, alpha))

    def es(self, alpha):
        return float(self.losses[self.losses >= self.var(alpha)].mean())


def compare(models, asset_returns, weights, alphas=(0.95, 0.99), value=None):
    """Fit each model on the same data and return one table.

    Rows = methods, columns = VaR 95%, VaR 99%, ES 95%, ES 99% (in $ if value is given).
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
