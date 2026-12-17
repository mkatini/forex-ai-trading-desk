import os
import time
from dotenv import load_dotenv

load_dotenv()

try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None


class MT5DemoBroker:
    def __init__(
        self,
        login: str | None = None,
        password: str | None = None,
        server: str | None = None,
        path: str | None = None,
        symbol_suffix: str = "m",
    ):
        raw_login = (login if login is not None else os.getenv("MT5_LOGIN", "")).strip()
        self.login = int(raw_login) if raw_login.isdigit() else 0
        self.password = (password if password is not None else os.getenv("MT5_PASSWORD", "")).strip()
        self.server = (server if server is not None else os.getenv("MT5_SERVER", "")).strip()
        self.path = (path if path is not None else os.getenv("MT5_PATH", r"C:\Program Files\MetaTrader 5\terminal64.exe")).strip()
        self.symbol_suffix = symbol_suffix
        self.connected = False

    def is_configured(self) -> bool:
        return (
            mt5 is not None
            and self.login > 0
            and self.login != 123456789
            and bool(self.password)
            and self.password != "your_mt5_trading_password"
            and bool(self.server)
        )

    def to_mt5_symbol(self, pair: str) -> str:
        base = pair.upper().replace("/", "").strip()
        return f"{base}{self.symbol_suffix}"

    def connect(self) -> tuple[bool, str]:
        if mt5 is None:
            return False, "MetaTrader5 package not installed."
        if not self.is_configured():
            return False, "MT5 credentials not configured in .env."

        ok = mt5.initialize(path=self.path, login=self.login, password=self.password, server=self.server)
        if not ok:
            return False, f"MT5 initialize() failed: {mt5.last_error()}"

        info = mt5.account_info()
        if info is None:
            mt5.shutdown()
            return False, "Could not read MT5 account info."

        if info.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            mt5.shutdown()
            return False, "SAFETY BLOCK: Connected account is NOT a Demo account!"

        self.connected = True
        return True, f"Connected to {info.server} (Demo Login #{info.login})"

    def shutdown(self) -> None:
        if mt5 is not None and self.connected:
            mt5.shutdown()
            self.connected = False

    def get_account_summary(self) -> dict:
        info = mt5.account_info()
        return {
            "login": info.login,
            "server": info.server,
            "currency": info.currency,
            "balance": float(info.balance),
            "equity": float(info.equity),
            "free_margin": float(info.margin_free),
        }

    def resolve_symbol(self, pair: str) -> str:
        candidate = self.to_mt5_symbol(pair)
        if mt5.symbol_info(candidate) is not None:
            mt5.symbol_select(candidate, True)
            return candidate
        plain = pair.upper().replace("/", "").strip()
        if mt5.symbol_info(plain) is not None:
            mt5.symbol_select(plain, True)
            return plain
        raise ValueError(f"Symbol {candidate} (or {plain}) not found in MT5 Market Watch.")

    def _wait_for_tick(self, symbol: str, retries: int = 10, delay: float = 0.25):
        for _ in range(retries):
            tick = mt5.symbol_info_tick(symbol)
            if tick is not None and float(tick.bid) > 0 and float(tick.ask) > 0:
                return tick
            time.sleep(delay)
        raise RuntimeError(f"No live non-zero tick received for {symbol} in Market Watch.")

    def get_live_spread_pips(self, pair: str) -> dict:
        symbol = self.resolve_symbol(pair)
        tick = self._wait_for_tick(symbol)
        pip = 0.01 if "JPY" in symbol else 0.0001
        spread_pips = round((tick.ask - tick.bid) / pip, 2)
        return {"symbol": symbol, "bid": float(tick.bid), "ask": float(tick.ask), "spread_pips": spread_pips}

    def place_market_order(self, plan: dict) -> dict:
        symbol = self.resolve_symbol(plan["pair"])
        tick = self._wait_for_tick(symbol)
        is_buy = plan["side"].upper() == "BUY"
        order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL
        price = float(tick.ask) if is_buy else float(tick.bid)
        decimals = 3 if "JPY" in symbol else 5

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(plan["lot_size"]),
            "type": order_type,
            "price": price,
            "sl": round(float(plan["stop_loss"]), decimals),
            "tp": round(float(plan["take_profit"]), decimals),
            "deviation": 20,
            "magic": 202612,
            "comment": "ForexAIDesk L2 Demo",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            code = getattr(result, "retcode", "None")
            comment = getattr(result, "comment", "Unknown error")
            raise RuntimeError(f"MT5 order_send failed (retcode={code}): {comment}")

        return {
            "order_id": result.order,
            "deal_id": result.deal,
            "price": float(result.price),
            "volume": float(result.volume),
            "symbol": symbol,
        }
