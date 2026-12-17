# Forex AI Trading Desk (Multi-Agent Paper Trading & BabyPips Learning System)

A modular Python & Google Gemini multi-agent Forex trading desk built around strict risk governance (`DESK_RULES.md`), pip-based position sizing, session liquidity awareness, a 60-day historical backtester, and a **30-trade paper-trading gate** (`L1_PAPER` -> `L2_CONFIRM`).

> **Disclaimer:** Educational and quantitative research purposes only. Not financial advice. Forex trading carries substantial risk of loss.

## Components
- `main.py` — Live L1 paper scanner, risk sizer & Gemini 3.5 Flash-Lite morning brief
- `backtest.py` — 60-day historical strategy backtester across EUR/USD, GBP/USD & USD/JPY
- `review.py` — Paper-trade closer (`WIN` / `LOSS` / `BE`) & 30-trade L2 readiness gate
- `prompts/babypips_lessons.md` — BabyPips School of Pipsology curriculum-to-code map

## Quick Start
1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and add `GEMINI_API_KEY`
3. `pytest`
4. `python backtest.py`
5. `python main.py`
