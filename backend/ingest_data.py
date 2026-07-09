"""
AlphaEngine — Unified Data Ingestion Script (Optimized)
Correctly reads each Excel workbook ONCE, then iterates sheets from the in-memory 
object. Batch-inserts in 50K row chunks to SQLite.
"""
import os
import glob
import sqlite3
import pandas as pd
from datetime import datetime

DB_PATH = "backend/alphaengine.db"

REF_DIR = r"C:\Users\satam\OneDrive - BITSoM\Nivesh\data\reference"
SNAPSHOTS_DIR = r"C:\Users\satam\OneDrive - BITSoM\Nivesh\snapshots\canonical"

QUARTERLY_RESULTS_PATH   = os.path.join(REF_DIR, "Nifty 500 Quarterly results.xlsx")
REMOVED_QUARTERLY_PATH   = os.path.join(REF_DIR, "Nifty 500 Removed Stocks Quarterly Results.xlsx")
DAILY_VALUATIONS_PATH    = os.path.join(REF_DIR, "Nifty 500 Stock Daily data.xlsx")
REMOVED_DAILY_PATH       = os.path.join(REF_DIR, "Nifty 500 Removed Stocks Daily Data.xlsx")

INDEX_SHEETS = {'Index', 'Company Details', 'Sheet1', 'Sheet2', 'Sheet3'}


