# Forex AI Trading Desk (Multi-Agent Paper & Exness MT5 Demo Execution System)

A modular Python & Google Gemini multi-agent Forex trading desk built around strict risk governance (`DESK_RULES.md`), pip-based position sizing, session liquidity awareness, a 60-day historical backtester, **Level 1 Paper Trading (`L1_PAPER`)**, and **Level 2 Exness MetaTrader 5 Demo Execution (`L2_CONFIRM`)**.

> **Disclaimer:** Educational and quantitative research purposes only. Not financial advice. Forex trading carries substantial risk of loss.

---

## Multi-Agent & Risk Architecture

1. **Regime & Technical Scout (`agents/desk_crew.py`):** Evaluates closed-candle 20/50 EMA trend structure, RSI(14) momentum filters, and ATR(14) volatility across major pairs (`EUR/USD`, `GBP/USD`, `USD/JPY`).
2. **Desk Risk Guard (`core/risk_guard.py` & `DESK_RULES.md`):** Enforces `1.0%` max risk per trade, `3.0%` daily loss kill switch, ATR stop-loss/take-profit levels, `2.5 pips` max live spread filter, and a `1:2.0` minimum Risk-to-Reward ratio.
3. **Exness MT5 Demo Broker Adapter (`core/mt5_broker.py`):** Connects to a Windows MetaTrader 5 Demo terminal (`ExnessKE-MT5Trial9`), enforces a hard **Demo-Only Safety Lock**, auto-resolves Exness symbol suffixes (`EURUSDm`, `GBPUSDm`, `USDJPYm`), checks live tick spreads, and requires explicit human confirmation (`y/N`) before sending any market order with attached Stop-Loss and Take-Profit.
4. **Practice Journal & 30-Trade Gate (`core/journal.py` & `review.py`):** Logs paper/demo setups to `data/practice_journal.csv`, prevents duplicate open positions per pair, and tracks progress toward 30 closed practice trades.
5. **60-Day BabyPips Strategy Backtester (`core/backtester.py` & `backtest.py`):** Simulates the desk's exact risk and signal rules over 60 days of hourly market candles.
6. **Gemini BabyPips Coach (`agents/desk_crew.py`):** Uses `gemini-3.5-flash-lite` (with automatic offline fallback) to deliver plain-English session briefs and backtest study reflections.

---

## Quick Start

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt