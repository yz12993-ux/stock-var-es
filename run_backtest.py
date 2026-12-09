"""Run part 4 from the repository root: python run_backtest.py.

Writes daily forecasts and the Kupiec/comparison tables to results/part4/.
The full-sample VaR/ES columns describe a separate in-sample comparison;
Kupiec statistics evaluate the rolling out-of-sample forecasts only.
"""
import argparse
from pathlib import Path

import pandas as pd

from var_es import (AlpacaLoader, Backtester, HistoricalSimulation,
                    MonteCarloSimulation, ParametricNormal, Portfolio)

TICKERS = ["JPM", "AAPL", "KO", "UNH"]
WEIGHTS = [0.25] * 4
ALPHAS = (0.95, 0.99)
VALUE = 100_000


def main():
    parser = argparse.ArgumentParser(description="Rolling one-day VaR backtests")
    parser.add_argument("--window", type=int, default=500, help="trailing trading days")
    parser.add_argument("--sims", type=int, default=10_000, help="MC draws per rolling forecast")
    parser.add_argument("--mc-dist", choices=("t", "normal"), default="t")
    args = parser.parse_args()
    if args.sims < 1000:
        parser.error("--sims must be at least 1000")

    prices = AlpacaLoader.load_prices("data")
    portfolio = Portfolio(prices[TICKERS], WEIGHTS, value=VALUE)
    models = [HistoricalSimulation(), ParametricNormal(),
              MonteCarloSimulation(dist=args.mc_dist, n_sims=args.sims, seed=42)]
    output = Path("results/part4")
    output.mkdir(parents=True, exist_ok=True)
    summaries = []

    for model in models:
        name = model.name
        slug = {"Historical": "historical", "Normal": "parametric_normal",
                "Monte Carlo (t)": "monte_carlo_t",
                "Monte Carlo (normal)": "monte_carlo_normal"}[name]
        print(f"Backtesting {name} ...", flush=True)
        forecasts = Backtester(model, window=args.window).run(
            portfolio.asset_returns, portfolio.weights, ALPHAS)
        forecasts.to_csv(output / f"{slug}_daily.csv", float_format="%.8f")
        for a in ALPHAS:
            summaries.append(Backtester.summary(forecasts, a, name))

    summary = pd.DataFrame(summaries)
    summary.to_csv(output / "kupiec_summary.csv", index=False, float_format="%.10g")

    # The team's existing 100,000-draw table is an in-sample comparison.
    # If using a different MC distribution, calculate the matching table.
    source = Path("results/part2/comparison_usd.csv")
    if args.mc_dist == "t" and source.exists():
        comparison = pd.read_csv(source, index_col=0)
    else:
        from var_es import compare
        comparison = compare(models, portfolio.asset_returns, portfolio.weights,
                             ALPHAS, VALUE)
    rows = []
    for item in summaries:
        row = dict(item)
        method, a = item["method"], item["alpha"]
        if method in comparison.index:
            row["full_sample_VaR_$"] = comparison.loc[method, f"VaR {a:.0%}"]
            row["full_sample_ES_$"] = comparison.loc[method, f"ES {a:.0%}"]
        rows.append(row)
    pd.DataFrame(rows).to_csv(output / "model_comparison.csv", index=False,
                              float_format="%.10g")
    print(summary[["method", "alpha", "observations", "breaches",
                   "expected_breaches", "breach_rate", "kupiec_lr",
                   "kupiec_p_value", "reject_5pct"]].to_string(index=False))
    print("\nSaved daily forecasts, Kupiec summary, and model comparison in results/part4/.")


if __name__ == "__main__":
    main()
