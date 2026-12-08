"""One-day, strictly out-of-sample rolling VaR backtests.

For date t, fit on returns [t-window, t) and compare the resulting VaR with
the loss on t. Both confidence levels share the same fitted model each day.
"""

import math

import numpy as np
import pandas as pd

from .models import MonteCarloSimulation


def kupiec_test(breaches, alpha):
    """Kupiec unconditional-coverage LR statistic and chi-square(1) p-value.

    H0: the breach probability is 1-alpha. The x=0 and x=n cases use the
    continuous limit of x*log(x) so they do not produce log(0).
    """
    x = sum(bool(b) for b in breaches)
    n = len(breaches)
    if not n or not 0 < alpha < 1:
        raise ValueError("need at least one forecast and alpha in (0, 1)")
    p0 = 1 - alpha
    phat = x / n
    log_null = (n - x) * math.log1p(-p0) + x * math.log(p0)
    log_alt = (x * math.log(phat) if x else 0.0)
    log_alt += ((n - x) * math.log1p(-phat) if x < n else 0.0)
    lr = max(0.0, 2 * (log_alt - log_null))
    # For chi-square with one degree of freedom, survival(LR) = erfc(sqrt(LR/2)).
    p_value = math.erfc(math.sqrt(lr / 2))
    return {"breaches": x, "observations": n, "expected_breaches": n * p0,
            "breach_rate": phat, "expected_rate": p0, "kupiec_lr": lr,
            "kupiec_p_value": p_value, "reject_5pct": p_value < 0.05}


class Backtester:
    """Refit any project's RiskModel on a rolling trailing window.

    A t Monte Carlo model with df=None estimates degrees of freedom on the
    FIRST training window, then holds that estimate fixed while refitting its
    location and scale on subsequent windows. No future data are used.
    """

    def __init__(self, model, window=500):
        if not isinstance(window, int) or window < 2:
            raise ValueError("window must be an integer >= 2")
        self.model = model
        self.window = window

    def run(self, asset_returns, weights, alpha=(0.95, 0.99)):
        r = pd.DataFrame(asset_returns).copy()
        w = np.asarray(weights, dtype=float)
        if len(r) <= self.window or r.shape[1] != len(w) or not np.isclose(w.sum(), 1):
            raise ValueError("need more rows than window, matching weights summing to one")
        if not np.isfinite(r.to_numpy()).all() or not np.isfinite(w).all():
            raise ValueError("returns and weights must be finite")
        alphas = (float(alpha),) if np.isscalar(alpha) else tuple(map(float, alpha))
        if not alphas or any(not 0 < a < 1 for a in alphas):
            raise ValueError("confidence levels must be in (0, 1)")

        records = []
        for t in range(self.window, len(r)):
            self.model.fit(r.iloc[t - self.window:t], w)
            if (t == self.window and isinstance(self.model, MonteCarloSimulation)
                    and self.model.dist == "t" and self.model.df_input is None):
                self.model.df_input = self.model.df
            actual_loss = -float(r.iloc[t].to_numpy() @ w)
            row = {"date": r.index[t], "actual_loss": actual_loss}
            for a in alphas:
                label = f"{a:.0%}"
                forecast = float(self.model.var(a))
                row[f"VaR_{label}"] = forecast
                row[f"breach_{label}"] = bool(actual_loss > forecast)
            records.append(row)
        return pd.DataFrame.from_records(records).set_index("date")

    @staticmethod
    def summary(forecasts, alpha, method):
        label = f"{alpha:.0%}"
        out = kupiec_test(forecasts[f"breach_{label}"], alpha)
        out.update(method=method, alpha=alpha,
                   start=str(forecasts.index[0].date()),
                   end=str(forecasts.index[-1].date()),
                   mean_forecast_var=float(forecasts[f"VaR_{label}"].mean()),
                   max_actual_loss=float(forecasts["actual_loss"].max()))
        return out
