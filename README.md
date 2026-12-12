# VaR and Expected Shortfall: JPM, AAPL, KO, UNH

[English](#english) | [中文](#中文)

---

## English

Group project: estimate the 1-day Value-at-Risk (VaR) and Expected Shortfall (ES) of a
4-stock portfolio with three methods, then backtest them.

| Part | Content | Status |
|---|---|---|
| 1 | Download prices, stock and portfolio returns, historical simulation VaR/ES | done |
| 2 | Parametric (normal) VaR/ES, check whether returns are normal | done |
| 3 | Monte Carlo VaR/ES (normal and Student-t) | done |
| 4 | Backtest all three methods (Kupiec test) and final comparison | done: `python run_backtest.py` |
| 5 | Comparative model analysis and final presentation | done: `python run_comparative_analysis.py` |

### Setup

| Item | Choice |
|---|---|
| Stocks | JPM (bank), AAPL (tech), KO (consumer staples), UNH (health care) |
| Weights | 25% each, held fixed every day (= daily rebalancing) |
| Data | Alpaca daily bars, adjusted for splits and dividends, 2016-01-04 to 2026-12-01 (2,744 days) |
| Horizon | 1 trading day |
| Portfolio value | $100,000 |
| Confidence levels | 95% and 99% |

The four stocks come from different sectors and none had a spin-off or ticker change in the
period, so adjusted prices are clean. (JNJ was dropped because of the 2023 Kenvue spin-off.)

Returns and losses:

```
r_i,t = P_i,t / P_i,t-1 - 1
r_p,t = sum_i w_i * r_i,t
L     = -r_p
VaR_a = Q_a(L)                  (a = 0.95 or 0.99)
ES_a  = E[L | L >= VaR_a]
```

VaR and ES are reported as positive numbers, in % of portfolio value and in dollars.

### Results (parts 1 to 3)

Portfolio, 1 day, on $100,000:

| Method | VaR 95% | VaR 99% | ES 95% | ES 99% |
|---|---|---|---|---|
| Historical simulation | $1,605 | $3,108 | $2,725 | $4,970 |
| Parametric (normal) | $1,847 | $2,644 | $2,336 | $3,040 |
| Monte Carlo (normal) | $1,841 | $2,653 | $2,328 | $3,026 |
| Monte Carlo (t, df = 3.4) | $1,518 | $2,846 | $2,432 | $4,254 |

Each stock on its own, historical simulation:

| Asset | VaR 95% | VaR 99% | ES 95% | ES 99% |
|---|---|---|---|---|
| JPM | 2.51% | 4.46% | 3.89% | 6.46% |
| AAPL | 2.69% | 4.83% | 4.14% | 6.67% |
| KO | 1.57% | 3.17% | 2.66% | 4.91% |
| UNH | 2.38% | 5.18% | 4.33% | 8.71% |
| Portfolio | 1.61% | 3.11% | 2.73% | 4.97% |

Each stock on its own, normal:

| Asset | VaR 95% | VaR 99% | ES 95% | ES 99% |
|---|---|---|---|---|
| JPM | 2.74% | 3.90% | 3.45% | 4.49% |
| AAPL | 2.87% | 4.10% | 3.63% | 4.72% |
| KO | 1.83% | 2.61% | 2.31% | 3.00% |
| UNH | 3.03% | 4.31% | 3.81% | 4.95% |
| Portfolio | 1.85% | 2.64% | 2.34% | 3.04% |

Return statistics:

| Asset | Ann. return | Ann. vol | Skew | Excess kurtosis | Worst day | Max drawdown |
|---|---|---|---|---|---|---|
| JPM | 19.2% | 27.2% | 0.31 | 13.4 | -15.0% (2020-03-16) | -44% |
| AAPL | 28.1% | 28.8% | 0.11 | 6.7 | -12.9% (2020-03-16) | -39% |
| KO | 11.0% | 18.2% | -0.53 | 8.8 | -9.7% (2020-03-12) | -37% |
| UNH | 12.5% | 29.8% | -1.35 | 22.3 | -22.4% (2025-04-17) | -61% |
| Portfolio | 19.6% | 18.6% | -0.36 | 16.2 | -12.9% (2020-03-16) | -36% |

Main points:

1. Returns are not normal. Excess kurtosis is 6.7 to 22.3 (a normal distribution has 0) and the
   Jarque-Bera test rejects normality for every stock and for the portfolio (p ≈ 0).
2. The normal model gives a higher VaR than history at 95% but a lower one at 99%. Real returns
   have a narrower middle and fatter tails than the normal curve.
3. At 99%, normal ES ($3,040) is 39% below historical ES ($4,970). The normal model misses
   most of the extreme-loss risk.
4. ES is 1.4 to 1.8 times VaR. VaR is where the worst 1% or 5% of days start; ES is how bad those
   days are on average.
5. Diversification cuts the portfolio's 99% ES by 26% compared with adding up each stock's
   stand-alone ES. UNH contributes the most (35% of portfolio ES) with only a 25% weight.
6. Correlation between the stocks averages 0.34 but rose to 0.69 in 2020.
7. Historical 99% ES uses only the 28 worst days out of 2,743, so it depends heavily on a few
   events (March 2020, UNH in 2025).
8. Monte Carlo with normal returns gives almost the same numbers as the parametric method, because
   both use the same mean and covariance. The distribution matters, not the simulation itself.
9. Monte Carlo with Student-t returns raises 99% ES to $4,254. That is 14% below history, compared
   with 39% for the normal model. It is still below history on all four measures.
10. With 100,000 simulations, changing the random seed moves the t model's 99% VaR by about $26 and
    its 99% ES by about $79 (one standard deviation).

### Figures

| File | Part | Content |
|---|---|---|
| `p1_01_growth_of_1.png` | 1 | Growth of $1, log scale, stress periods shaded |
| `p1_02_correlation.png` | 1 | Correlation matrix and rolling 1-year average correlation |
| `p1_03_drawdowns.png` | 1 | Drawdown of each stock vs the portfolio |
| `p1_04_yearly_hist_es.png` | 1 | Historical 95% ES by year |
| `p1_05_hist_es_contribution.png` | 1 | Each stock's contribution to portfolio ES (99%) |
| `p2_01_return_vs_normal.png` | 2 | Return histograms with a normal curve |
| `p2_02_qq_plots.png` | 2 | Q-Q plots against the normal distribution |
| `p2_03_normal_vs_actual_tail.png` | 2 | Actual portfolio losses with historical and normal VaR/ES |
| `p2_04_method_comparison.png` | 2, 3 | VaR/ES by method, including Monte Carlo |
| `p3_01_tail_probability.png` | 3 | How often large losses happen: actual vs simulated |
| `p3_02_mc_convergence.png` | 3 | How VaR/ES settle as the number of simulations grows |

### How to use the code

```bash
pip install -r requirements.txt
python run.py              # rebuild results/ and figures/ from data/
python run.py --download   # download stocks and SPY again first (needs APCA_API_KEY_ID / APCA_API_SECRET_KEY)
```

In Python or a notebook (run from the repo folder):

```python
from var_es import AlpacaLoader, Portfolio, HistoricalSimulation, ParametricNormal, compare

prices = AlpacaLoader.load_prices("data")            # saved prices, no API key needed
p = Portfolio(prices, weights=[0.25] * 4, value=100_000)

p.asset_returns     # daily returns of each stock
p.returns           # daily portfolio returns
p.summary_stats()   # return, vol, skew, kurtosis, drawdown ...

hs = HistoricalSimulation().fit(p.asset_returns, p.weights)
hs.var(0.99), hs.es(0.99)                             # fractions, e.g. 0.0311 = 3.11%

pn = ParametricNormal().fit(p.asset_returns, p.weights)
pn.mu_p, pn.sigma_p                                   # sigma_p^2 = w' Sigma w

compare([HistoricalSimulation(), ParametricNormal()], p.asset_returns, p.weights, value=100_000)
```

Every model has the same interface: `fit(asset_returns, weights)`, then `var(alpha)` and `es(alpha)`.

Data files used by parts 3 and 4:

| File | Use |
|---|---|
| `results/part1/daily_returns.csv` | daily returns of each stock and the portfolio (backtest input) |
| `results/part2/normal_parameters.csv` | daily mean and std of each stock and the portfolio |
| `results/part2/covariance_daily.csv` | daily covariance matrix of the 4 stocks (Monte Carlo input) |
| `data/benchmark/` | SPY (S&P 500 ETF), same dates, for market context; not part of the portfolio |

Part 3: `MonteCarloSimulation(dist="t")` (default) or `MonteCarloSimulation(dist="normal")`. Both
simulate 100,000 days for the 4 stocks jointly with seed 42. For part 4, pass either one to the
backtest; one refit on a 500-day window takes about 0.02 seconds.

Part 4: run from the repository root (saved prices require no API key):

```bash
python run_backtest.py                          # historical, normal, MC Student-t
python run_backtest.py --mc-dist normal         # optional Gaussian MC comparison
```

The script makes one-day forecasts at 95% and 99% using a trailing 500-return
window. For each test day t, the model fits only on observations t-500 through t-1,
then compares the forecast with the actual loss on t (a breach means loss > VaR).
For Student-t MC, degrees of freedom are fitted on the first training window and
held fixed, while location and scale are re-estimated each day; this avoids
looking ahead. MC uses 10,000 scenarios per day and seed 42. The default
backtest has 2,243 out-of-sample test days. `--window` and `--sims` can be changed.

Outputs in `results/part4/`: daily forecasts and breach flags for each method,
`kupiec_summary.csv` (counts, rates, LR statistics, p-values), and
`model_comparison.csv`. The last table labels the existing 100,000-draw
full-sample VaR/ES estimates separately from rolling out-of-sample backtests.
Under correct coverage, expected breach rates are 5% and 1%, respectively.
A Kupiec p-value below 0.05 rejects correct *unconditional* coverage; a larger
p-value does not prove accuracy or establish that breaches are independent.
Small breach counts make the 99% test less powerful.

Backtest results, 2017-12-28 to 2026-12-01 (2,243 test days):

| Method | Level | Breaches | Expected | Breach rate | Kupiec LR | p-value | Reject at 5%? |
|---|---:|---:|---:|---:|---:|---:|---|
| Historical | 95% | 135 | 112.15 | 6.02% | 4.614 | 0.0317 | Yes |
| Historical | 99% | 38 | 22.43 | 1.69% | 9.036 | 0.00265 | Yes |
| Parametric normal | 95% | 122 | 112.15 | 5.44% | 0.886 | 0.346 | No |
| Parametric normal | 99% | 63 | 22.43 | 2.81% | 49.730 | 1.76e-12 | Yes |
| Monte Carlo Student-t | 95% | 145 | 112.15 | 6.46% | 9.309 | 0.00228 | Yes |
| Monte Carlo Student-t | 99% | 38 | 22.43 | 1.69% | 9.036 | 0.00265 | Yes |

At 99%, the normal model has 63 breaches against about 22 expected, so it underestimates extreme
losses. Historical and Monte Carlo (t) both have 38. At 95%, only the normal model passes the Kupiec
test. A Kupiec test only checks the total number of breaches, not whether they cluster in time.

Comparison for the presentation:

| Method | Strength | Limitation |
|---|---|---|
| Historical simulation | Uses observed losses and captures past fat tails | Needs enough tail observations; reacts slowly to new volatility regimes |
| Parametric normal | Fast, transparent analytical formula | Normal tails can understate extreme losses |
| MC Student-t | Simulates joint correlated moves with fat tails | Requires distribution fitting and simulation; results depend on model and number of draws |

### Part 5: Comparative model analysis and conclusions

Building on parts 1 to 4, this part investigates why the risk estimates differ across models
and what the backtest results reveal beyond unconditional coverage.

| Investigation | Main finding | Results |
|---|---|---|
| Source of model differences | For 99% ES, the absolute deviations between analytical and Monte Carlo estimates are $14.91 (Normal) and $26.55 (Student-t), versus $1,239.62 between the two analytical estimates under their respective fitted models. | [Analytical verification](results/part5/analytical_verification.csv) |
| Confidence sensitivity | Extending the comparison from two to eight confidence levels (90%–99.5%) shows that VaR rankings can change and ES estimates diverge as confidence increases. Relative conservatism depends on the confidence level and risk measure. | [Confidence sensitivity](results/part5/confidence_sensitivity.csv) |
| Relative model dispersion | Using (max − min) / mean across the four configurations, relative dispersion from 95% to 99% decreases from 19.3% to 16.5% for VaR, but increases from 16.2% to 50.9% for ES. | [Model dispersion](results/part5/model_dispersion.csv) |
| Exception overlap | Historical simulation and MC Student-t have 38 breaches each at 99% VaR, but only 35 dates overlap. Identical unconditional coverage statistics can conceal different forecasting behavior. | [Exception overlap](results/part5/exception_overlap.csv) |

The analytical comparison is conditional on the fitted models and the observed simulation runs.
Relative dispersion is a descriptive measure of disagreement, not a forecast error rate.
Exception overlap is a supplementary diagnostic, not a formal test of model superiority.

Overall, no single model is universally superior. Better historical tail representation does not
guarantee better out-of-sample forecasts. Model choice should consider distributional assumptions,
confidence levels, risk measures and backtesting performance. Possible extensions include dynamic
volatility models, alternative tail distributions, conditional coverage tests and ES validation.

To reproduce Part 5, run these commands from the repository root after installing the dependencies:

```bash
python run.py
python run_backtest.py
python run_comparative_analysis.py
```

Use the default backtest configuration before running Part 5, since optional backtest settings
can overwrite Part 4 outputs. The script checks the 16 full-sample risk estimates and six Kupiec
statistics, then saves comparison tables in `results/part5/` and figures as `figures/p5_*.png`.
No API key is needed when using the saved data.

Figures: [Analytical verification](figures/p5_analytical_validation.png),
[VaR sensitivity](figures/p5_confidence_var.png), [ES sensitivity](figures/p5_confidence_es.png),
[Relative dispersion](figures/p5_relative_dispersion.png), [Exception overlap](figures/p5_exception_overlap.png),
[Breach ratios](figures/p5_breach_ratio.png).

[Final presentation (PPTX)](Presentation/Group6_final_presentation.pptx)

### Files

```
run.py                 runs parts 1 to 3
var_es/data.py         AlpacaLoader: download and save data
var_es/portfolio.py    Portfolio: returns and stock statistics
var_es/models.py       HistoricalSimulation, ParametricNormal, MonteCarloSimulation, compare
var_es/backtest.py     Rolling Backtester and Kupiec test
run_backtest.py        Builds all part 4 outputs
run_comparative_analysis.py  Builds part 5 comparisons and figures
var_es/plots.py        Charts: all figures
data/                  raw and adjusted prices, corporate actions, metadata
data/benchmark/        SPY, same format (market reference)
results/part1/         returns, statistics, historical VaR/ES
results/part2/         normal VaR/ES, mean/std, covariance matrix, normality tests, comparison
results/part3/         Monte Carlo VaR/ES, Student-t parameters, convergence runs
results/part5/         comparative analysis and diagnostics
Presentation/Group6_final_presentation.pptx  final presentation
figures/               PNG figures (16:9)
```

Data checks: no missing values; the AAPL 4-for-1 split (2020-08-31) is handled correctly in the
adjusted prices; every daily move above 15% appears in both raw and adjusted prices, so these are
real price moves. Market data is from Alpaca and used for coursework only.

---

## 中文

小组作业：用三种方法计算 4 只股票组合的 1 日 VaR 和 ES，再做回测。

| 部分 | 内容 | 状态 |
|---|---|---|
| 1 | 下载数据，计算个股和组合收益率，历史模拟法 VaR/ES | 已完成 |
| 2 | 正态参数法 VaR/ES，检验收益率是否服从正态分布 | 已完成 |
| 3 | 蒙特卡洛 VaR/ES（正态和 t 分布） | 已完成 |
| 4 | 三种方法的回测（Kupiec 检验）和最终对比 | 已完成：运行 `python run_backtest.py` |
| 5 | 跨模型比较分析与最终展示 | 已完成：运行 `python run_comparative_analysis.py` |

### 设置

| 项目 | 选择 |
|---|---|
| 股票 | JPM（银行）、AAPL（科技）、KO（必需消费）、UNH（医疗） |
| 权重 | 各 25%，每天保持不变（即每日再平衡） |
| 数据 | Alpaca 日线，经拆股和分红调整，2016-01-04 至 2026-12-01（2,744 个交易日） |
| 期限 | 1 个交易日 |
| 组合金额 | $100,000 |
| 置信水平 | 95% 和 99% |

四只股票来自不同行业，样本期内都没有分拆或改代码，所以复权价格是干净的。
（JNJ 因为 2023 年分拆 Kenvue 没有选。）

收益率和损失：

```
r_i,t = P_i,t / P_i,t-1 - 1
r_p,t = sum_i w_i * r_i,t
L     = -r_p
VaR_a = Q_a(L)                  (a = 0.95 或 0.99)
ES_a  = E[L | L >= VaR_a]
```

VaR 和 ES 都用正数表示，单位是组合价值的百分比或美元。

### 结果（第 1 至 3 部分）

组合，1 日，本金 $100,000：

| 方法 | VaR 95% | VaR 99% | ES 95% | ES 99% |
|---|---|---|---|---|
| 历史模拟法 | $1,605 | $3,108 | $2,725 | $4,970 |
| 正态参数法 | $1,847 | $2,644 | $2,336 | $3,040 |
| 蒙特卡洛（正态） | $1,841 | $2,653 | $2,328 | $3,026 |
| 蒙特卡洛（t 分布，自由度 3.4） | $1,518 | $2,846 | $2,432 | $4,254 |

个股和组合（历史模拟法，占组合价值的百分比）：

| 资产 | VaR 95% | VaR 99% | ES 95% | ES 99% |
|---|---|---|---|---|
| JPM | 2.51% | 4.46% | 3.89% | 6.46% |
| AAPL | 2.69% | 4.83% | 4.14% | 6.67% |
| KO | 1.57% | 3.17% | 2.66% | 4.91% |
| UNH | 2.38% | 5.18% | 4.33% | 8.71% |
| 组合 | 1.61% | 3.11% | 2.73% | 4.97% |

个股和组合（正态参数法）：

| 资产 | VaR 95% | VaR 99% | ES 95% | ES 99% |
|---|---|---|---|---|
| JPM | 2.74% | 3.90% | 3.45% | 4.49% |
| AAPL | 2.87% | 4.10% | 3.63% | 4.72% |
| KO | 1.83% | 2.61% | 2.31% | 3.00% |
| UNH | 3.03% | 4.31% | 3.81% | 4.95% |
| 组合 | 1.85% | 2.64% | 2.34% | 3.04% |

收益率统计：

| 资产 | 年化收益 | 年化波动 | 偏度 | 超额峰度 | 最差单日 | 最大回撤 |
|---|---|---|---|---|---|---|
| JPM | 19.2% | 27.2% | 0.31 | 13.4 | -15.0%（2020-03-16） | -44% |
| AAPL | 28.1% | 28.8% | 0.11 | 6.7 | -12.9%（2020-03-16） | -39% |
| KO | 11.0% | 18.2% | -0.53 | 8.8 | -9.7%（2020-03-12） | -37% |
| UNH | 12.5% | 29.8% | -1.35 | 22.3 | -22.4%（2025-04-17） | -61% |
| 组合 | 19.6% | 18.6% | -0.36 | 16.2 | -12.9%（2020-03-16） | -36% |

主要结论：

1. 收益率不服从正态分布。超额峰度在 6.7 到 22.3 之间（正态分布为 0），Jarque-Bera 检验对每只
   股票和组合都拒绝正态（p ≈ 0）。
2. 正态模型在 95% 时给出的 VaR 比历史高，在 99% 时比历史低。真实收益中间更集中、尾部更厚。
3. 99% 时，正态 ES（$3,040）比历史 ES（$4,970）低 39%，正态模型漏掉了大部分极端损失。
4. ES 是 VaR 的 1.4 到 1.8 倍。VaR 是最差 1% 或 5% 那些天的起点，ES 是这些天平均亏多少。
5. 和把每只股票单独的 ES 加起来相比，分散化让组合 99% ES 下降 26%。UNH 权重只有 25%，
   却贡献了 35% 的组合 ES。
6. 股票之间的相关系数平均 0.34，2020 年升到 0.69。
7. 历史法的 99% ES 只用了 2,743 天里最差的 28 天，结果很依赖少数事件（2020 年 3 月、
   UNH 2025 年）。
8. 正态蒙特卡洛和正态参数法的结果几乎一样，因为两者用的均值和协方差相同。
9. t 分布蒙特卡洛的 99% ES 是 $4,254，比历史低 14%，而正态模型低 39%。四个指标仍然都低于历史值。
10. 模拟 100,000 次时，换随机种子会让 t 模型的 99% VaR 变动约 $26，99% ES 变动约 $79（一个标准差）。

### 代码怎么用

```bash
pip install -r requirements.txt
python run.py              # 用 data/ 里的数据重新生成 results/ 和 figures/
python run.py --download   # 先重新下载股票和 SPY（需要 APCA_API_KEY_ID / APCA_API_SECRET_KEY）
```

在 Python 或 notebook 里调用（在仓库文件夹下运行）：

```python
from var_es import AlpacaLoader, Portfolio, HistoricalSimulation, ParametricNormal, compare

prices = AlpacaLoader.load_prices("data")            # 读取已保存的价格，不需要 API key
p = Portfolio(prices, weights=[0.25] * 4, value=100_000)

p.asset_returns     # 每只股票的日收益率
p.returns           # 组合日收益率
p.summary_stats()   # 收益、波动、偏度、峰度、回撤等

hs = HistoricalSimulation().fit(p.asset_returns, p.weights)
hs.var(0.99), hs.es(0.99)                             # 小数，例如 0.0311 = 3.11%

pn = ParametricNormal().fit(p.asset_returns, p.weights)
pn.mu_p, pn.sigma_p                                   # sigma_p^2 = w' Sigma w

compare([HistoricalSimulation(), ParametricNormal()], p.asset_returns, p.weights, value=100_000)
```

所有模型的接口一样：先 `fit(asset_returns, weights)`，再调用 `var(alpha)` 和 `es(alpha)`。

第 3、4 部分用到的数据：

| 文件 | 用途 |
|---|---|
| `results/part1/daily_returns.csv` | 每只股票和组合的日收益率（回测用） |
| `results/part2/normal_parameters.csv` | 每只股票和组合的日均值、标准差 |
| `results/part2/covariance_daily.csv` | 4 只股票的日协方差矩阵（蒙特卡洛用） |
| `data/benchmark/` | SPY（标普 500 ETF），日期相同，用来说明市场环境，不在组合里 |

第 3 部分：`MonteCarloSimulation(dist="t")`（默认）或 `MonteCarloSimulation(dist="normal")`，
对 4 只股票联合模拟 100,000 天，随机种子 42。第 4 部分回测时可以直接传入其中一个。

第 4 部分：在仓库根目录运行 `python run_backtest.py`。默认使用过去 500 个交易日
拟合模型，预测下一交易日的 95% 和 99% VaR，并检查实际损失是否超过预测值。
默认比较历史模拟法、正态参数法、Student-t 蒙特卡洛法；运行
`python run_backtest.py --mc-dist normal` 可改用正态蒙特卡洛。
Student-t 的自由度仅用首次训练窗口估计，此后固定；均值和尺度按日重新拟合。
默认每次蒙特卡洛预测使用 10,000 次模拟、随机种子 42。

输出在 `results/part4/`：每天的预测和突破标记、Kupiec 统计表、
以及模型对比表。对比表将全样本 VaR/ES 与样本外回测明确分开。
Kupiec 检验只检验突破总频率是否与预期的 5% 或 1% 一致；
不能据此判断突破是否聚集，99% 水平的突破数量也较少。

回测结果（2017-12-28 至 2026-12-01，共 2,243 个检验日）：99% 水平下，正态模型突破 63 次，
预期约 22 次；历史模拟法和 t 分布蒙特卡洛都是 38 次。95% 水平下只有正态模型通过 Kupiec 检验。
详细表格见 `results/part4/README.md`。

### 第 5 部分：跨模型比较分析与结论

在第 1 至 4 部分的基础上，进一步研究不同模型的风险估计为何存在差异，以及无条件覆盖率之外的回测信息。

| 研究内容 | 主要发现 | 结果文件 |
|---|---|---|
| 模型差异来源（Source） | 对于 99% ES，正态分布和 Student-t 分布的解析值与蒙特卡洛模拟值的绝对差异分别为 $14.91 和 $26.55，而两个拟合模型的解析值相差 $1,239.62。 | [解析验证](results/part5/analytical_verification.csv) |
| 置信水平敏感性（Pattern） | 将置信水平从两个扩展到八个（90%–99.5%），发现 VaR 的模型排序会变化，ES 的估计差距随置信水平提高而扩大。相对保守程度取决于置信水平与风险指标。 | [置信水平敏感性](results/part5/confidence_sensitivity.csv) |
| 模型相对离散度（Magnitude） | 对四种配置计算（最大值 − 最小值）/ 平均值。从 95% 到 99%，VaR 的相对离散度由 19.3% 降至 16.5%，ES 则由 16.2% 升至 50.9%。 | [模型离散度](results/part5/model_dispersion.csv) |
| 超限日期重合度（Reliability） | 在 99% VaR 下，历史模拟法和 Student-t 蒙特卡洛法均有 38 次超限，但仅 35 个日期重合。相同的无条件覆盖率统计结果不代表相同的预测行为。 | [超限日期重合度](results/part5/exception_overlap.csv) |

解析比较的结论限于本研究的拟合模型和实际模拟结果。相对离散度是衡量模型估计分歧的描述性指标，
而不是预测误差率。超限日期重合度是补充诊断，不能作为判断模型优劣的正式统计检验。

总体而言，没有一种模型在所有场景下都最优。更好地刻画历史尾部损失，并不保证更好的样本外预测表现。
模型选择需要结合分布假设、置信水平、风险指标及回测表现。未来可以进一步研究动态波动率模型、
其他尾部分布、条件覆盖率检验及 ES 验证。

安装依赖后，在仓库根目录依次运行以下命令，即可复现第 5 部分：

```bash
python run.py
python run_backtest.py
python run_comparative_analysis.py
```

运行第 5 部分之前，请使用默认回测配置，因为其他回测参数可能覆盖第 4 部分的结果文件。
程序验证 16 项全样本风险估计和 6 项 Kupiec 统计结果，并将分析表格保存至 `results/part5/`，
图表保存为 `figures/p5_*.png`。使用已保存的数据，无需 API key。

图表：[解析验证](figures/p5_analytical_validation.png)、
[VaR 置信水平敏感性](figures/p5_confidence_var.png)、[ES 置信水平敏感性](figures/p5_confidence_es.png)、
[相对离散度](figures/p5_relative_dispersion.png)、[超限日期重合度](figures/p5_exception_overlap.png)、
[超限比例](figures/p5_breach_ratio.png)。

[最终展示 PPT](Presentation/Group6_final_presentation.pptx)

### 文件

```
run.py                 运行第 1 至 3 部分
var_es/data.py         AlpacaLoader：下载和保存数据
var_es/portfolio.py    Portfolio：收益率和个股统计
var_es/models.py       HistoricalSimulation、ParametricNormal、MonteCarloSimulation、compare
var_es/backtest.py     滚动回测和 Kupiec 检验
run_backtest.py        运行第 4 部分并生成表格
run_comparative_analysis.py  运行第 5 部分并生成比较分析结果和图表
var_es/plots.py        Charts：所有图
data/                  原始和复权价格、公司行为、元数据
data/benchmark/        SPY，格式相同（市场参考）
results/part1/         收益率、统计量、历史法 VaR/ES
results/part2/         正态法 VaR/ES、均值/标准差、协方差矩阵、正态性检验、对比表
results/part3/         蒙特卡洛 VaR/ES、t 分布参数、收敛结果
results/part4/         每日回测、Kupiec 检验、方法对比
results/part5/         跨模型比较分析与诊断结果
Presentation/Group6_final_presentation.pptx  最终展示 PPT
figures/               图（16:9）
```

数据检查：没有缺失值；AAPL 2020-08-31 的 1 拆 4 在复权价格里处理正确；单日涨跌超过 15% 的
日子在原始和复权价格里都存在，是真实行情。数据来自 Alpaca，只用于课程作业。
