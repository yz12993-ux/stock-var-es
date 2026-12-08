"""Parts 1 to 3: data, returns, historical VaR/ES, parametric VaR/ES, normality check, Monte Carlo VaR/ES.

    python run.py              # use the saved CSVs in data/
    python run.py --download   # download again from Alpaca first (needs API keys)
"""
import argparse
from pathlib import Path

import pandas as pd
from scipy import stats

from var_es import (AlpacaLoader, HistoricalSimulation, MonteCarloSimulation, ParametricNormal, Portfolio,
                    compare)
from var_es.plots import Charts

TICKERS = ["JPM", "AAPL", "KO", "UNH"]
BENCHMARK = ["SPY"]  # market reference only, not in the portfolio
WEIGHTS = [0.25, 0.25, 0.25, 0.25]
START, END = "2016-01-01", "2026-12-01"
VALUE = 100_000
ALPHAS = (0.95, 0.99)
NOTE = ("Data: Alpaca (SIP), daily, adjusted for splits and dividends, 2016-01-04 to 2026-12-01. "
        "Portfolio = 25% each, rebalanced daily. 1-day horizon.")


def var_es_table(model_cls, p):
    """VaR/ES for the portfolio and for each stock on its own."""
    rows = []
    targets = [("Portfolio", p.asset_returns, p.weights)]
    targets += [(t, p.asset_returns[[t]], [1.0]) for t in p.tickers]
    for name, r, w in targets:
        m = model_cls().fit(r, w)
        for a in ALPHAS:
            rows.append({"asset": name, "alpha": a, "VaR": m.var(a), "ES": m.es(a),
                         "VaR_$": m.var(a) * VALUE, "ES_$": m.es(a) * VALUE})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true")
    args = ap.parse_args()

    # ---------------- Part 1: data, returns, historical simulation
    if args.download:
        prices = AlpacaLoader(TICKERS, START, END).download()
        AlpacaLoader(BENCHMARK, START, END, data_dir="data/benchmark").download()
    else:
        prices = AlpacaLoader.load_prices("data")
    p = Portfolio(prices[TICKERS], WEIGHTS, value=VALUE)
    print(p)

    out1 = Path("results/part1")
    out1.mkdir(parents=True, exist_ok=True)
    p.all_returns().to_csv(out1 / "daily_returns.csv", float_format="%.6f")
    p.summary_stats().to_csv(out1 / "summary_stats.csv", float_format="%.6f")
    p.correlation().to_csv(out1 / "correlation.csv", float_format="%.4f")
    hist = var_es_table(HistoricalSimulation, p)
    hist.to_csv(out1 / "historical_var_es.csv", index=False, float_format="%.6f")

    charts = Charts(p, "figures", NOTE)
    charts.growth()
    charts.correlation()
    charts.drawdowns()
    charts.yearly_es(0.95).to_csv(out1 / "yearly_historical_es95.csv", float_format="%.6f")
    charts.es_contribution(0.99).to_csv(out1 / "historical_es99_contribution.csv", float_format="%.6f")

    # ---------------- Part 2: parametric (normal) VaR/ES and normality check
    out2 = Path("results/part2")
    out2.mkdir(parents=True, exist_ok=True)
    norm = var_es_table(ParametricNormal, p)
    norm.to_csv(out2 / "parametric_var_es.csv", index=False, float_format="%.6f")

    pn = ParametricNormal().fit(p.asset_returns, p.weights)
    params = pd.DataFrame({"mean": pn.mu, "std": p.asset_returns.std().to_numpy()}, index=p.tickers)
    params.loc["Portfolio"] = [pn.mu_p, pn.sigma_p]
    params.to_csv(out2 / "normal_parameters.csv", float_format="%.8f")
    # daily mean vector and covariance matrix (inputs for Monte Carlo)
    pd.DataFrame(pn.cov, index=p.tickers, columns=p.tickers).to_csv(out2 / "covariance_daily.csv",
                                                                    float_format="%.10f")

    r = p.all_returns()
    normality = pd.DataFrame({
        "skew": r.apply(stats.skew),
        "excess_kurtosis": r.apply(stats.kurtosis),
        "jarque_bera_stat": r.apply(lambda x: stats.jarque_bera(x).statistic),
        "jarque_bera_p": r.apply(lambda x: stats.jarque_bera(x).pvalue),
    })
    normality["normal_at_5pct"] = normality["jarque_bera_p"] >= 0.05
    normality.to_csv(out2 / "normality_tests.csv", float_format="%.6g")

    charts.return_distributions()
    charts.qq_plots()
    hs = HistoricalSimulation().fit(p.asset_returns, p.weights)
    charts.portfolio_tail([hs, pn])

    # ---------------- Part 3: Monte Carlo VaR/ES (normal and Student-t)
    out3 = Path("results/part3")
    out3.mkdir(parents=True, exist_ok=True)
    mc_tables = [var_es_table(lambda d=d: MonteCarloSimulation(dist=d), p).assign(dist=d)
                 for d in ("normal", "t")]
    pd.concat(mc_tables).to_csv(out3 / "montecarlo_var_es.csv", index=False, float_format="%.6f")

    mc_n = MonteCarloSimulation(dist="normal").fit(p.asset_returns, p.weights)
    mc_t = MonteCarloSimulation(dist="t").fit(p.asset_returns, p.weights)
    t_params = pd.DataFrame(mc_t.scale, index=p.tickers, columns=p.tickers)
    t_params.insert(0, "df", mc_t.df)
    t_params.insert(1, "location", mc_t.mu)
    t_params.to_csv(out3 / "student_t_parameters.csv", float_format="%.10f")

    charts.tail_probability([mc_n, mc_t])
    charts.mc_convergence().to_csv(out3 / "convergence_99_usd.csv", index=False, float_format="%.2f")

    # comparison of all methods
    table = compare([HistoricalSimulation(), ParametricNormal(), mc_n, mc_t], p.asset_returns, p.weights, ALPHAS, VALUE)
    table.to_csv(out2 / "comparison_usd.csv", float_format="%.2f")
    charts.method_comparison(table)

    show = pd.concat([hist.assign(method="Historical"), norm.assign(method="Normal")])
    show = show[show.asset == "Portfolio"].set_index(["method", "alpha"])[["VaR", "ES", "VaR_$", "ES_$"]]
    print(show.round(4).to_string())
    print(normality.round(3).to_string())


if __name__ == "__main__":
    main()
