# VaR and Expected Shortfall: JPM, AAPL, KO, UNH (2016 – 2026)

One-day Value-at-Risk (VaR) and Expected Shortfall (ES) for four large US stocks and an
equal-weight portfolio, using daily data from Alpaca (4 Jan 2016 – 1 Dec 2026, 2,744 trading
days). Includes full-sample estimates with three methods, a rolling out-of-sample backtest,
ES risk decomposition, and ten 16:9 figures for slides.

| Ticker | Company | Sector |
|---|---|---|
| JPM | JPMorgan Chase | Financials |
| AAPL | Apple | Technology |
| KO | Coca-Cola | Consumer staples |
| UNH | UnitedHealth Group | Health care |

The four come from four different sectors. None had a spin-off, ticker change or reverse
split in the window, so split-and-dividend adjusted prices are reliable. (JNJ was
considered and dropped because of the 2023 Kenvue spin-off.)

## Key findings

1. **Returns are fat-tailed.** Excess kurtosis ranges from 6.7 (AAPL) to 22.3 (UNH); a fitted
   Student-t has about 3 degrees of freedom. Jarque-Bera rejects normality for every series.
2. **The normal model gets the tail wrong in both directions.** At 95% it *overstates* VaR
   (the middle of the distribution is narrower than normal); at 99% it *understates* ES by
   29–43% compared with historical simulation.
3. **ES is about 1.4–1.8× VaR.** VaR tells you where the bad 1% begins; ES tells you how bad
   that 1% is on average. For UNH, 99% ES (8.7%) is 1.7× its 99% VaR (5.2%).
4. **Diversification cuts portfolio 99% ES by 26%** (4.97% vs 6.68% for the weighted sum of
   stand-alone ES). UNH contributes the most to portfolio ES (35%) despite a 25% weight.
5. **Correlations are not constant.** The average pairwise correlation is 0.34, peaked at 0.69 in
   April 2020, and has been near 0.1 in 2025–26.
6. **Backtest: only volatility-adaptive models survive at 99%.** Over 2,493 out-of-sample days a
   250-day historical window breached its 99% VaR 48 times (25 expected) and its breaches were
   clustered. Filtered historical simulation (EWMA-scaled) breached 33 times and passes both
   the Kupiec and Christoffersen tests at 5%.

## Results

Daily returns, adjusted for splits and dividends. Portfolio = 25% in each stock, rebalanced daily.

| Asset | Ann. return | Ann. vol | Excess kurtosis | Worst day | Max drawdown |
|---|---|---|---|---|---|
| JPM | 19.2% | 27.2% | 13.4 | -15.0% (2020-03-16) | -44% |
| AAPL | 28.1% | 28.8% | 6.7 | -12.9% (2020-03-16) | -39% |
| KO | 11.0% | 18.2% | 8.8 | -9.7% (2020-03-12) | -37% |
| UNH | 12.5% | 29.8% | 22.3 | -22.4% (2025-04-17) | -61% |
| Portfolio | 19.6% | 18.6% | 16.2 | -12.9% (2020-03-16) | -36% |

**Full-sample 1-day VaR and ES** (loss as % of position value; last column = historical ES for a
$1,000,000 position)

| Asset | Level | Hist VaR | Hist ES | Normal VaR | Normal ES | Student-t VaR | Student-t ES | Hist ES per $1M |
|---|---|---|---|---|---|---|---|---|
| JPM | 95% | 2.51% | 3.89% | 2.74% | 3.45% | 2.35% | 3.92% | $38,865 |
| JPM | 99% | 4.46% | 6.46% | 3.90% | 4.49% | 4.61% | 7.15% | $64,605 |
| AAPL | 95% | 2.69% | 4.14% | 2.87% | 3.63% | 2.57% | 4.24% | $41,437 |
| AAPL | 99% | 4.83% | 6.67% | 4.10% | 4.72% | 5.00% | 7.63% | $66,655 |
| KO | 95% | 1.57% | 2.66% | 1.83% | 2.31% | 1.60% | 2.62% | $26,551 |
| KO | 99% | 3.17% | 4.91% | 2.61% | 3.00% | 3.08% | 4.67% | $49,081 |
| UNH | 95% | 2.38% | 4.33% | 3.03% | 3.81% | 2.45% | 4.22% | $43,265 |
| UNH | 99% | 5.18% | 8.71% | 4.31% | 4.95% | 4.95% | 7.96% | $87,058 |
| Portfolio | 95% | 1.61% | 2.73% | 1.85% | 2.34% | 1.53% | 2.62% | $27,255 |
| Portfolio | 99% | 3.11% | 4.97% | 2.64% | 3.04% | 3.08% | 4.86% | $49,701 |

