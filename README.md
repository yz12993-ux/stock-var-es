# Part 4: Rolling VaR backtest

Run from the repository root with `python run_backtest.py`. The portfolio is
JPM/AAPL/KO/UNH, 25% each, with a one-day horizon and a $100,000 reference value.
Each forecast uses the preceding 500 trading-day returns only. Testing runs from
2017-12-28 through 2026-12-01 (2,243 days); a breach is actual loss > forecast VaR.
Monte Carlo uses a multivariate Student-t distribution, 10,000 draws and seed 42
per forecast. Its degrees of freedom are fitted on the first training window
and then held fixed; location and scale are refitted each day.

| Method | Level | Breaches | Expected | Breach rate | Kupiec LR | p-value | Reject at 5%? |
|---|---:|---:|---:|---:|---:|---:|---|
| Historical | 95% | 135 | 112.15 | 6.02% | 4.614 | 0.0317 | Yes |
| Historical | 99% | 38 | 22.43 | 1.69% | 9.036 | 0.00265 | Yes |
| Parametric normal | 95% | 122 | 112.15 | 5.44% | 0.886 | 0.346 | No |
| Parametric normal | 99% | 63 | 22.43 | 2.81% | 49.730 | 1.76e-12 | Yes |
| Monte Carlo Student-t | 95% | 145 | 112.15 | 6.46% | 9.309 | 0.00228 | Yes |
| Monte Carlo Student-t | 99% | 38 | 22.43 | 1.69% | 9.036 | 0.00265 | Yes |

The 99% normal model has 63 breaches against 22.43 expected, indicating a
substantial underestimate of extreme-loss frequency in this sample. At 95%,
only the normal model does not reject the intended unconditional coverage.
Historical and Student-t Monte Carlo produce the same 99% breach count here,
though their daily forecasts and full-sample VaR/ES values differ. A Kupiec
test measures the total breach frequency, not whether breaches cluster in time.
Failure to reject does not prove a model is correct.

Files:

- `*_daily.csv`: daily actual loss, VaR forecasts, and breach flags, in fractions
  of portfolio value.
- `kupiec_summary.csv`: sample dates, counts, rates, LR statistics and p-values.
- `model_comparison.csv`: backtest fields plus *separately labelled* full-sample
  VaR/ES values in dollars from the team's existing comparison table. Do not
  interpret those full-sample values as out-of-sample forecasts.
