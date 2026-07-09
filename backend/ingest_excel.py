import os
import pandas as pd
import sqlite3
import openpyxl
from datetime import datetime

# Define database path
DB_PATH = "backend/alphaengine.db"

# Reference Excel file paths
REF_DIR = r"C:\Users\satam\OneDrive - BITSoM\Nivesh\data\reference"
QUARTERLY_RESULTS_PATH = os.path.join(REF_DIR, "Nifty 500 Quarterly results.xlsx")
REMOVED_QUARTERLY_PATH = os.path.join(REF_DIR, "Nifty 500 Removed Stocks Quarterly Results.xlsx")
DAILY_DATA_PATH = os.path.join(REF_DIR, "Nifty 500 Stock Daily data.xlsx")
REMOVED_DAILY_PATH = os.path.join(REF_DIR, "Nifty 500 Removed Stocks Daily Data.xlsx")

def setup_database():
    """Create SQLite tables based on the schema blueprint."""
    print(f"Setting up database at {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create scrips table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scrips (
        symbol TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        isin TEXT,
        industry_name TEXT,
        industry_type TEXT -- '1' (Non-Fin), '2' (Fin-Lending), '3' (Fin-NonLending)
    )
    """)
    
    # Create daily_prices table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_prices (
        symbol TEXT,
        date TEXT,
        close REAL NOT NULL,
        high REAL,
        low REAL,
        open REAL,
        volume INTEGER,
        free_float_market_cap REAL,
        PRIMARY KEY (symbol, date),
        FOREIGN KEY (symbol) REFERENCES scrips(symbol)
    )
    """)
    
    # Create fundamental_data table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fundamental_data (
        symbol TEXT,
        result_date TEXT,
        net_profit_margin REAL,
        interest_coverage_ratio REAL,
        current_ratio REAL,
        asset_turnover_ratio REAL,
        debt_to_equity REAL,
        return_on_invested_capital REAL,
        return_on_equity REAL,
        return_on_capital_employed REAL,
        quarterly_eps REAL,
        sales REAL,
        net_profit REAL,
        ebitda REAL,
        total_assets REAL,
        total_equity REAL,
        operating_cash_flow REAL,
        free_cash_flow REAL,
        dividends_paid REAL,
        PRIMARY KEY (symbol, result_date),
        FOREIGN KEY (symbol) REFERENCES scrips(symbol)
    )
    """)
    
    conn.commit()
    conn.close()

def map_industry_type(industry_name):
    """
    Map industry names to classification groups:
    '1' for Non-Financial
    '2' for Financial Lending
    '3' for Financial Non-Lending
    """
    if not isinstance(industry_name, str):
        return '1'
        
    lending_keywords = [
        'banks', 'banking', 'housing finance', 'finance - NBFC', 
        'financial services-non banking-nbfc', 'lending'
    ]
    non_lending_fin_keywords = [
        'financial services', 'broking', 'investment', 'asset management', 
        'insurance', 'exchange'
    ]
    
    name_lower = industry_name.lower()
    for kw in lending_keywords:
        if kw in name_lower:
            return '2'
    for kw in non_lending_fin_keywords:
        if kw in name_lower:
            return '3'
    return '1'

def ingest_scrips_and_fundamentals():
    """Parse quarterly results Excel sheets (each tab is a symbol) and populate scrips & fundamentals."""
    print("Ingesting scrips and fundamentals...")
    conn = sqlite3.connect(DB_PATH)
    
    files = [QUARTERLY_RESULTS_PATH, REMOVED_QUARTERLY_PATH]
    
    for filepath in files:
        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            continue
            
        print(f"Reading workbook: {os.path.basename(filepath)}...")
        wb = openpyxl.load_workbook(filepath, read_only=True)
        sheet_names = [name for name in wb.sheetnames if name != 'Index']
        wb.close()
        
        print(f"Found {len(sheet_names)} stock sheets to process.")
        for idx, sheet_name in enumerate(sheet_names):
            try:
                df = pd.read_excel(filepath, sheet_name=sheet_name)
                if df.empty:
                    continue
                    
                # Clean columns and rows
                df.columns = [c.strip() if isinstance(c, str) else c for c in df.columns]
                
                # Get scrip info from first row if available
                first_row = df.iloc[0]
                symbol = str(first_row.get('Symbol', sheet_name)).strip()
                company_name = str(first_row.get('Company Name', symbol)).strip()
                industry = str(first_row.get('Industry Name', 'Unknown')).strip()
                ind_type = map_industry_type(industry)
                
                # Upsert scrips metadata
                conn.execute("""
                INSERT INTO scrips (symbol, name, industry_name, industry_type)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(symbol) DO UPDATE SET
                    name = excluded.name,
                    industry_name = excluded.industry_name,
                    industry_type = excluded.industry_type
                """, (symbol, company_name, industry, ind_type))
                
                # Ingest each quarterly record
                for _, row in df.iterrows():
                    res_date = row.get('Result Date')
                    if pd.isna(res_date):
                        continue
                    if isinstance(res_date, datetime):
                        res_date_str = res_date.strftime("%Y-%m-%d")
                    else:
                        res_date_str = str(res_date).split(" ")[0].strip()
                        
                    conn.execute("""
                    INSERT INTO fundamental_data (
                        symbol, result_date, net_profit_margin, interest_coverage_ratio,
                        current_ratio, asset_turnover_ratio, debt_to_equity,
                        return_on_invested_capital, return_on_equity, return_on_capital_employed,
                        quarterly_eps, sales, net_profit, ebitda, total_assets, total_equity,
                        operating_cash_flow, free_cash_flow, dividends_paid
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(symbol, result_date) DO UPDATE SET
                        net_profit_margin = excluded.net_profit_margin,
                        interest_coverage_ratio = excluded.interest_coverage_ratio,
                        current_ratio = excluded.current_ratio,
                        asset_turnover_ratio = excluded.asset_turnover_ratio,
                        debt_to_equity = excluded.debt_to_equity,
                        return_on_invested_capital = excluded.return_on_invested_capital,
                        return_on_equity = excluded.return_on_equity,
                        return_on_capital_employed = excluded.return_on_capital_employed,
                        quarterly_eps = excluded.quarterly_eps,
                        sales = excluded.sales,
                        net_profit = excluded.net_profit,
                        ebitda = excluded.ebitda,
                        total_assets = excluded.total_assets,
                        total_equity = excluded.total_equity,
                        operating_cash_flow = excluded.operating_cash_flow,
                        free_cash_flow = excluded.free_cash_flow,
                        dividends_paid = excluded.dividends_paid
                    """, (
                        symbol, res_date_str,
                        row.get('Net Profit Margin (%)'), row.get('Interest Coverage Ratio'),
                        row.get('Current Ratio'), row.get('Asset Turnover Ratio'), row.get('Debt to Equity'),
                        row.get('Return on Invested Capital (%)'), row.get('Return on Equity (%)'), row.get('Return on Capital Employed (%)'),
                        row.get('Quarterly EPS'), row.get('Sales'), row.get('Net Profit'), row.get('EBITDA'),
                        row.get('Total Assets'), row.get('Total Equity'), row.get('Operating Cash Flow'),
                        row.get('Free Cash Flow'), row.get('Dividends Paid')
                    ))
                
                if (idx + 1) % 50 == 0:
                    conn.commit()
                    print(f"Processed {idx + 1}/{len(sheet_names)} sheets...")
            except Exception as e:
                print(f"Error processing sheet '{sheet_name}' in {filepath}: {e}")
                
        conn.commit()
    conn.close()
    print("Fundamentals database fully populated.")

def ingest_daily_prices(batch_size=50000):
    """Parse daily stock price sheets (each tab is a symbol) and populate daily_prices."""
    print("Ingesting daily prices...")
    conn = sqlite3.connect(DB_PATH)
    
    files = [DAILY_DATA_PATH, REMOVED_DAILY_PATH]
    
    for filepath in files:
        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            continue
            
        print(f"Reading workbook: {os.path.basename(filepath)}...")
        wb = openpyxl.load_workbook(filepath, read_only=True)
        sheet_names = [name for name in wb.sheetnames if name != 'Index']
        wb.close()
        
        print(f"Found {len(sheet_names)} daily stock sheets to process.")
        for idx, sheet_name in enumerate(sheet_names):
            try:
                df = pd.read_excel(filepath, sheet_name=sheet_name)
                if df.empty:
                    continue
                    
                df.columns = [c.strip() if isinstance(c, str) else c for c in df.columns]
                
                # Get ISIN mapping from first row
                first_row = df.iloc[0]
                symbol = str(first_row.get('Symbol', sheet_name)).strip()
                isin = str(first_row.get('ISIN')).strip() if pd.notna(first_row.get('ISIN')) else None
                
                # Update ISIN on scrips if present
                if isin:
                    conn.execute("UPDATE scrips SET isin = ? WHERE symbol = ?", (isin, symbol))
                
                price_rows = []
                for _, row in df.iterrows():
                    dt = row.get('Date')
                    if pd.isna(dt):
                        continue
                    if isinstance(dt, datetime):
                        dt_str = dt.strftime("%Y-%m-%d")
                    else:
                        dt_str = str(dt).split(" ")[0].strip()
                        
                    price_rows.append((
                        symbol, dt_str,
                        row['Close'], row.get('High'), row.get('Low'), row.get('Open'),
                        int(row['Volume']) if pd.notna(row['Volume']) else None,
                        row.get('Free Float Market Cap')
                    ))
                
                if price_rows:
                    conn.executemany("""
                    INSERT INTO daily_prices (symbol, date, close, high, low, open, volume, free_float_market_cap)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(symbol, date) DO UPDATE SET
                        close = excluded.close,
                        high = excluded.high,
                        low = excluded.low,
                        open = excluded.open,
                        volume = excluded.volume,
                        free_float_market_cap = excluded.free_float_market_cap
                    """, price_rows)
                
                if (idx + 1) % 50 == 0:
                    conn.commit()
                    print(f"Processed {idx + 1}/{len(sheet_names)} price sheets...")
            except Exception as e:
                print(f"Error processing price sheet '{sheet_name}' in {filepath}: {e}")
                
        conn.commit()
    conn.close()
    print("Daily prices fully ingested.")

if __name__ == "__main__":
    setup_database()
    ingest_scrips_and_fundamentals()
    ingest_daily_prices()
    print("Excel Database Ingestion Completed Successfully!")