**Rolling backtest of the portfolio** (one-day-ahead forecasts, Jan 2017 – Dec 2026, 2,493 days)

| Method | Level | Expected breaches | Actual | Kupiec p | Christoffersen p | ES ratio |
|---|---|---|---|---|---|---|
| Historical 250d | 95% | 125 | 147 | 0.045 | 0.000 | 1.08 |
| Normal 250d | 95% | 125 | 131 | 0.563 | 0.000 | 1.34 |
| EWMA (λ = 0.94) | 95% | 125 | 120 | 0.667 | 0.190 | 1.19 |
| Filtered historical | 95% | 125 | 142 | 0.118 | 0.301 | 0.98 |
| Historical 250d | 99% | 25 | 48 | 0.000 | 0.000 | 1.11 |
| Normal 250d | 99% | 25 | 64 | 0.000 | 0.000 | 1.32 |
| EWMA (λ = 0.94) | 99% | 25 | 52 | 0.000 | 0.026 | 1.13 |
| Filtered historical | 99% | 25 | 33 | 0.122 | 0.078 | 1.02 |

- *Kupiec p*: is the number of breaches consistent with the VaR level? (p < 0.05 = reject)
- *Christoffersen p*: are breaches independent, or do they cluster? (p < 0.05 = clustered)
- *ES ratio*: average realised loss on breach days ÷ average forecast ES on those days. Near 1
  means the ES forecast was the right size; above 1 means the tail was worse than forecast.

Per-stock backtests are in `results/backtest.csv`.

## Figures

| File | What it shows |
|---|---|
| `01_growth_of_1.png` | Growth of $1, log scale, with stress periods shaded |
| `02_return_distributions.png` | Return histograms vs a normal fit, with VaR99 and ES99 marked |
| `03_qq_plots.png` | Q-Q plots against the normal distribution (fat tails) |
| `04_var_es_by_method.png` | 99% VaR and ES: normal vs Student-t vs historical |
| `05_rolling_var_backtest.png` | Rolling 99% VaR (historical vs filtered historical) and breaches |
| `06_backtest_breaches.png` | Breach counts vs expected for four models, with Kupiec p-values |
| `07_yearly_es_heatmap.png` | 95% ES by calendar year (2020 for everyone, 2025 for UNH) |
| `08_es_contribution.png` | Euler ES contributions and the diversification benefit |
| `09_correlation.png` | Correlation matrix and rolling average correlation |
| `10_drawdowns.png` | Drawdown from previous peak, each stock vs the portfolio |

## Methods

Returns are simple daily returns `r`; loss `L = -r`. VaR and ES are positive numbers
(fraction of position value), 1-day horizon, at α = 95% and 99%.

| Method | VaR | ES |
|---|---|---|
| Historical simulation | α-quantile of observed losses | mean of losses ≥ VaR |
| Normal | −μ + σ·z_α | −μ + σ·φ(z_α)/(1−α) |
| Student-t (MLE fit) | −m + s·t_ν⁻¹(α) | −m + s·f_ν(q)/(1−α)·(ν+q²)/(ν−1) |
| Cornish-Fisher (CSV only) | normal quantile corrected for skew and kurtosis | — |

Cornish-Fisher VaR is in `results/var_es_full_sample.csv` but left out of the figures: with
kurtosis above about 10 the expansion is no longer reliable (it gives UNH a 99% VaR of 14.7%).

