import os
import yaml
import pandas as pd
from dotenv import load_dotenv
from core.market_data import fetch_forex_candles
from core.risk_guard import DeskRiskGuard
from core.backtester import ForexBacktester

load_dotenv()


def run_backtest():
    with open("config/desk_config.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    st = cfg["strategy"]
    results = []
    print("\n" + "=" * 78)
    print("FOREX AI TRADING DESK - 60-DAY BABYPIPS STRATEGY BACKTEST (1H CANDLES)")
    print("=" * 78)

    for pair in cfg["markets"]["pairs"]:
        df = fetch_forex_candles(pair, cfg["markets"]["timeframe"], cfg["markets"]["lookback_period"])
        if df.empty or len(df) < 60:
            continue
        guard = DeskRiskGuard(
            cfg["account"]["starting_balance_usd"],
            cfg["account"]["risk_per_trade_pct"],
            cfg["account"]["max_daily_loss_pct"],
            cfg["account"]["min_rr_ratio"],
        )
        bt = ForexBacktester(guard, st["fast_ema"], st["slow_ema"], st["rsi_period"], st["atr_period"], st["atr_sl_multiplier"])
        results.append(bt.run_pair(pair, df))

    res_df = pd.DataFrame(results)
    print(res_df.to_string(index=False))

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = (
                "Review these 60-day paper Forex backtest results (1% risk, 1:2 R:R, 20/50 EMA + RSI 14) "
                "in 4 concise educational bullet points for a BabyPips student:\n"
                f"{res_df.to_dict(orient='records')}"
            )
            resp = client.models.generate_content(model=cfg["desk"]["gemini_model"], contents=prompt)
            print("\n" + "-" * 78 + "\n" + resp.text.strip())
        except Exception as exc:
            print(f"\n(Gemini study note skipped: {exc})")

    print("=" * 78 + "\n")


if __name__ == "__main__":
    run_backtest()
