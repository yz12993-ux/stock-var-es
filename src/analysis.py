"""Compute VaR / ES tables and backtests from data/prices_adjusted_close.csv.

Outputs go to results/. Run after fetch_data.py:
    python src/analysis.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import risk

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
TICKERS = ["JPM", "AAPL", "KO", "UNH"]
WEIGHTS = np.full(len(TICKERS), 1 / len(TICKERS))  # equal weight, rebalanced daily
ALPHAS = [0.95, 0.99]
WINDOW = 250  # ~1 trading year
NOTIONAL = 1_000_000  # for dollar figures


def load_returns() -> pd.DataFrame:
    px = pd.read_csv(ROOT / "data" / "prices_adjusted_close.csv", index_col=0, parse_dates=True)[TICKERS]
    r = px.pct_change().dropna()
    r["Portfolio"] = r[TICKERS].to_numpy() @ WEIGHTS
    return r


def max_drawdown(r: pd.Series) -> float:
    wealth = (1 + r).cumprod()
    return float((wealth / wealth.cummax() - 1).min())


def summary_stats(r: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in r.columns:
        x = r[c]
        years = len(x) / 252
        rows.append({
            "asset": c,
            "ann_return": (1 + x).prod() ** (1 / years) - 1,
            "ann_vol": x.std() * np.sqrt(252),
            "skew": stats.skew(x),
            "excess_kurtosis": stats.kurtosis(x),
            "worst_day": x.min(),
            "worst_day_date": x.idxmin().date(),
            "best_day": x.max(),
            "max_drawdown": max_drawdown(x),
            "jarque_bera_p": stats.jarque_bera(x).pvalue,
        })
    return pd.DataFrame(rows).set_index("asset")


def full_sample_var_es(r: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in r.columns:
        x = r[c].to_numpy()
        for a in ALPHAS:
            hv, he = risk.hist_var_es(x, a)
            nv, ne = risk.normal_var_es(x, a)
            tv, te, nu = risk.student_t_var_es(x, a)
            rows.append({
                "asset": c, "alpha": a,
                "HS_VaR": hv, "HS_ES": he,
                "Normal_VaR": nv, "Normal_ES": ne,
                "t_VaR": tv, "t_ES": te, "t_dof": nu,
                "CornishFisher_VaR": risk.cornish_fisher_var(x, a),
                "HS_VaR_usd_per_1m": hv * NOTIONAL,
                "HS_ES_usd_per_1m": he * NOTIONAL,
                "ES_over_VaR_HS": he / hv,
                "Normal_ES_understatement": 1 - ne / he,
            })
    return pd.DataFrame(rows)


def yearly_var_es(r: pd.DataFrame, alpha: float = 0.95) -> pd.DataFrame:
    rows = []
    for year, g in r.groupby(r.index.year):
        for c in r.columns:
            v, e = risk.hist_var_es(g[c].to_numpy(), alpha)
            rows.append({"year": year, "asset": c, "days": len(g), "VaR": v, "ES": e})
    return pd.DataFrame(rows)


def main() -> None:
    RES.mkdir(exist_ok=True)
    r = load_returns()
    r.to_csv(RES / "daily_returns.csv")

    summary_stats(r).to_csv(RES / "summary_stats.csv", float_format="%.6f")
    full = full_sample_var_es(r)
    full.to_csv(RES / "var_es_full_sample.csv", index=False, float_format="%.6f")
    yearly_var_es(r).to_csv(RES / "yearly_var_es_95.csv", index=False, float_format="%.6f")

    # Risk decomposition of the equal-weight portfolio.
    comp = []
    for a in ALPHAS:
        c = risk.component_es(r[TICKERS], WEIGHTS, a)
        standalone = np.array([risk.hist_var_es(r[t].to_numpy(), a)[1] for t in TICKERS])
        for t, v, s, w in zip(TICKERS, c, standalone, WEIGHTS):
            comp.append({"alpha": a, "asset": t, "weight": w, "component_ES": v,
                         "share_of_portfolio_ES": v / c.sum(), "weighted_standalone_ES": w * s})
    comp = pd.DataFrame(comp)
    comp.to_csv(RES / "component_es.csv", index=False, float_format="%.6f")

    # Correlations: full sample, plus the rolling 1-year average pairwise correlation.
    r[TICKERS].corr().to_csv(RES / "correlation_all_days.csv", float_format="%.4f")
    rc = r[TICKERS].rolling(WINDOW).corr().dropna()
    k = len(TICKERS)
    avg = rc.groupby(level=0).apply(lambda m: (m.to_numpy().sum() - k) / (k * k - k))
    avg.rename("avg_pairwise_corr").to_csv(RES / "rolling_avg_correlation_250d.csv", float_format="%.4f")

    # Worst portfolio days.
    worst = r.nsmallest(10, "Portfolio")
    worst.to_csv(RES / "worst_10_portfolio_days.csv", float_format="%.4f")

    # Rolling one-day-ahead forecasts and backtests.
    bt = []
    for a in ALPHAS:
        for c in r.columns:
            fc = risk.rolling_forecasts(r[c], a, WINDOW)
            if c == "Portfolio":
                fc.to_csv(RES / f"rolling_forecasts_portfolio_{int(a*100)}.csv", float_format="%.6f")
            for m in ["HS", "Normal", "EWMA", "FHS"]:
                bt.append({"asset": c, **risk.backtest(fc, m, a)})
    bt = pd.DataFrame(bt)
    bt.to_csv(RES / "backtest.csv", index=False, float_format="%.4f")

    p = full[full.asset == "Portfolio"].set_index("alpha")
    headline = {
        "sample": f"{r.index.min().date()} to {r.index.max().date()} ({len(r)} daily returns)",
        "portfolio": "equal weight 25% JPM/AAPL/KO/UNH, rebalanced daily",
        "portfolio_HS_VaR_99": p.loc[0.99, "HS_VaR"],
        "portfolio_HS_ES_99": p.loc[0.99, "HS_ES"],
        "portfolio_HS_VaR_95": p.loc[0.95, "HS_VaR"],
        "portfolio_HS_ES_95": p.loc[0.95, "HS_ES"],
        "diversification_benefit_ES_99": 1 - comp[comp.alpha == 0.99].component_ES.sum()
        / comp[comp.alpha == 0.99].weighted_standalone_ES.sum(),
    }
    (RES / "headline.json").write_text(json.dumps(headline, indent=2, default=float))
    print(json.dumps(headline, indent=2, default=float))
    pd.set_option("display.width", 200)
    print(full.round(4).to_string())
    print(bt[bt.asset == "Portfolio"].round(3).to_string())


if __name__ == "__main__":
    main()
