"""Multi-agent Forex desk coordinator (Technical Scout + Risk Guard + Gemini Coach)."""
import os
import pandas as pd
from dotenv import load_dotenv
from ta.trend import EMAIndicator
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

load_dotenv()


class RegimeScoutAgent:
    """Agent 1: Evaluates trend regime, momentum, and ATR volatility on closed candles."""

    def analyze(self, df: pd.DataFrame, fast_ema: int = 20, slow_ema: int = 50, rsi_p: int = 14, atr_p: int = 14) -> dict:
        data = df.copy()
        data["ema_fast"] = EMAIndicator(close=data["close"], window=fast_ema).ema_indicator()
        data["ema_slow"] = EMAIndicator(close=data["close"], window=slow_ema).ema_indicator()
        data["rsi"] = RSIIndicator(close=data["close"], window=rsi_p).rsi()
        data["atr"] = AverageTrueRange(
            high=data["high"], low=data["low"], close=data["close"], window=atr_p
        ).average_true_range()

        last = data.iloc[-2]
        price = float(last["close"])
        ef = float(last["ema_fast"])
        es = float(last["ema_slow"])
        rsi = float(last["rsi"])
        atr = float(last["atr"])

        if ef > es and 52 <= rsi <= 68:
            bias = "BUY"
            note = f"Bullish trend ({fast_ema} EMA > {slow_ema} EMA) with healthy RSI ({rsi:.1f})"
        elif ef < es and 32 <= rsi <= 48:
            bias = "SELL"
            note = f"Bearish trend ({fast_ema} EMA < {slow_ema} EMA) with bearish RSI ({rsi:.1f})"
        else:
            bias = "WAIT"
            note = f"No clean trend-momentum alignment (EMA fast={ef:.5f}, slow={es:.5f}, RSI={rsi:.1f})"

        return {
            "bias": bias,
            "close": price,
            "ema_fast": round(ef, 5),
            "ema_slow": round(es, 5),
            "rsi": round(rsi, 1),
            "atr": round(atr, 5),
            "regime_note": note,
        }


class GeminiDeskCoachAgent:
    """Agent 4: Uses Google Gemini (with offline fallback) to write a BabyPips-aligned morning brief."""

    def __init__(self, model_name: str = "gemini-3.5-flash-lite"):
        self.model_name = model_name
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()

    def generate_morning_brief(self, session: str, scan_summaries: list[dict], readiness: dict) -> str:
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            return self._offline_brief(session, scan_summaries, readiness)

        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            prompt = (
                "You are the Scribe & BabyPips Coach on a Level-1 Paper Forex Trading Desk. "
                "Summarize the scan below in 6 crisp bullet points for a student learning Forex: "
                "1) Active session liquidity note, 2) Pair-by-pair trend/RSI takeaway, "
                "3) Risk-rule reminder (1% risk, 1:2 R:R), and 4) Progress toward the 30-trade L1 gate. "
                "Do not give financial advice or guarantee profits.\n\n"
                f"Session: {session}\nReadiness: {readiness}\nScans: {scan_summaries}"
            )
            resp = client.models.generate_content(model=self.model_name, contents=prompt)
            return resp.text.strip()
        except Exception as exc:
            return self._offline_brief(session, scan_summaries, readiness) + f"\n(Gemini fallback note: {exc})"

    @staticmethod
    def _offline_brief(session: str, scan_summaries: list[dict], readiness: dict) -> str:
        lines = [
            f"[OFFLINE DESK COACH BRIEF | {session}]",
            f"- L1 Paper Progress: {readiness['logged_trades']}/{readiness['target_trades']} practice trades logged ({readiness['remaining_to_l2']} remaining before L2 unlock).",
        ]
        for s in scan_summaries:
            lines.append(f"- {s['pair']}: Bias={s['bias']} @ {s['close']} | {s['regime_note']}")
        lines.append("- BabyPips Rule Check: Never move a stop-loss wider after entry, and check economic calendars for CPI/NFP/FOMC before London-NY overlap.")
        return "\n".join(lines)
