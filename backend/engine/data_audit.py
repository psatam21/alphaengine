"""Small DB coverage audit for data completeness checks."""
import os
import sqlite3
from pathlib import Path


DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).resolve().parents[1] / "alphaengine.db"))


def get_data_audit():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        one = lambda sql: conn.execute(sql).fetchone()[0]
        industry_rows = conn.execute(
            "SELECT COALESCE(industry_type, 'missing') AS industry_type, COUNT(*) AS count "
            "FROM scrips GROUP BY COALESCE(industry_type, 'missing')"
        ).fetchall()
        latest_date = one("SELECT MAX(date) FROM daily_prices")
        industry_mapped = one("SELECT COUNT(*) FROM scrips WHERE industry_type IS NOT NULL AND industry_type != ''")
        universe_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='universe_memberships'"
        ).fetchone()
        universe_rows = []
        if universe_table:
            universe_rows = conn.execute(
                "SELECT universe_id, effective_date, COUNT(*) AS count "
                "FROM universe_memberships GROUP BY universe_id, effective_date "
                "ORDER BY universe_id, effective_date"
            ).fetchall()
        return {
            "scrips": one("SELECT COUNT(*) FROM scrips"),
            "price_symbols": one("SELECT COUNT(DISTINCT symbol) FROM daily_prices"),
            "daily_metric_symbols": one("SELECT COUNT(DISTINCT symbol) FROM daily_metrics"),
            "quarterly_metric_symbols": one("SELECT COUNT(DISTINCT symbol) FROM quarterly_metrics"),
            "positive_free_float_market_cap_rows": one(
                "SELECT COUNT(*) FROM daily_prices WHERE free_float_market_cap IS NOT NULL AND free_float_market_cap > 0"
            ),
            "positive_free_float_market_cap_symbols": one(
                "SELECT COUNT(DISTINCT symbol) FROM daily_prices WHERE free_float_market_cap IS NOT NULL AND free_float_market_cap > 0"
            ),
            "latest_price_date": latest_date,
            "industry_mapped_symbols": industry_mapped,
            "industry_type_counts": [dict(row) for row in industry_rows],
            "universe_memberships": [dict(row) for row in universe_rows],
            "parity_warnings": [
                "free_float_market_cap is empty; FF/MKTCAP ranking is unavailable until loaded.",
                "industry_type is missing; financial/non-financial filters are unavailable until mapped.",
                "If universe_memberships is empty, INDEX runs use metric-covered symbols instead of exact index membership.",
            ],
        }
    finally:
        conn.close()
