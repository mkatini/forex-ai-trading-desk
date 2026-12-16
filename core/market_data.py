"""Free Forex OHLCV data feed using yfinance (no broker API keys needed)."""
from datetime import datetime, timezone
import pandas as pd
import yfinance as yf

PAIR_TICKERS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "AUD/USD": "AUDUSD=X",
    "USD/CAD": "USDCAD=X",
    "USD/CHF": "USDCHF=X",
}


def get_active_session(utc_now: datetime | None = None) -> str:
    now = utc_now or datetime.now(timezone.utc)
    if now.weekday() >= 5:
        return "Weekend (Forex Market Closed)"
    hr = now.hour
    active = []
    if 0 <= hr < 9:
        active.append("Tokyo")
    if 7 <= hr < 16:
        active.append("London")
    if 12 <= hr < 21:
        active.append("New York")
    return " + ".join(active) + " Session" if active else "Sydney/Transition"


def fetch_forex_candles(pair: str, timeframe: str = "1h", period: str = "60d") -> pd.DataFrame:
    ticker = PAIR_TICKERS.get(pair.upper(), pair.replace("/", "") + "=X")
    df = yf.download(ticker, interval=timeframe, period=period, progress=False, auto_adjust=True)
    if df is None or df.empty:
        return pd.DataFrame()

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0].lower() for c in df.columns]
    else:
        df.columns = [str(c).lower() for c in df.columns]

    df = df.reset_index()
    ts_col = "Datetime" if "Datetime" in df.columns else df.columns[0]
    df = df.rename(columns={ts_col: "timestamp"})
    cols = ["timestamp", "open", "high", "low", "close"]
    return df[cols].dropna().reset_index(drop=True)
