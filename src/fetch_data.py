"""Download daily bars for JPM, AAPL, KO and UNH from Alpaca and save them as CSV.

Credentials are read from the environment variables APCA_API_KEY_ID and
APCA_API_SECRET_KEY. If those are not set, the script falls back to the macOS
Keychain (via `keyring`) under the service names in KEYRING_SERVICES.

Two versions of every bar are saved:
  * raw      - prices as traded (no split or dividend adjustment)
  * adjusted - Alpaca `adjustment=all` (splits + dividends), used for returns
"""
from __future__ import annotations

import getpass
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.historical.corporate_actions import CorporateActionsClient
from alpaca.data.requests import CorporateActionsRequest, StockBarsRequest
from alpaca.data.timeframe import TimeFrame

TICKERS = ["JPM", "AAPL", "KO", "UNH"]
START = "2016-01-01"
END = "2026-12-01"  # inclusive
KEYRING_SERVICES = ("quant-research-alpaca-key", "quant-research-alpaca-secret")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def credentials() -> tuple[str, str]:
    key, secret = os.getenv("APCA_API_KEY_ID"), os.getenv("APCA_API_SECRET_KEY")
    if key and secret:
        return key, secret
    try:
        import keyring

        user = getpass.getuser()
        key = keyring.get_password(KEYRING_SERVICES[0], user)
        secret = keyring.get_password(KEYRING_SERVICES[1], user)
    except Exception:
        key = secret = None
    if not (key and secret):
        raise SystemExit("Set APCA_API_KEY_ID and APCA_API_SECRET_KEY first.")
    return key, secret


def get_bars(client: StockHistoricalDataClient, adjustment: Adjustment) -> pd.DataFrame:
    req = StockBarsRequest(
        symbol_or_symbols=TICKERS,
        timeframe=TimeFrame.Day,
        start=pd.Timestamp(START, tz="America/New_York").to_pydatetime(),
        end=(pd.Timestamp(END, tz="America/New_York") + pd.Timedelta(days=1)).to_pydatetime(),
        adjustment=adjustment,
        feed=DataFeed.SIP,
    )
    df = client.get_stock_bars(req).df.reset_index()
    # Daily bars are stamped at midnight New York time; keep the trading date only.
    df["date"] = df["timestamp"].dt.tz_convert("America/New_York").dt.date
    df = df.drop(columns="timestamp").rename(columns={"symbol": "ticker"})
    df = df[df["date"] <= pd.Timestamp(END).date()]
    cols = ["date", "ticker", "open", "high", "low", "close", "volume", "trade_count", "vwap"]
    return df[cols].sort_values(["ticker", "date"]).reset_index(drop=True)


def get_corporate_actions(key: str, secret: str) -> list[dict]:
    """Splits, dividends and spin-offs in the window, kept for the audit trail."""
    client = CorporateActionsClient(key, secret, raw_data=True)
    req = CorporateActionsRequest(
        symbols=TICKERS,
        start=pd.Timestamp(START).date(),
        end=pd.Timestamp(END).date(),
    )
    data = client.get_corporate_actions(req)
    data = data.get("corporate_actions", data) if isinstance(data, dict) else data
    rows = []
    for kind, items in (data or {}).items():
        for item in items or []:
            rows.append({"type": kind, **item})
    return rows


def main() -> None:
    key, secret = credentials()
    client = StockHistoricalDataClient(key, secret)
    (DATA / "raw").mkdir(parents=True, exist_ok=True)

    raw = get_bars(client, Adjustment.RAW)
    adj = get_bars(client, Adjustment.ALL)
    for name, df in (("raw", raw), ("adjusted", adj)):
        for t, g in df.groupby("ticker"):
            g.drop(columns="ticker").to_csv(DATA / "raw" / f"{t}_{name}.csv", index=False)

    prices = adj.pivot(index="date", columns="ticker", values="close")[TICKERS]
    prices.index.name = "date"
    prices.to_csv(DATA / "prices_adjusted_close.csv")

    actions = get_corporate_actions(key, secret)
    pd.DataFrame(actions).to_csv(DATA / "corporate_actions.csv", index=False)

    meta = {
        "source": "Alpaca Market Data API v2 (alpaca-py)",
        "feed": "sip",
        "timeframe": "1Day",
        "tickers": TICKERS,
        "start": START,
        "end_inclusive": END,
        "first_date": str(prices.index.min()),
        "last_date": str(prices.index.max()),
        "trading_days": int(len(prices)),
        "missing_values": {t: int(prices[t].isna().sum()) for t in TICKERS},
        "corporate_action_types": sorted({a["type"] for a in actions}),
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (DATA / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
