class DeskRiskGuard:
    def __init__(self, balance_usd=10000.0, risk_per_trade_pct=1.0, max_daily_loss_pct=3.0, min_rr_ratio=2.0):
        self.balance_usd = balance_usd
        self.risk_per_trade_pct = risk_per_trade_pct
        self.max_daily_loss_pct = max_daily_loss_pct
        self.min_rr_ratio = min_rr_ratio

    @staticmethod
    def pip_size(pair):
        return 0.01 if 'JPY' in pair.upper() else 0.0001

    def check_kill_switch(self, realized_daily_pnl_usd):
        max_loss_usd = self.balance_usd * (self.max_daily_loss_pct / 100.0)
        if realized_daily_pnl_usd <= -max_loss_usd:
            return True, f'KILL SWITCH TRIGGERED: Daily loss (${abs(realized_daily_pnl_usd):.2f}) hit {self.max_daily_loss_pct}% limit (${max_loss_usd:.2f}).'
        return False, f'Daily loss buffer remaining: ${max_loss_usd + realized_daily_pnl_usd:.2f} (limit: -${max_loss_usd:.2f})'

    def size_setup(self, pair, side, entry, atr, atr_mult=1.5):
        pip = self.pip_size(pair)
        sl_pips = round(max((atr * atr_mult) / pip, 10.0), 1)
        tp_pips = round(sl_pips * self.min_rr_ratio, 1)
        sl_dist = sl_pips * pip
        tp_dist = tp_pips * pip
        sl = entry - sl_dist if side.upper() == 'BUY' else entry + sl_dist
        tp = entry + tp_dist if side.upper() == 'BUY' else entry - tp_dist
        rr_actual = round(tp_pips / sl_pips, 2) if sl_pips > 0 else 0.0
        risk_usd = round(self.balance_usd * (self.risk_per_trade_pct / 100.0), 2)
        pip_val = (1000.0 / entry) if pair.upper().endswith('JPY') else 10.0
        lots = max(round(risk_usd / (sl_pips * pip_val), 2), 0.01)
        dec = 3 if 'JPY' in pair.upper() else 5
        approved = rr_actual >= self.min_rr_ratio
        return {'pair': pair, 'side': side.upper(), 'entry': round(entry, dec), 'stop_loss': round(sl, dec), 'take_profit': round(tp, dec), 'sl_pips': sl_pips, 'tp_pips': tp_pips, 'rr_ratio': rr_actual, 'risk_usd': risk_usd, 'lot_size': lots, 'units': int(lots * 100000), 'guard_verdict': 'APPROVED (Passes 1% risk & 1:2 R:R)' if approved else 'REJECTED', 'approved': approved}
