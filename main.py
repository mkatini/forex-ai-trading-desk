import yaml
from core.market_data import get_active_session, fetch_forex_candles
from core.risk_guard import DeskRiskGuard
from core.journal import PracticeJournal
from core.mt5_broker import MT5DemoBroker
from agents.desk_crew import RegimeScoutAgent, GeminiDeskCoachAgent


def load_config(path="config/desk_config.yaml"):
    with open(path, "r", encoding="utf-8-sig") as f:
        return yaml.safe_load(f)


def run_desk():
    cfg = load_config()
    level = cfg["desk"]["autonomy_level"]
    max_spread = float(cfg["desk"].get("max_spread_pips", 2.5))
    suffix = str(cfg["desk"].get("symbol_suffix", "m"))
    session = get_active_session()

    broker = MT5DemoBroker(symbol_suffix=suffix)
    balance = float(cfg["account"]["starting_balance_usd"])
    mt5_ready = False

    if level == "L2_CONFIRM":
        ok, msg = broker.connect()
        if ok:
            acct = broker.get_account_summary()
            balance = acct["equity"]
            mt5_ready = True
            print(f"[MT5 Connected] {msg} | Equity: ${balance:,.2f}")
        else:
            print(f"[Info] {msg} -> Running in L1_PAPER mode.")
            level = "L1_PAPER"

    try:
        guard = DeskRiskGuard(
            balance_usd=balance,
            risk_per_trade_pct=cfg["account"]["risk_per_trade_pct"],
            max_daily_loss_pct=cfg["account"]["max_daily_loss_pct"],
            min_rr_ratio=cfg["account"]["min_rr_ratio"],
        )
        scout = RegimeScoutAgent()
        coach = GeminiDeskCoachAgent(model_name=cfg["desk"]["gemini_model"])
        journal = PracticeJournal("data/practice_journal.csv")

        print("\n" + "=" * 74)
        print(f"FOREX AI TRADING DESK | Mode: {level} | Balance: ${balance:,.2f} | {session}")
        print("=" * 74)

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
                entry_price = scout_out["close"]
                if mt5_ready:
                    quote = broker.get_live_spread_pips(pair)
                    print(f"  -> MT5 Quote  : {quote['symbol']} Bid {quote['bid']} / Ask {quote['ask']} (Spread: {quote['spread_pips']} pips)")
                    if quote["spread_pips"] > max_spread:
                        print(f"  -> Guard Block: Spread {quote['spread_pips']} pips exceeds max {max_spread} pips. Skipping.")
                        continue
                    entry_price = quote["ask"] if scout_out["bias"] == "BUY" else quote["bid"]

                plan = guard.size_setup(
                    pair=pair,
                    side=scout_out["bias"],
                    entry=entry_price,
                    atr=scout_out["atr"],
                    atr_mult=strat_cfg["atr_sl_multiplier"],
                )
                print(f"  -> Risk Plan  : {plan['side']} @ {plan['entry']} | SL {plan['stop_loss']} ({plan['sl_pips']} pips) | TP {plan['take_profit']} ({plan['tp_pips']} pips)")
                print(f"  -> Sizing     : {plan['lot_size']} lots ({plan['units']:,} units) | Risk: ${plan['risk_usd']} | R:R 1:{plan['rr_ratio']}")
                print(f"  -> Guard Check: {plan['guard_verdict']}")

                if not plan["approved"]:
                    continue

                if level == "L2_CONFIRM" and mt5_ready:
                    confirm = input(f"  >> [L2 CONFIRM] Send {plan['side']} {plan['lot_size']} lots {pair} to Exness MT5 Demo? [y/N]: ").strip().lower()
                    if confirm == "y":
                        fill = broker.place_market_order(plan)
                        print(f"  -> MT5 Fill   : Order #{fill['order_id']} ({fill['symbol']}) @ {fill['price']}")
                        tid = journal.log_setup(plan, session=session, regime_note=scout_out["regime_note"], level="L2_MT5_DEMO")
                        print(f"  -> Logged     : Saved to journal as {tid}")
                    else:
                        print("  -> Cancelled  : Operator declined L2 execution.")
                else:
                    tid = journal.log_setup(plan, session=session, regime_note=scout_out["regime_note"], level="L1_PAPER")
                    if tid:
                        print(f"  -> Logged     : Saved to practice journal as {tid}")
                    else:
                        print(f"  -> Skipped    : Open paper position already active for {pair}")

        readiness = journal.readiness_report(target_trades=30)
        print("\n" + "-" * 74)
        print(coach.generate_morning_brief(session, scan_summaries, readiness))
        print("=" * 74 + "\n")
    finally:
        broker.shutdown()


if __name__ == "__main__":
    run_desk()
