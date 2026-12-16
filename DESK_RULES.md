# Forex AI Trading Desk — Risk & Autonomy Constitution (DESK_RULES.md)

## 1. Autonomy Ladder (Current: L1_PAPER)
- **L0_WATCH:** Market brief, session check, and journal review only. Zero trade proposals.
- **L1_PAPER (Active):** Full multi-agent pipeline on simulated paper capital using live/delayed `yfinance` feeds. Every setup is logged to `data/practice_journal.csv`.
- **L2_CONFIRM (Locked until 30+ logged trades):** Human-approved demo/live execution with mandatory stop-loss orders.

## 2. Hard Risk Rules (Never Broken)
- **Risk Per Trade:** Max `1.0%` of account equity per setup.
- **Max Daily Loss (Kill Switch):** `3.0%` of account equity. If hit, the desk halts new setups for the rest of the UTC day.
- **Max Open Positions:** `3` concurrent currency pairs.
- **Minimum Risk-to-Reward (R:R):** `1:2.0` (`TP pips >= 2.0 * SL pips`).
- **Stop-Loss Discipline:** Every trade plan requires a hard stop-loss before sizing. Never widen a stop-loss after entry.
- **News Blackout Rule:** Pause discretionary entries 15 minutes before/after high-impact macro releases (NFP, US CPI, FOMC, ECB/BoE rate decisions).

## 3. Before You Advance to L2
- [ ] Minimum **30 practice trades** logged in `data/practice_journal.csv` with entry, SL, TP, session, and rule checks.
- [ ] Positive expectancy verified over the 30-trade sample.
- [ ] Weekly review capped at **max 3 rule adjustments per week**, backed by journal metrics.
