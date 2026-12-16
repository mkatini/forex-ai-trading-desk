"""Level 1 Forex AI Trading Desk — Multi-Agent Scanner, Risk Guard & Practice Journal."""
import yaml
from core.market_data import get_active_session, fetch_forex_candles
from core.risk_guard import DeskRiskGuard
from core.journal import PracticeJournal
from agents.desk_crew import RegimeScoutAgent, GeminiDeskCoachAgent


def load_config(path: str = "config/desk_config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_desk():
    cfg = load_config()
    level = cfg["desk"]["autonomy_level"]
    session = get_active_session()

    guard = DeskRiskGuard(
        balance_usd=cfg["account"]["starting_balance_usd"],
        risk_per_trade_pct=cfg["account"]["risk_per_trade_pct"],
        max_daily_loss_pct=cfg["account"]["max_daily_loss_pct"],
        min_rr_ratio=cfg["account"]["min_rr_ratio"],
    )
    scout = RegimeScoutAgent()
    coach = GeminiDeskCoachAgent(model_name=cfg["desk"]["gemini_model"])
    journal = PracticeJournal("data/practice_journal.csv")

    print("\n" + "=" * 72)
    print(f"FOREX AI TRADING DESK | Mode: {level} | {session}")
    print("=" * 72)

    halted, kill_msg = guard.check_kill_switch(realized_daily_pnl_usd=0.0)
    print(f"[Guard Status] {kill_msg}")
    if halted:
        return

    scan_summaries = []
    strat_cfg = cfg["strategy"]

    for pair in cfg["markets"]["pairs"]:
        df = fetch_forex_candles(pair, timeframe=cfg["markets"]["timeframe"], period=cfg["markets"]["lookback_period"])
        if df.empty or len(df) < 55:
            print(f"\n[{pair}] Insufficient market data returned.")
            continue

        scout_out = scout.analyze(
            df,
            fast_ema=strat_cfg["fast_ema"],
            slow_ema=strat_cfg["slow_ema"],
            rsi_p=strat_cfg["rsi_period"],
            atr_p=strat_cfg["atr_period"],
        )
        scout_out["pair"] = pair
        scan_summaries.append(scout_out)

        print(f"\n[{pair}] Close: {scout_out['close']} | RSI(14): {scout_out['rsi']} | Bias: {scout_out['bias']}")
        print(f"  -> Scout Note : {scout_out['regime_note']}")

        if scout_out["bias"] in ("BUY", "SELL") and level != "L0_WATCH":
            plan = guard.size_setup(
                pair=pair,
                side=scout_out["bias"],
                entry=scout_out["close"],
                atr=scout_out["atr"],
                atr_mult=strat_cfg["atr_sl_multiplier"],
            )
            print(f"  -> Risk Plan  : {plan['side']} @ {plan['entry']} | SL {plan['stop_loss']} ({plan['sl_pips']} pips) | TP {plan['take_profit']} ({plan['tp_pips']} pips)")
            print(f"  -> Sizing     : {plan['lot_size']} lots ({plan['units']:,} units) | Risk: ${plan['risk_usd']} | R:R 1:{plan['rr_ratio']}")
            print(f"  -> Guard Check: {plan['guard_verdict']}")
            if plan["approved"]:
                (Get-Content main.py -Raw).Replace(
                'tid = journal.log_setup(plan, session, out[''regime_note''], level)
                print(f''  -> Logged     : Saved to practice journal as {tid}'')',
                'tid = journal.log_setup(plan, session, out[''regime_note''], level)
                if tid:
                    print(f''  -> Logged     : Saved to practice journal as {tid}'')
                else:
                    print(f''  -> Skipped    : Open paper position already active for {pair}'')'
                ) | Set-Content -Encoding utf8 main.py

    readiness = journal.readiness_report(target_trades=30)
    print("\n" + "-" * 72)
    print(coach.generate_morning_brief(session, scan_summaries, readiness))
    print("=" * 72 + "\n")


if __name__ == "__main__":
    run_desk()
