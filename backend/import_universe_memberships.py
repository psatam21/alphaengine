"""
Import captured universe membership into SQLite.

CSV columns:
  universe_id,effective_date,symbol

Example:
  NIFTY_500,2023-01-01,RELIANCE
"""
import csv
import sqlite3
import sys
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "alphaengine.db"


def ensure_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS universe_memberships (
            universe_id TEXT NOT NULL,
            effective_date TEXT NOT NULL,
            symbol TEXT NOT NULL,
            PRIMARY KEY (universe_id, effective_date, symbol)
        )
    """)


def import_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [
            (
                row["universe_id"].strip(),
                row["effective_date"].strip(),
                row["symbol"].strip().upper(),
            )
            for row in csv.DictReader(f)
            if row.get("universe_id") and row.get("effective_date") and row.get("symbol")
        ]
    conn = sqlite3.connect(DB_PATH)
    try:
        ensure_table(conn)
        conn.executemany(
            """
            INSERT OR REPLACE INTO universe_memberships
              (universe_id, effective_date, symbol)
            VALUES (?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    finally:
        conn.close()
    return len(rows)


def main():
    if len(sys.argv) != 2:
        print("Usage: python backend/import_universe_memberships.py path\\to\\membership.csv")
        return 1
    count = import_csv(sys.argv[1])
    print(f"Imported {count} universe membership rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
