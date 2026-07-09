"""
AlphaEngine — Weekly fundamentals updater.

Pulls current-snapshot fundamentals from Yahoo Finance (Ticker.info) and
appends them as of today into daily_metrics / quarterly_metrics. Snapshots
accumulate into point-in-time history going forward. Idempotent per day.

Run weekly (fundamentals change on quarterly results).

Usage: python scripts/update_fundamentals.py [--limit N]
"""
import argparse
import os
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import yfinance as yf

DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).resolve().parents[1] / "alphaengine.db"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="limit symbols (testing)")
    args = ap.parse_args()

    conn = sqlite3.connect(DB_PATH)
    symbols = [r[0] for r in conn.execute(
        "SELECT DISTINCT symbol FROM daily_prices WHERE date >= date('now', '-45 days')"
    ).fetchall()]
    if args.limit:
        symbols = symbols[:args.limit]
    today = date.today().isoformat()
    print(f"Fetching fundamentals for {len(symbols)} symbols as of {today}")

    ok, failed = 0, 0
    for i, sym in enumerate(symbols):
        try:
            info = yf.Ticker(f"{sym}.NS").info
            conn.execute(
                """INSERT INTO daily_metrics (symbol, date, pe_ratio, pb_ratio, volume, ev_to_ebitda)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(symbol, date) DO UPDATE SET
                     pe_ratio=excluded.pe_ratio, pb_ratio=excluded.pb_ratio,
                     ev_to_ebitda=excluded.ev_to_ebitda""",
                (sym, today, info.get("trailingPE"), info.get("priceToBook"),
                 info.get("volume"), info.get("enterpriseToEbitda")),
            )
            conn.execute(
                """INSERT INTO quarterly_metrics (symbol, date, profit_margin, net_income,
                     operating_margin, eps, debt_to_equity, ebitda)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(symbol, date) DO UPDATE SET
                     profit_margin=excluded.profit_margin, net_income=excluded.net_income,
                     operating_margin=excluded.operating_margin, eps=excluded.eps,
                     debt_to_equity=excluded.debt_to_equity, ebitda=excluded.ebitda""",
                (sym, today, info.get("profitMargins"), info.get("netIncomeToCommon"),
                 info.get("operatingMargins"), info.get("trailingEps"),
                 info.get("debtToEquity"), info.get("ebitda")),
            )
            ok += 1
        except Exception as e:
            failed += 1
            if failed <= 5:
                print(f"  {sym} failed: {e}", file=sys.stderr)
        if i % 50 == 49:
            conn.commit()
            print(f"  {i + 1}/{len(symbols)} ({ok} ok)")
        time.sleep(0.5)  # be polite to Yahoo

    conn.commit()
    conn.close()
    print(f"Done. {ok} updated, {failed} failed.")


if __name__ == "__main__":
    main()
