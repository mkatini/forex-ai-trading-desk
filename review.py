"""CLI tool to inspect open paper trades, grade closed outcomes (WIN/LOSS/BE), and check L2 readiness."""
import argparse
import pandas as pd
from core.journal import PracticeJournal


def main():
    parser = argparse.ArgumentParser(description="Review and grade L1 paper trades.")
    parser.add_argument("--close", type=str, help="Trade ID to close (e.g., FX-001)")
    parser.add_argument("--outcome", type=str, choices=["WIN", "LOSS", "BE"], help="Trade outcome: WIN (+2R), LOSS (-1R), or BE ($0)")
    args = parser.parse_args()

    journal = PracticeJournal("data/practice_journal.csv")

    if args.close and args.outcome:
        res = journal.close_trade(args.close, args.outcome)
        print(f"\n[Closed] {res['trade_id']} ({res['pair']}) -> Outcome: {args.outcome} | PnL: ${res['pnl_usd']:+.2f}")

    df = pd.read_csv(journal.path)
    print("\n" + "=" * 72)
    print("FOREX PRACTICE JOURNAL & L2 READINESS AUDIT")
    print("=" * 72)
    if df.empty:
        print("No paper trades logged yet. Run `python main.py` first.")
    else:
        cols = ["trade_id", "pair", "side", "entry", "stop_loss", "take_profit", "rr_ratio", "status", "pnl_usd"]
        print(df[cols].to_string(index=False))

    rep = journal.readiness_report(target_trades=30)
    print("\n" + "-" * 72)
    print(f"Closed Trades : {rep['closed_trades']}/{rep['target_trades']} ({rep['remaining_to_l2']} remaining to unlock L2)")
    print(f"Open Trades   : {rep['open_trades']}")
    print(f"Win Rate      : {rep['win_rate_pct']}% | Net Paper PnL: ${rep['net_paper_pnl_usd']:+.2f}")
    print(f"L2 Status     : {'UNLOCKED' if rep['l2_unlocked'] else 'LOCKED (Complete 30 profitable paper trades first)'}")
    print("=" * 72 + "\n")


if __name__ == "__main__":
    main()
