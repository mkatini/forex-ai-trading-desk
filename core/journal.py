"""Practice trade journal, duplicate-position guard & 30-trade L1 -> L2 readiness gate."""
import csv
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

JOURNAL_COLUMNS = [
    "trade_id", "timestamp_utc", "autonomy_level", "session", "pair",
    "side", "entry", "stop_loss", "take_profit", "sl_pips", "tp_pips",
    "rr_ratio", "lot_size", "risk_usd", "regime_note", "status", "pnl_usd"
]


class PracticeJournal:
    def __init__(self, csv_path: str = "data/practice_journal.csv"):
        self.path = Path(csv_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            with self.path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(JOURNAL_COLUMNS)

    def has_open_trade(self, pair: str) -> bool:
        df = pd.read_csv(self.path)
        if df.empty:
            return False
        open_pairs = df[df["status"] == "OPEN_PAPER"]["pair"].str.upper().tolist()
        return pair.upper() in open_pairs

    def log_setup(self, plan: dict, session: str, regime_note: str, level: str = "L1_PAPER") -> str | None:
        if self.has_open_trade(plan["pair"]):
            return None
        df = pd.read_csv(self.path)
        trade_id = f"FX-{len(df) + 1:03d}"
        row = [
            trade_id,
            datetime.now(timezone.utc).isoformat(),
            level,
            session,
            plan["pair"],
            plan["side"],
            plan["entry"],
            plan["stop_loss"],
            plan["take_profit"],
            plan["sl_pips"],
            plan["tp_pips"],
            plan["rr_ratio"],
            plan["lot_size"],
            plan["risk_usd"],
            regime_note,
            "OPEN_PAPER",
            0.0,
        ]
        with self.path.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(row)
        return trade_id

    def close_trade(self, trade_id: str, outcome: str, custom_pnl: float | None = None) -> dict:
        df = pd.read_csv(self.path)
        mask = df["trade_id"].str.upper() == trade_id.upper().strip()
        if not mask.any():
            raise ValueError(f"Trade ID '{trade_id}' not found in journal.")

        idx = df[mask].index[0]
        risk_usd = float(df.loc[idx, "risk_usd"])
        rr = float(df.loc[idx, "rr_ratio"])
        out = outcome.upper().strip()

        if custom_pnl is not None:
            pnl = round(float(custom_pnl), 2)
        elif out == "WIN":
            pnl = round(risk_usd * rr, 2)
        elif out == "LOSS":
            pnl = round(-risk_usd, 2)
        elif out == "BE":
            pnl = 0.0
        else:
            raise ValueError("Outcome must be WIN, LOSS, or BE.")

        df.loc[idx, "status"] = "CLOSED"
        df.loc[idx, "pnl_usd"] = pnl
        df.to_csv(self.path, index=False)
        return {"trade_id": df.loc[idx, "trade_id"], "pair": df.loc[idx, "pair"], "pnl_usd": pnl}

    def readiness_report(self, target_trades: int = 30) -> dict:
        df = pd.read_csv(self.path)
        total = len(df)
        closed = df[df["status"] == "CLOSED"]
        wins = len(closed[closed["pnl_usd"] > 0])
        win_rate = round((wins / len(closed)) * 100, 1) if len(closed) > 0 else 0.0
        net_pnl = round(float(closed["pnl_usd"].sum()), 2) if len(closed) > 0 else 0.0
        return {
            "logged_trades": total,
            "open_trades": len(df[df["status"] == "OPEN_PAPER"]),
            "target_trades": target_trades,
            "remaining_to_l2": max(target_trades - len(closed), 0),
            "closed_trades": len(closed),
            "win_rate_pct": win_rate,
            "net_paper_pnl_usd": net_pnl,
            "l2_unlocked": len(closed) >= target_trades and net_pnl > 0,
        }
