"""
AlphaEngine — Daily EOD price updater.

Fetches recent daily OHLCV from Yahoo Finance for every symbol that has traded
in the DB within the last ~45 days, and upserts into daily_prices. Idempotent:
re-running a day overwrites the same rows. Run daily after market close (IST).

Usage: python scripts/update_prices.py [--days 7]
"""
import argparse
import os
import sqlite3
import sys
import time
from pathlib import Path

import pandas as pd
import yfinance as yf

DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).resolve().parents[1] / "alphaengine.db"))
BATCH = 50  # yfinance multi-ticker batch size


def active_symbols(conn) -> list:
    """Symbols with a price row in the recent past — skips delisted scrips."""
    rows = conn.execute(
        "SELECT DISTINCT symbol FROM daily_prices WHERE date >= date('now', '-45 days')"
    ).fetchall()
    return [r[0] for r in rows]


def upsert_prices(conn, symbol: str, df: pd.DataFrame) -> int:
    n = 0
    for dt, row in df.iterrows():
        if pd.isna(row.get("Close")):
            continue
        conn.execute(
            """INSERT INTO daily_prices (symbol, date, open, high, low, close, volume)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(symbol, date) DO UPDATE SET
                 open=excluded.open, high=excluded.high, low=excluded.low,
                 close=excluded.close, volume=excluded.volume""",
            (symbol, dt.strftime("%Y-%m-%d"),
             float(row["Open"]), float(row["High"]), float(row["Low"]),
             float(row["Close"]), int(row["Volume"] or 0)),
        )
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7, help="lookback window to fetch")
    args = ap.parse_args()

    conn = sqlite3.connect(DB_PATH)
    symbols = active_symbols(conn)
    print(f"Updating {len(symbols)} active symbols, last {args.days} days")

    total, failed = 0, []
    for i in range(0, len(symbols), BATCH):
        chunk = symbols[i:i + BATCH]
        tickers = [f"{s}.NS" for s in chunk]
        try:
            data = yf.download(tickers, period=f"{args.days}d", group_by="ticker",
                               auto_adjust=False, progress=False, threads=True)
        except Exception as e:
            print(f"  batch {i // BATCH} failed: {e}", file=sys.stderr)
            failed.extend(chunk)
            continue
        for sym, tk in zip(chunk, tickers):
            try:
                df = data[tk] if len(chunk) > 1 else data
                total += upsert_prices(conn, sym, df.dropna(how="all"))
            except (KeyError, TypeError):
                failed.append(sym)
        conn.commit()
        time.sleep(1)  # be polite
        print(f"  {min(i + BATCH, len(symbols))}/{len(symbols)} done, {total} rows")

    # Index prices (Nifty benchmarks)
    for idx_name, yf_sym in [("NIFTY_50", "^NSEI"), ("NIFTY_500", "^CRSLDX")]:
        try:
            df = yf.download(yf_sym, period=f"{args.days}d", auto_adjust=False, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            for dt, row in df.iterrows():
                if pd.isna(row.get("Close")):
                    continue
                conn.execute(
                    """INSERT INTO index_prices (index_name, date, open, high, low, close)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT(index_name, date) DO UPDATE SET
                         open=excluded.open, high=excluded.high, low=excluded.low, close=excluded.close""",
                    (idx_name, dt.strftime("%Y-%m-%d"),
                     float(row["Open"]), float(row["High"]), float(row["Low"]), float(row["Close"])),
                )
            conn.commit()
            print(f"  index {idx_name}: {len(df)} rows")
        except Exception as e:
            print(f"  index {idx_name} failed: {e}", file=sys.stderr)

    conn.close()
    print(f"Done. {total} price rows upserted. {len(failed)} symbols failed: {failed[:10]}")


if __name__ == "__main__":
    main()
