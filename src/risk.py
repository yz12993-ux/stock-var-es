"""Value-at-Risk and Expected Shortfall estimators and VaR backtests.

Conventions
-----------
* Inputs are simple daily returns r (0.01 = +1%).
* Loss L = -r. VaR and ES are reported as POSITIVE loss fractions of position
  value over a 1-day horizon, e.g. VaR_99 = 0.03 means "on 1% of days we expect
  to lose more than 3%".
* alpha is the confidence level (0.95 or 0.99).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------------- full-sample
def hist_var_es(r: np.ndarray, alpha: float) -> tuple[float, float]:
    """Historical simulation. VaR = alpha-quantile of losses; ES = mean loss beyond it."""
    loss = -np.asarray(r, dtype=float)
    var = np.quantile(loss, alpha)
    es = loss[loss >= var].mean()
    return float(var), float(es)


def normal_var_es(r: np.ndarray, alpha: float) -> tuple[float, float]:
    """Gaussian (variance-covariance) VaR and ES with sample mean and std."""
    mu, sd = float(np.mean(r)), float(np.std(r, ddof=1))
    z = stats.norm.ppf(alpha)
    var = -mu + sd * z
    es = -mu + sd * stats.norm.pdf(z) / (1 - alpha)
    return float(var), float(es)


def student_t_var_es(r: np.ndarray, alpha: float) -> tuple[float, float, float]:
    """Student-t fitted by maximum likelihood (location, scale, dof).

    ES of a standard t at level alpha: pdf(q) / (1-alpha) * (nu + q^2) / (nu - 1).
    Returns (VaR, ES, nu).
    """
    nu, loc, scale = stats.t.fit(np.asarray(r, dtype=float))
    q = stats.t.ppf(alpha, nu)
    var = -loc + scale * q
    es = -loc + scale * stats.t.pdf(q, nu) / (1 - alpha) * (nu + q**2) / (nu - 1)
    return float(var), float(es), float(nu)


def cornish_fisher_var(r: np.ndarray, alpha: float) -> float:
    """Modified VaR: normal quantile corrected for sample skewness and excess kurtosis."""
    mu, sd = float(np.mean(r)), float(np.std(r, ddof=1))
    s, k = float(stats.skew(r)), float(stats.kurtosis(r))  # k = excess kurtosis
    z = stats.norm.ppf(1 - alpha)  # left-tail quantile of returns
    zcf = z + (z**2 - 1) * s / 6 + (z**3 - 3 * z) * k / 24 - (2 * z**3 - 5 * z) * s**2 / 36
    return float(-(mu + sd * zcf))


def component_es(returns: pd.DataFrame, weights: np.ndarray, alpha: float) -> pd.Series:
    """Euler allocation of historical portfolio ES.

    Contribution_i = w_i * E[-r_i | portfolio loss >= portfolio VaR].
    The contributions add up exactly to the portfolio's historical ES.
    """
    rp = returns.values @ weights
    var, _ = hist_var_es(rp, alpha)
    tail = -rp >= var
    contrib = weights * (-returns.values[tail]).mean(axis=0)
    return pd.Series(contrib, index=returns.columns)


# ---------------------------------------------------------------- rolling / forecasts
def rolling_forecasts(r: pd.Series, alpha: float, window: int = 250, lam: float = 0.94) -> pd.DataFrame:
    """One-day-ahead VaR/ES forecasts using only data up to the previous close.

    Methods
    -------
    HS     historical simulation on the last `window` days
    Normal Gaussian with mean/std of the last `window` days
    EWMA   RiskMetrics: zero mean, sigma^2_t = lam*sigma^2_{t-1} + (1-lam)*r^2_{t-1}
    FHS    filtered historical simulation: last `window` returns divided by their
           EWMA sigma, re-scaled by today's EWMA sigma forecast
    """
    x = r.to_numpy(dtype=float)
    n = len(x)
    z = stats.norm.ppf(alpha)
    phi = stats.norm.pdf(z) / (1 - alpha)

    # EWMA variance forecast for day t uses returns up to t-1.
    sig2 = np.empty(n)
    sig2[0] = np.var(x[:window]) if n >= window else np.var(x)
    for t in range(1, n):
        sig2[t] = lam * sig2[t - 1] + (1 - lam) * x[t - 1] ** 2
    sig = np.sqrt(sig2)

    out = {k: np.full(n, np.nan) for k in
           ["HS_VaR", "HS_ES", "Normal_VaR", "Normal_ES", "EWMA_VaR", "EWMA_ES", "FHS_VaR", "FHS_ES"]}
    for t in range(window, n):
        w = x[t - window:t]
        out["HS_VaR"][t], out["HS_ES"][t] = hist_var_es(w, alpha)
        mu, sd = w.mean(), w.std(ddof=1)
        out["Normal_VaR"][t], out["Normal_ES"][t] = -mu + sd * z, -mu + sd * phi
        out["EWMA_VaR"][t], out["EWMA_ES"][t] = sig[t] * z, sig[t] * phi
        std_resid = w / sig[t - window:t]
        v, e = hist_var_es(std_resid, alpha)
        out["FHS_VaR"][t], out["FHS_ES"][t] = sig[t] * v, sig[t] * e
    df = pd.DataFrame(out, index=r.index)
    df["return"] = r
    return df


# ---------------------------------------------------------------- backtests
def kupiec_pof(hits: np.ndarray, alpha: float) -> tuple[float, float]:
    """Kupiec (1995) proportion-of-failures LR test. Returns (LR, p-value)."""
    hits = np.asarray(hits, dtype=bool)
    n, x = len(hits), int(hits.sum())
    p = 1 - alpha
    phat = x / n
    if x == 0:
        lr = -2 * n * np.log(1 - p)
    elif x == n:
        lr = -2 * n * np.log(p)
    else:
        lr = -2 * ((n - x) * np.log(1 - p) + x * np.log(p)
                   - (n - x) * np.log(1 - phat) - x * np.log(phat))
    return float(lr), float(1 - stats.chi2.cdf(lr, 1))


def christoffersen_ind(hits: np.ndarray) -> tuple[float, float]:
    """Christoffersen (1998) independence LR test: are breaches clustered?"""
    h = np.asarray(hits, dtype=int)
    a, b = h[:-1], h[1:]
    n00 = np.sum((a == 0) & (b == 0)); n01 = np.sum((a == 0) & (b == 1))
    n10 = np.sum((a == 1) & (b == 0)); n11 = np.sum((a == 1) & (b == 1))
    pi01 = n01 / max(n00 + n01, 1)
    pi11 = n11 / max(n10 + n11, 1)
    pi = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)

    def ll(k, p):
        return k * np.log(p) if k > 0 and p > 0 else 0.0

    l0 = ll(n00 + n10, 1 - pi) + ll(n01 + n11, pi)
    l1 = ll(n00, 1 - pi01) + ll(n01, pi01) + ll(n10, 1 - pi11) + ll(n11, pi11)
    lr = -2 * (l0 - l1)
    return float(lr), float(1 - stats.chi2.cdf(lr, 1))


def backtest(fc: pd.DataFrame, method: str, alpha: float) -> dict:
    """Breach counts, Kupiec / Christoffersen tests and an ES realism ratio.

    ES ratio = mean realised loss on breach days / mean forecast ES on those days.
    A value near 1 means the ES forecast was the right size; > 1 means losses
    beyond VaR were worse than the model expected.
    """
    d = fc.dropna(subset=[f"{method}_VaR"])
    loss = -d["return"].to_numpy()
    var = d[f"{method}_VaR"].to_numpy()
    es = d[f"{method}_ES"].to_numpy()
    hits = loss > var
    n, x = len(hits), int(hits.sum())
    lr_pof, p_pof = kupiec_pof(hits, alpha)
    lr_ind, p_ind = christoffersen_ind(hits)
    lr_cc = lr_pof + lr_ind
    return {
        "method": method,
        "alpha": alpha,
        "days": n,
        "expected_breaches": round(n * (1 - alpha), 1),
        "actual_breaches": x,
        "breach_rate": x / n,
        "kupiec_LR": lr_pof,
        "kupiec_p": p_pof,
        "christoffersen_ind_p": p_ind,
        "cond_coverage_p": float(1 - stats.chi2.cdf(lr_cc, 2)),
        "ES_ratio": float(loss[hits].mean() / es[hits].mean()) if x else np.nan,
    }
