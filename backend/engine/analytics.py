"""
AlphaEngine — Financial Analytics Module
Calculates backtest performance metrics, rolling returns, SIP returns, and drawdowns.
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple

def calculate_cagr(start_val: float, end_val: float, num_days: int) -> float:
    """Calculate Compound Annual Growth Rate (CAGR)."""
    if start_val <= 0 or end_val <= 0 or num_days <= 0:
        return 0.0
    years = num_days / 365.25
    return ((end_val / start_val) ** (1.0 / years) - 1.0) * 100.0

def calculate_sharpe_ratio(
    returns: pd.Series, 
    risk_free_rate: float = 6.0
) -> float:
    """Calculate annualized Sharpe Ratio."""
    if returns.empty:
        return 0.0
    # Daily returns standard deviation annualized (252 trading days)
    daily_rf = (1.0 + risk_free_rate / 100.0) ** (1.0 / 252.0) - 1.0
    excess_returns = returns - daily_rf
    
    mean_excess = excess_returns.mean()
    std_dev = returns.std()
    
    if std_dev == 0 or pd.isna(std_dev):
        return 0.0
        
    # Annualized Sharpe
    return (mean_excess / std_dev) * np.sqrt(252)

def calculate_sortino_ratio(
    returns: pd.Series, 
    risk_free_rate: float = 6.0
) -> float:
    """Calculate annualized Sortino Ratio."""
    if returns.empty:
        return 0.0
    daily_rf = (1.0 + risk_free_rate / 100.0) ** (1.0 / 252.0) - 1.0
    excess_returns = returns - daily_rf
    
    mean_excess = excess_returns.mean()
    
    # Keep only negative returns below daily risk-free rate
    downside_diffs = returns[returns < daily_rf] - daily_rf
    if downside_diffs.empty:
        return 0.0
        
    downside_deviation = np.sqrt(np.sum(downside_diffs**2) / len(returns))
    if downside_deviation == 0:
        return 0.0
        
    # Annualized Sortino
    return (mean_excess / downside_deviation) * np.sqrt(252)

def calculate_max_drawdown(nav_series: pd.Series) -> Tuple[float, str, str]:
    """
    Calculate maximum drawdown, its start date, and trough/end date.
    Returns (max_drawdown_pct, start_date_str, trough_date_str).
    """
    if nav_series.empty:
        return 0.0, "", ""
        
    # Drawdown calculation
    peaks = nav_series.cummax()
    drawdowns = (nav_series - peaks) / peaks
    max_dd = drawdowns.min()
    
    # Find dates
    trough_idx = drawdowns.idxmin()
    trough_date = str(trough_idx).split(" ")[0]
    
    # Start date = peak before the trough
    peak_val = peaks.loc[trough_idx]
    before_trough = nav_series.loc[:trough_idx]
    start_idx = before_trough[before_trough == peak_val].index[0]
    start_date = str(start_idx).split(" ")[0]
    
    return max_dd * 100.0, start_date, trough_date

def calculate_rolling_returns(
    nav_df: pd.DataFrame, 
    window_days: int
) -> List[Dict[str, Any]]:
    """
    Calculate rolling returns for a specific window size (e.g. 1 year = 252 trading days).
    Returns list of {"date", "portfolio_return", "benchmark_return"}.
    """
    if len(nav_df) < window_days:
        return []
        
    p_nav = nav_df["portfolio_nav"]
    b_nav = nav_df["benchmark_nav"]
    dates = nav_df["date"]
    
    rolling_records = []
    for idx in range(window_days, len(nav_df)):
        dt_str = dates.iloc[idx]
        
        # Calculate returns over the rolling window
        p_ret = (p_nav.iloc[idx] / p_nav.iloc[idx - window_days]) - 1.0
        b_ret = (b_nav.iloc[idx] / b_nav.iloc[idx - window_days]) - 1.0
        
        rolling_records.append({
            "date": dt_str,
            "portfolio_return": p_ret * 100.0,
            "benchmark_return": b_ret * 100.0
        })
        
    return rolling_records

def calculate_sip_returns(
    nav_df: pd.DataFrame, 
    sip_amount: float = 10000.0
) -> Tuple[float, float, float]:
    """
    Simulates monthly Systematic Investment Plan (SIP) returns on the 1st of each month.
    Returns (total_invested, final_portfolio_value, final_benchmark_value).
    """
    if nav_df.empty:
        return 0.0, 0.0, 0.0
        
    # Convert dates to datetime to find monthly entry dates
    df = nav_df.copy()
    df["dt"] = pd.to_datetime(df["date"])
    df = df.set_index("dt")
    
    # Find the first trading day of each month
    monthly_dates = df.resample("MS").first().dropna()
    
    p_units = 0.0
    b_units = 0.0
    total_invested = 0.0
    
    for idx, row in monthly_dates.iterrows():
        # Get nav prices on this date
        p_nav = row["portfolio_nav"]
        b_nav = row["benchmark_nav"]
        
        # Purchase units
        p_units += sip_amount / p_nav
        b_units += sip_amount / b_nav
        total_invested += sip_amount
        
    # Final values at the last trading date in our backtest series
    final_p_nav = nav_df["portfolio_nav"].iloc[-1]
    final_b_nav = nav_df["benchmark_nav"].iloc[-1]
    
    final_p_val = p_units * final_p_nav
    final_b_val = b_units * final_b_nav
    
    return total_invested, final_p_val, final_b_val