**Rolling forecasts** use only data up to the previous close:
- Historical 250d and Normal 250d: the last 250 returns.
- EWMA: RiskMetrics variance σ²ₜ = λσ²ₜ₋₁ + (1−λ)r²ₜ₋₁ with λ = 0.94, zero mean, normal quantile.
- Filtered historical simulation (FHS): the last 250 returns divided by their EWMA volatility,
  then rescaled by today's EWMA volatility forecast.

**ES contributions** (Euler allocation, historical): contributionᵢ = wᵢ · E[−rᵢ | L_p ≥ VaR_p].
The contributions add up exactly to portfolio ES.

## Data

- Source: Alpaca Market Data API v2 through the `alpaca-py` SDK, SIP feed, daily bars.
- `data/raw/<TICKER>_raw.csv`: as-traded OHLCV.
- `data/raw/<TICKER>_adjusted.csv`: Alpaca `adjustment=all` (splits and dividends). Returns use these.
- `data/prices_adjusted_close.csv`: adjusted closes for the four tickers.
- `data/corporate_actions.csv`: dividends, the AAPL 4-for-1 split (2020-08-31) and two UNH
  acquisitions (Change Healthcare, Amedisys; UNH was the buyer, so its prices are unaffected).
- `data/metadata.json`: date range, row counts, download time.

Checks done:
- No missing values.
- On the AAPL split day, raw prices show −74% and adjusted prices show a normal return.
- Every daily move above 15% appears in both raw and adjusted prices, so these are real price
  moves rather than adjustment errors: JPM in March 2020, AAPL on 9 Apr 2025, and UNH on
  16 Mar 2020, 17 Apr 2025, 13 May 2025 and 27 Jan 2026.

Market data is subject to Alpaca's terms of use. It is included here for coursework only.

## Reproduce

```bash
pip install -r requirements.txt
export APCA_API_KEY_ID=...        # your Alpaca key
export APCA_API_SECRET_KEY=...
python src/fetch_data.py          # download -> data/
python src/analysis.py            # VaR/ES tables and backtests -> results/
python src/plots.py               # figures -> figures/
```

`analysis.py` and `plots.py` only need the CSVs in `data/`, so they run without an Alpaca key.

## Layout

```
src/fetch_data.py   download and save the data
src/risk.py         VaR/ES estimators, rolling forecasts, Kupiec and Christoffersen tests
src/analysis.py     builds every table in results/
src/plots.py        builds every figure in figures/
data/               raw and adjusted prices
results/            CSV tables and headline.json
figures/            PNG figures (16:9, 200 dpi)
```

---

## 中文摘要

**数据**：用 Alpaca（`alpaca-py`）下载 JPM、AAPL、KO、UNH 的日线数据，区间 2016-01-04 至
2026-12-01，共 2,744 个交易日。价格经拆股和分红调整。组合为四只股票各 25%，每日再平衡。

**方法**：
- 1 日 VaR 和 ES，置信水平 95% 和 99%
- 全样本用三种方法：历史模拟、正态、Student-t
- 滚动 250 天做样本外回测，比较四个模型：历史模拟、正态、EWMA、过滤历史模拟（FHS）
- 用 Kupiec 和 Christoffersen 检验回测结果
- 用 Euler 分解算出每只股票对组合 ES 的贡献

**主要结论**：
1. 收益率是厚尾分布：超额峰度在 6.7 到 22.3 之间，拟合出的 t 分布自由度约为 3。
2. 正态模型在 95% 时高估 VaR，在 99% 时低估 ES，低估幅度为 29%–43%。
3. ES 约为 VaR 的 1.4–1.8 倍。
4. 分散化让组合的 99% ES 下降了 26%。UNH 权重是 25%，但对组合 ES 的贡献最大（35%）。
5. 相关性会变：平均为 0.34，2020 年 4 月升到 0.69，2025–26 年在 0.1 左右。
6. 99% 回测中，固定窗口的历史模拟突破 48 次（预期 25 次），而且突破集中出现。只有 FHS 在两个置信水平下都通过检验。
