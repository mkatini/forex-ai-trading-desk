import pandas as pd
from ta.trend import EMAIndicator
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange
from core.risk_guard import DeskRiskGuard


class ForexBacktester:
    def __init__(self, guard: DeskRiskGuard, fast_ema=20, slow_ema=50, rsi_p=14, atr_p=14, atr_mult=1.5):
        self.guard = guard
        self.fast_ema = fast_ema
        self.slow_ema = slow_ema
        self.rsi_p = rsi_p
        self.atr_p = atr_p
        self.atr_mult = atr_mult

    def run_pair(self, pair: str, df: pd.DataFrame) -> dict:
        data = df.copy()
        data["ema_fast"] = EMAIndicator(close=data["close"], window=self.fast_ema).ema_indicator()
        data["ema_slow"] = EMAIndicator(close=data["close"], window=self.slow_ema).ema_indicator()
        data["rsi"] = RSIIndicator(close=data["close"], window=self.rsi_p).rsi()
        data["atr"] = AverageTrueRange(
            high=data["high"], low=data["low"], close=data["close"], window=self.atr_p
        ).average_true_range()
        data = data.dropna().reset_index(drop=True)

        equity = self.guard.balance_usd
        peak = equity
        max_dd = 0.0
        trades = []
        active = None

        for i in range(1, len(data)):
            bar, prev = data.iloc[i], data.iloc[i - 1]
            if active is not None:
                hit_sl = float(bar["low"]) <= active["stop_loss"] if active["side"] == "BUY" else float(bar["high"]) >= active["stop_loss"]
                hit_tp = float(bar["high"]) >= active["take_profit"] if active["side"] == "BUY" else float(bar["low"]) <= active["take_profit"]
                if hit_sl or hit_tp:
                    won = hit_tp and not hit_sl
                    pnl = active["risk_usd"] * active["rr_ratio"] if won else -active["risk_usd"]
                    equity = round(equity + pnl, 2)
                    peak = max(peak, equity)
                    max_dd = max(max_dd, ((peak - equity) / peak) * 100 if peak > 0 else 0.0)
                    trades.append({"won": won, "pnl_usd": round(pnl, 2)})
                    active = None
                continue

            ef, es, rsi, atr = float(prev["ema_fast"]), float(prev["ema_slow"]), float(prev["rsi"]), float(prev["atr"])
            side = "BUY" if (ef > es and 52 <= rsi <= 68) else ("SELL" if (ef < es and 32 <= rsi <= 48) else None)
            if side:
                self.guard.balance_usd = equity
                plan = self.guard.size_setup(pair, side, float(bar["open"]), atr, self.atr_mult)
                if plan["approved"]:
                    active = plan

        total = len(trades)
        wins = sum(1 for t in trades if t["won"])
        gw = sum(t["pnl_usd"] for t in trades if t["won"])
        gl = abs(sum(t["pnl_usd"] for t in trades if not t["won"]))
        pf = round(gw / gl, 2) if gl > 0 else (99.0 if gw > 0 else 0.0)
        return {
            "pair": pair,
            "trades": total,
            "wins": wins,
            "losses": total - wins,
            "win_rate_pct": round((wins / total) * 100, 1) if total else 0.0,
            "profit_factor": pf,
            "max_drawdown_pct": round(max_dd, 2),
            "net_pnl_usd": round(equity - 10000.0, 2),
            "ending_equity_usd": equity,
        }
