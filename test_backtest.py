"""Focused checks for out-of-sample alignment and Kupiec boundary counts."""
import math
import unittest

import pandas as pd

from var_es.backtest import Backtester, kupiec_test


class LastTrainingLoss:
    """A test model whose forecast exposes exactly which rows were used."""

    name = "last"

    def __init__(self):
        self.training_dates = []

    def fit(self, asset_returns, weights):
        self.training_dates.append(tuple(asset_returns.index))
        self.last_loss = -float(asset_returns.iloc[-1, 0])
        return self

    def var(self, alpha):
        return self.last_loss


class BacktestTests(unittest.TestCase):
    def test_no_lookahead_and_strict_breach(self):
        dates = pd.date_range("2026-01-01", periods=4, freq="D")
        returns = pd.DataFrame({"A": [-0.01, -0.02, -0.02, -0.04]}, index=dates)
        model = LastTrainingLoss()
        out = Backtester(model, window=2).run(returns, [1.0], (0.95, 0.99))
        self.assertEqual(model.training_dates, [(dates[0], dates[1]),
                                                (dates[1], dates[2])])
        self.assertEqual(list(out.index), list(dates[2:]))
        self.assertEqual(out["VaR_95%"].tolist(), [0.02, 0.02])
        self.assertEqual(out["breach_95%"].tolist(), [False, True])
        self.assertEqual(out["breach_99%"].tolist(), [False, True])

    def test_kupiec_zero_all_and_target_frequency(self):
        ideal = kupiec_test([True] * 5 + [False] * 95, 0.95)
        self.assertEqual(ideal["breaches"], 5)
        self.assertAlmostEqual(ideal["kupiec_lr"], 0.0, places=10)
        self.assertAlmostEqual(ideal["kupiec_p_value"], 1.0, places=10)
        self.assertTrue(math.isfinite(kupiec_test([False] * 100, 0.99)["kupiec_lr"]))
        self.assertTrue(math.isfinite(kupiec_test([True] * 100, 0.99)["kupiec_lr"]))


if __name__ == "__main__":
    unittest.main()
