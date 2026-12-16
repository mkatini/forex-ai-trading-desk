# BabyPips School of Pipsology — Code & Desk Mapping

This guide connects core Forex concepts from the **BabyPips School of Pipsology** directly to the modules inside `forex-ai-trading-desk`:

| BabyPips Stage | Core Concept Learned | How It Is Coded in This Desk |
| :--- | :--- | :--- |
| **Preschool** | Currency pairs (Majors vs. Crosses), Pips (`0.0001` vs. `0.01` on JPY), Bid/Ask spread, and Lot sizes (Standard `100k`, Mini `10k`, Micro `1k`). | `core/risk_guard.py` (`pip_size()`, `size_setup()`) converts ATR stops into exact pip distances and lot sizes. |
| **Kindergarten** | Trading Sessions (Sydney, Tokyo, London, New York) and why the **London–New York overlap** offers the deepest liquidity. | `core/market_data.py` (`get_active_session()`) tags every scan and trade log with the active UTC liquidity session. |
| **Elementary – Middle School** | Moving Averages (`20 EMA` vs. `50 EMA` trend structure), Momentum (`RSI 14`), and Volatility (`ATR 14`). | `agents/desk_crew.py` (`RegimeScoutAgent`) evaluates trend alignment, filters overbought/oversold extremes, and sets volatility-scaled stops. |
| **High School – College** | Fundamental catalysts & high-impact economic releases (NFP, CPI, FOMC, ECB/BoE rate decisions). | `DESK_RULES.md` enforces a 15-minute news blackout window around tier-1 macro releases. |
| **Graduation** | Risk Management (`1%` max risk per trade, `1:2` minimum Risk-to-Reward, `3%` daily loss kill switch) and Trading Journals. | `core/risk_guard.py` (`check_kill_switch()`) + `core/journal.py` (`30-trade L1 -> L2 readiness gate`). |

## Weekly Study Workflow
1. Run `python backtest.py` to test how the 20/50 EMA + RSI + 1:2 R:R rules performed over the last 60 days of hourly candles.
2. Run `python main.py` during London or New York hours to log live paper setups (`L1_PAPER`).
3. Grade completed setups with `python review.py --close FX-001 --outcome WIN` (or `LOSS` / `BE`) until you reach **30 closed practice trades**.
