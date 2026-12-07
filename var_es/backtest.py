"""Step 4: rolling backtest - TODO (teammate).

Each day's VaR forecast may only use data available before that day
(no look-ahead). Any model in models.py can be passed in, e.g.

    bt = Backtester(HistoricalSimulation(), window=500)
    result = bt.run(portfolio.asset_returns, portfolio.weights, alpha=0.99)

Suggested output: daily VaR forecast, actual loss, breach flag, breach count
and rate, and the Kupiec test (Christoffersen if time allows), plus the final
comparison table of all three methods (models.compare() already builds the
VaR/ES part of it).
"""


class Backtester:
    def __init__(self, model, window=500):
        self.model = model
        self.window = window

    def run(self, asset_returns, weights, alpha):
        raise NotImplementedError("Backtest is not done yet")