# ─────────────────────────────────────────────
# 1. DB Setup
# ─────────────────────────────────────────────
def setup_database():
    print(f"Setting up database at {DB_PATH} ...")
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS scrips (
            symbol TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            isin TEXT,
            industry_name TEXT,
            industry_type TEXT
        );
        CREATE TABLE IF NOT EXISTS daily_prices (
            symbol TEXT,
            date   TEXT,
            open   REAL, high REAL, low REAL, close REAL NOT NULL,
            volume INTEGER,
            free_float_market_cap REAL,
            PRIMARY KEY (symbol, date)
        );
        CREATE TABLE IF NOT EXISTS index_prices (
            index_name TEXT,
            date TEXT,
            open REAL, high REAL, low REAL, close REAL NOT NULL,
            PRIMARY KEY (index_name, date)
        );
        CREATE TABLE IF NOT EXISTS daily_metrics (
            symbol TEXT, date TEXT,
            pe_ratio REAL, pb_ratio REAL, volume REAL,
            volatility_90d REAL, beta_adj REAL, ev_to_ebitda REAL,
            PRIMARY KEY (symbol, date)
        );
        CREATE TABLE IF NOT EXISTS quarterly_metrics (
            symbol TEXT, date TEXT,
            profit_margin REAL, net_income REAL, operating_margin REAL,
            eps REAL, debt_to_equity REAL, ebitda REAL,
            PRIMARY KEY (symbol, date)
        );
    """)
    conn.commit()
    conn.close()
    print("  DB schema OK.")


# ─────────────────────────────────────────────
# 2. Ticker Mapping (Bloomberg ID → NSE Symbol)
# ─────────────────────────────────────────────
def build_ticker_mapping():
    """
    Read the 'Company Details' sheet of each Excel workbook once.
    Layout (confirmed from live data inspection):
      Row 1 = header: ID | ID | classification_name | classification_name(BICS,3) | name
      Col 0 = Bloomberg ID  (e.g. '360ONE IS Equity')
      Col 2 = Sector classification
      Col 4 = Company Full Name
    NSE Symbol = first word of Bloomberg ID (e.g. '360ONE').
    """
    print("Building Bloomberg ID -> NSE ticker mapping ...")
    mapping = {}
    for filepath in [DAILY_VALUATIONS_PATH, REMOVED_DAILY_PATH]:
        if not os.path.exists(filepath):
            print(f"  File not found: {filepath}")
            continue
        try:
            xl = pd.ExcelFile(filepath, engine="openpyxl")
            idx_sheet = next((s for s in xl.sheet_names if s in INDEX_SHEETS), None)
            if idx_sheet is None:
                print(f"  No index sheet found in {os.path.basename(filepath)}")
                continue

            raw = xl.parse(idx_sheet, header=None)
            # Drop the blank row 0; row 1 is the header
            # Find the row containing 'ID' in col 0
            hdr_idx = None
            for i, row in raw.iterrows():
                if str(row.iloc[0]).strip().upper() == 'ID':
                    hdr_idx = i
                    break

            if hdr_idx is None:
                print(f"  Could not find header row in {idx_sheet}")
                continue

            # Data starts from next row
            df = raw.iloc[hdr_idx + 1:].reset_index(drop=True)
            df.dropna(how='all', inplace=True)

            for _, row in df.iterrows():
                bb_id = str(row.iloc[0]).strip()   # e.g. '360ONE IS Equity'
                name  = str(row.iloc[4]).strip()   # Company full name
                if not bb_id or bb_id == 'nan':
                    continue
                # NSE symbol = first word of Bloomberg ID
                symbol = bb_id.split()[0].upper()
                sector = str(row.iloc[2]).strip() if len(row) > 2 else ''
                mapping[bb_id] = {
                    "symbol": symbol,
                    "name": name,
                    "sector": sector
                }

            print(f"  {os.path.basename(filepath)}: mapped {len(mapping)} entries so far.")
        except Exception as e:
            print(f"  Error reading {os.path.basename(filepath)}: {e}")

    print(f"Total mappings: {len(mapping)}")
    return mapping


# ─────────────────────────────────────────────
# 3. Excel Metrics Ingestion  (KEY FIX: open each workbook ONCE)
# ─────────────────────────────────────────────
def _to_date_str(val):
    if pd.isna(val):
        return None
    if hasattr(val, 'strftime'):
        return val.strftime("%Y-%m-%d")
    return str(val).split()[0].strip()


def ingest_quarterly_metrics(ticker_map):
    conn = sqlite3.connect(DB_PATH)
    for filepath in [QUARTERLY_RESULTS_PATH, REMOVED_QUARTERLY_PATH]:
        if not os.path.exists(filepath):
            print(f"  Quarterly file not found: {filepath}")
            continue
        fname = os.path.basename(filepath)
        print(f"\nOpening quarterly workbook: {fname} ...")
        xl = pd.ExcelFile(filepath, engine="openpyxl")
        stock_sheets = [s for s in xl.sheet_names if s not in INDEX_SHEETS]
        print(f"  {len(stock_sheets)} stock sheets found.")

        batch = []
        for idx, sheet_name in enumerate(stock_sheets, 1):
            mapped  = ticker_map.get(sheet_name)
            symbol  = mapped["symbol"] if mapped else sheet_name.split()[0].upper()
            name    = mapped["name"]   if mapped else symbol

            try:
                df = xl.parse(sheet_name, header=5)
                if df.empty:
                    continue

                # Normalise column names
                df.columns = df.columns.astype(str).str.strip()
                date_col = next((c for c in df.columns if 'date' in c.lower() or c == 'Dates'), None)
                if date_col is None:
                    continue

                conn.execute(
                    "INSERT OR IGNORE INTO scrips (symbol, name, industry_type) VALUES (?,?,?)",
                    (symbol, name, '1')
                )

                for _, row in df.iterrows():
                    dt = _to_date_str(row.get(date_col))
                    if dt is None:
                        continue
                    batch.append((
                        symbol, dt,
                        row.get('PROF_MARGIN'),  row.get('NET_INCOME'),
                        row.get('OPER_MARGIN'),  row.get('TRAIL_12M_EPS'),
                        row.get('TOT_DEBT_TO_TOT_EQY'), row.get('EBITDA')
                    ))

                if len(batch) >= 50_000:
                    conn.executemany("""
                        INSERT INTO quarterly_metrics
                            (symbol,date,profit_margin,net_income,operating_margin,eps,debt_to_equity,ebitda)
                        VALUES (?,?,?,?,?,?,?,?)
                        ON CONFLICT(symbol,date) DO UPDATE SET
                            profit_margin=excluded.profit_margin,
                            net_income=excluded.net_income,
                            operating_margin=excluded.operating_margin,
                            eps=excluded.eps, debt_to_equity=excluded.debt_to_equity,
                            ebitda=excluded.ebitda
                    """, batch)
                    conn.commit()
                    batch = []

            except Exception as e:
                print(f"  Error reading {sheet_name}: {e}")

            if idx % 100 == 0:
                print(f"  Processed {idx}/{len(stock_sheets)} quarterly sheets ...")

        if batch:
            conn.executemany("""
                INSERT INTO quarterly_metrics
                    (symbol,date,profit_margin,net_income,operating_margin,eps,debt_to_equity,ebitda)
                VALUES (?,?,?,?,?,?,?,?)
                ON CONFLICT(symbol,date) DO UPDATE SET
                    profit_margin=excluded.profit_margin,
                    net_income=excluded.net_income,
                    operating_margin=excluded.operating_margin,
                    eps=excluded.eps, debt_to_equity=excluded.debt_to_equity,
                    ebitda=excluded.ebitda
            """, batch)
            conn.commit()

        print(f"  Done: {fname}")
    conn.close()
    print("Quarterly metrics ingestion complete.")


def ingest_daily_metrics(ticker_map):
    conn = sqlite3.connect(DB_PATH)
    for filepath in [DAILY_VALUATIONS_PATH, REMOVED_DAILY_PATH]:
        if not os.path.exists(filepath):
            print(f"  Daily metrics file not found: {filepath}")
            continue
        fname = os.path.basename(filepath)
        print(f"\nOpening daily metrics workbook: {fname} ...")
        xl = pd.ExcelFile(filepath, engine="openpyxl")
        stock_sheets = [s for s in xl.sheet_names if s not in INDEX_SHEETS]
        print(f"  {len(stock_sheets)} stock sheets found.")

        batch = []
        for idx, sheet_name in enumerate(stock_sheets, 1):
            mapped = ticker_map.get(sheet_name)
            symbol = mapped["symbol"] if mapped else sheet_name.split()[0].upper()

            try:
                df = xl.parse(sheet_name, header=5)
                if df.empty:
                    continue

                df.columns = df.columns.astype(str).str.strip()
                date_col = next((c for c in df.columns if 'date' in c.lower() or c == 'Dates'), None)
                if date_col is None:
                    continue

                for _, row in df.iterrows():
                    dt = _to_date_str(row.get(date_col))
                    if dt is None:
                        continue
                    batch.append((
                        symbol, dt,
                        row.get('PE_RATIO'),           row.get('PX_TO_BOOK_RATIO'),
                        row.get('PX_VOLUME'),           row.get('VOLATILITY_90D'),
                        row.get('BETA_ADJ_OVERRIDABLE'), row.get('EV_TO_T12M_EBITDA')
                    ))

                if len(batch) >= 50_000:
                    conn.executemany("""
                        INSERT INTO daily_metrics
                            (symbol,date,pe_ratio,pb_ratio,volume,volatility_90d,beta_adj,ev_to_ebitda)
                        VALUES (?,?,?,?,?,?,?,?)
                        ON CONFLICT(symbol,date) DO UPDATE SET
                            pe_ratio=excluded.pe_ratio, pb_ratio=excluded.pb_ratio,
                            volume=excluded.volume, volatility_90d=excluded.volatility_90d,
                            beta_adj=excluded.beta_adj, ev_to_ebitda=excluded.ev_to_ebitda
                    """, batch)
                    conn.commit()
                    batch = []

            except Exception as e:
                print(f"  Error reading sheet {sheet_name}: {e}")

            if idx % 100 == 0:
                print(f"  Processed {idx}/{len(stock_sheets)} daily metrics sheets ...")

        if batch:
            conn.executemany("""
                INSERT INTO daily_metrics
                    (symbol,date,pe_ratio,pb_ratio,volume,volatility_90d,beta_adj,ev_to_ebitda)
                VALUES (?,?,?,?,?,?,?,?)
                ON CONFLICT(symbol,date) DO UPDATE SET
                    pe_ratio=excluded.pe_ratio, pb_ratio=excluded.pb_ratio,
                    volume=excluded.volume, volatility_90d=excluded.volatility_90d,
                    beta_adj=excluded.beta_adj, ev_to_ebitda=excluded.ev_to_ebitda
            """, batch)
            conn.commit()

        print(f"  Done: {fname}")
    conn.close()
    print("Daily metrics ingestion complete.")


# ─────────────────────────────────────────────
# 4. Parquet Price Ingestion
# ─────────────────────────────────────────────
def ingest_parquet_prices():
    print("\nIngesting prices from Parquet snapshot store ...")
    conn = sqlite3.connect(DB_PATH)

    # ── Equities ──
    eod_files = sorted(glob.glob(os.path.join(SNAPSHOTS_DIR, "eod", "*.parquet")))
    print(f"  Found {len(eod_files)} EOD price partitions.")
    for filepath in eod_files:
        print(f"  Reading: {os.path.basename(filepath)} ...", flush=True)
        try:
            df = pd.read_parquet(filepath)
        except Exception as e:
            print(f"    Parquet read error: {e}")
            continue

        # Upsert scrip names (INSERT OR IGNORE to avoid conflicts on symbol PK)
        syms = df[['symbol']].drop_duplicates()
        for _, r in syms.iterrows():
            conn.execute(
                "INSERT OR IGNORE INTO scrips(symbol,name) VALUES(?,?)",
                (str(r['symbol']).strip(), str(r['symbol']).strip())
            )
        conn.commit()

        # Batch price insert
        batch = []
        for _, row in df.iterrows():
            dt = row['date']
            dt_str = dt.strftime("%Y-%m-%d") if hasattr(dt, 'strftime') else str(dt).split()[0]
            batch.append((
                str(row['symbol']).strip(), dt_str,
                row.get('open'), row.get('high'), row.get('low'), row.get('close'),
                int(row['volume']) if pd.notna(row.get('volume')) else None,
                None
            ))
            if len(batch) >= 50_000:
                conn.executemany("""
                    INSERT INTO daily_prices(symbol,date,open,high,low,close,volume,free_float_market_cap)
                    VALUES(?,?,?,?,?,?,?,?)
                    ON CONFLICT(symbol,date) DO UPDATE SET
                        open=excluded.open, high=excluded.high,
                        low=excluded.low, close=excluded.close, volume=excluded.volume
                """, batch)
                conn.commit()
                batch = []
        if batch:
            conn.executemany("""
                INSERT INTO daily_prices(symbol,date,open,high,low,close,volume,free_float_market_cap)
                VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(symbol,date) DO UPDATE SET
                    open=excluded.open, high=excluded.high,
                    low=excluded.low, close=excluded.close, volume=excluded.volume
            """, batch)
            conn.commit()
        print(f"    Inserted {len(df)} rows.")

    # ── Indices ──
    idx_files = sorted(glob.glob(os.path.join(SNAPSHOTS_DIR, "index_eod", "*.parquet")))
    print(f"\n  Found {len(idx_files)} index price partitions.")
    for filepath in idx_files:
        print(f"  Reading: {os.path.basename(filepath)} ...", flush=True)
        try:
            df = pd.read_parquet(filepath)
        except Exception as e:
            print(f"    Parquet read error: {e}")
            continue

        batch = []
        for _, row in df.iterrows():
            dt = row['date']
            dt_str = dt.strftime("%Y-%m-%d") if hasattr(dt, 'strftime') else str(dt).split()[0]
            batch.append((
                str(row.get('index_name', row.get('symbol', 'UNKNOWN'))).strip().upper(),
                dt_str,
                row.get('open'), row.get('high'), row.get('low'), row.get('close')
            ))
        if batch:
            conn.executemany("""
                INSERT INTO index_prices(index_name,date,open,high,low,close)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(index_name,date) DO UPDATE SET
                    open=excluded.open, high=excluded.high,
                    low=excluded.low, close=excluded.close
            """, batch)
            conn.commit()
        print(f"    Inserted {len(df)} index rows.")

    conn.close()
    print("Price ingestion complete.")


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    t0 = datetime.now()
    print("=" * 60)
    print("AlphaEngine — Data Ingestion")
    print("=" * 60)

    setup_database()

    ticker_map = build_ticker_mapping()

    # Run Parquet prices first (faster, no Excel overhead)
    ingest_parquet_prices()

    # Then Excel-based fundamentals
    ingest_quarterly_metrics(ticker_map)
    ingest_daily_metrics(ticker_map)

    elapsed = (datetime.now() - t0).seconds
    print(f"\n{'='*60}")
    print(f"Ingestion complete in {elapsed//60}m {elapsed%60}s.")
    print(f"{'='*60}")
