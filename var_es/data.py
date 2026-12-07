"""Step 1: download daily prices from Alpaca and save them to CSV."""
import getpass
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


class AlpacaLoader:
    """Download daily bars for a list of tickers and save them under `data_dir`.

    Two versions of each bar are saved:
      raw      - as traded
      adjusted - Alpaca adjustment="all" (splits + dividends), used for returns

    API keys are read from APCA_API_KEY_ID / APCA_API_SECRET_KEY. If they are not set,
    the macOS Keychain is tried (service names below).
    """

    KEYCHAIN = ("quant-research-alpaca-key", "quant-research-alpaca-secret")

    def __init__(self, tickers, start, end, data_dir="data", feed="sip"):
        self.tickers = list(tickers)
        self.start = start
        self.end = end  # inclusive
        self.data_dir = Path(data_dir)
        self.feed = feed

    def _keys(self):
        key, secret = os.getenv("APCA_API_KEY_ID"), os.getenv("APCA_API_SECRET_KEY")
        if key and secret:
            return key, secret
        try:
            import keyring
            user = getpass.getuser()
            key = keyring.get_password(self.KEYCHAIN[0], user)
            secret = keyring.get_password(self.KEYCHAIN[1], user)
        except Exception:
            pass
        if not (key and secret):
            raise RuntimeError("Set APCA_API_KEY_ID and APCA_API_SECRET_KEY first.")
        return key, secret

    def _bars(self, client, adjustment):
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame

        req = StockBarsRequest(
            symbol_or_symbols=self.tickers,
            timeframe=TimeFrame.Day,
            start=pd.Timestamp(self.start, tz="America/New_York").to_pydatetime(),
            end=(pd.Timestamp(self.end, tz="America/New_York") + pd.Timedelta(days=1)).to_pydatetime(),
            adjustment=adjustment,
            feed=self.feed,
        )
        df = client.get_stock_bars(req).df.reset_index()
        # daily bars are stamped at midnight New York time
        df["date"] = df["timestamp"].dt.tz_convert("America/New_York").dt.date
        df = df[df["date"] <= pd.Timestamp(self.end).date()]
        df = df.rename(columns={"symbol": "ticker"})
        cols = ["date", "ticker", "open", "high", "low", "close", "volume", "trade_count", "vwap"]
        return df[cols].sort_values(["ticker", "date"]).reset_index(drop=True)

    def _corporate_actions(self, key, secret):
        from alpaca.data.historical.corporate_actions import CorporateActionsClient
        from alpaca.data.requests import CorporateActionsRequest

        client = CorporateActionsClient(key, secret, raw_data=True)
        req = CorporateActionsRequest(symbols=self.tickers, start=pd.Timestamp(self.start).date(),
                                      end=pd.Timestamp(self.end).date())
        data = client.get_corporate_actions(req)
        if isinstance(data, dict) and "corporate_actions" in data:
            data = data["corporate_actions"]
        rows = []
        for kind, items in (data or {}).items():
            for item in items or []:
                rows.append({"type": kind, **item})
        return pd.DataFrame(rows)

    def download(self):
        """Download, save everything, and return the adjusted close prices."""
        from alpaca.data.enums import Adjustment
        from alpaca.data.historical import StockHistoricalDataClient

        key, secret = self._keys()
        client = StockHistoricalDataClient(key, secret)
        (self.data_dir / "raw").mkdir(parents=True, exist_ok=True)

        raw = self._bars(client, Adjustment.RAW)
        adj = self._bars(client, Adjustment.ALL)
        for name, df in [("raw", raw), ("adjusted", adj)]:
            for t, g in df.groupby("ticker"):
                g.drop(columns="ticker").to_csv(self.data_dir / "raw" / f"{t}_{name}.csv", index=False)

        prices = adj.pivot(index="date", columns="ticker", values="close")[self.tickers]
        prices.to_csv(self.data_dir / "prices_adjusted_close.csv")

        actions = self._corporate_actions(key, secret)
        actions.to_csv(self.data_dir / "corporate_actions.csv", index=False)

        meta = {
            "source": "Alpaca Market Data API v2 (alpaca-py)",
            "feed": self.feed,
            "tickers": self.tickers,
            "start": self.start,
            "end_inclusive": self.end,
            "first_date": str(prices.index.min()),
            "last_date": str(prices.index.max()),
            "trading_days": len(prices),
            "missing_values": int(prices.isna().sum().sum()),
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        (self.data_dir / "metadata.json").write_text(json.dumps(meta, indent=2))
        prices.index = pd.to_datetime(prices.index)
        return prices

    @staticmethod
    def load_prices(data_dir="data"):
        """Read the saved adjusted close prices (no API key needed)."""
        path = Path(data_dir) / "prices_adjusted_close.csv"
        return pd.read_csv(path, index_col=0, parse_dates=True)
