"""
populate_industry_type.py
─────────────────────────
One-time script to classify all scrips in the AlphaEngine DB into:
  industry_type = '1'  →  Non-Financial (default for all non-fin stocks)
  industry_type = '2'  →  Financial - Lending (Banks, NBFCs, HFCs, MFIs)
  industry_type = '3'  →  Financial - Non-Lending (Insurance, AMC, Exchanges, Brokers)

Classification is based on NSE sector tags embedded in well-known lists.
Run once from the backend/ directory:
    python scripts/populate_industry_type.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "alphaengine.db"

# ── Known Fin-Lending companies (Banks + NBFCs + HFCs) ────────────────────────
FIN_LENDING = {
    # Public Sector Banks
    "SBIN", "BANKBARODA", "BANKINDIA", "CANARABANK", "UNIONBANK",
    "UCOBANK", "CENTRALBK", "INDIANB", "IOB", "MAHABANK", "BANDHANBNK",
    "SYNDICAT", "ALLAHBANK", "ANDHRABANK", "CORPBANK",
    # Private Banks
    "HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "INDUSINDBK",
    "FEDERALBNK", "IDFCFIRSTB", "YESBANK", "RBLBANK", "CSBBANK",
    "DCBBANK", "KARNATAKA", "LAKSHVILAS", "KARURVYSYA", "SOUTHBNK",
    "TMVFINANCE", "NAINITALBANK", "UJJIVANSFB", "AUBANK", "EQUITASBNK",
    "SURYODAY", "ESAFSFB", "JKBANK", "TMBBANK",
    # NBFCs / HFCs / MFIs
    "BAJFINANCE", "BAJAJFINSV", "MUTHOOTFIN", "CHOLAFIN", "LICHSGFIN",
    "HDFCAMC", "MANAPPURAM", "IIFL", "IIFLFIN", "IDFCFIRSTB",
    "POONAWALLA", "AAVAS", "APTUS", "HOMEFIRST", "CAN_FIN",
    "CANFINHOME", "GRUH", "REPCO", "MAHINDCIE", "M_MFIN",
    "CREDITACC", "SPANDANA", "ARMAN", "FUSION", "ASIANLBO",
    "SHRIRAMEPC", "SHRIRAMFIN", "MOTILALOFS", "CAPFIRST",
    "SUNDARMFIN", "JMFINANCIL", "EDELWEISS", "5PAISA",
    # Microfinance
    "UJJIVAN", "BDFL",
}

# ── Known Fin-NonLending companies (Insurance, AMC, Exchanges, Brokers) ───────
FIN_NONLENDING = {
    # Life Insurance
    "LICI", "SBILIFE", "HDFCLIFE", "IPRULIFE", "MAXFINSERV",
    "BAJAJFINSV", "ABSLAMC", "TATACONSUM",
    # General Insurance
    "NIACL", "GENERALINS", "STARHEALTH", "GODIGIT", "ICICIPRULI",
    "NIACLSTP", "ORIENTINS", "UNITEDINDO",
    # AMC / Mutual Fund
    "HDFCAMC", "AMFI", "NIPPONLIFE", "ICICIPRAMC", "SBIMF",
    "NAM_INDIA", "UTIAMC",
    # Stock Exchanges / Depositories
    "BSE", "MCX", "NSDL", "CDSL",
    # Brokers / Wealth Management
    "ANGELONE", "ICICISGB", "IIFLWAM", "360ONE", "GEOJITFSL",
    "ICICISEC", "MOTILALOSW",
}

# Remove any overlaps: lending takes priority over non-lending
FIN_NONLENDING -= FIN_LENDING


def populate(dry_run: bool = False):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get all symbols
    rows = c.execute("SELECT symbol FROM scrips").fetchall()
    symbols = [r[0] for r in rows]
    print(f"Total scrips: {len(symbols)}")

    updates = []
    counts = {"1": 0, "2": 0, "3": 0}

    for sym in symbols:
        sym_upper = sym.upper().replace("-", "").replace(".", "")
        if sym_upper in FIN_LENDING or sym in FIN_LENDING:
            it = "2"
        elif sym_upper in FIN_NONLENDING or sym in FIN_NONLENDING:
            it = "3"
        else:
            it = "1"
        counts[it] += 1
        updates.append((it, sym))

    print(f"  Non-Fin (1): {counts['1']}")
    print(f"  Fin-Lending (2): {counts['2']}")
    print(f"  Fin-NonLending (3): {counts['3']}")

    if not dry_run:
        c.executemany("UPDATE scrips SET industry_type = ? WHERE symbol = ?", updates)
        conn.commit()
        print("✅ industry_type updated successfully.")
    else:
        print("DRY RUN — no changes written.")

    conn.close()


if __name__ == "__main__":
    populate(dry_run=False)
