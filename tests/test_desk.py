import pandas as pd
from core.risk_guard import DeskRiskGuard
from core.journal import PracticeJournal
from agents.desk_crew import RegimeScoutAgent


def test_risk_guard_sizing_and_kill_switch():
    guard = DeskRiskGuard(balance_usd=10000.0, risk_per_trade_pct=1.0, max_daily_loss_pct=3.0, min_rr_ratio=2.0)
    halted, _ = guard.check_kill_switch(realized_daily_pnl_usd=-300.0)
    assert halted is True

    plan = guard.size_setup("EUR/USD", "BUY", entry=1.08500, atr=0.00200, atr_mult=1.5)
    assert plan["approved"] is True
    assert plan["sl_pips"] == 30.0
    assert plan["tp_pips"] == 60.0
    assert plan["lot_size"] == 0.33


def test_regime_scout_and_journal(tmp_path):
    df = pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=60, freq="1h"),
        "open": [1.08 + i * 0.0004 for i in range(60)],
        "high": [1.081 + i * 0.0004 for i in range(60)],
        "low": [1.079 + i * 0.0004 for i in range(60)],
        "close": [1.0805 + i * 0.0004 for i in range(60)],
    })
    scout = RegimeScoutAgent()
    res = scout.analyze(df, fast_ema=10, slow_ema=25)
    assert res["bias"] in {"BUY", "SELL", "WAIT"}

    journal = PracticeJournal(str(tmp_path / "test_journal.csv"))
    rep = journal.readiness_report()
    assert rep["logged_trades"] == 0
    assert rep["l2_unlocked"] is False
