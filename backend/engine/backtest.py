"""
AlphaEngine — Backtesting Engine
Executes walk-forward historical simulation with weight drift, rebalancing,
and transaction cost deduction.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

def simulate_backtest(
    prices_df: pd.DataFrame,          # daily prices: rows=dates, columns=symbols
    index_prices_df: pd.DataFrame,    # daily index levels: rows=dates, columns=index_name
    rebalance_dates: List[str],       # list of "YYYY-MM-DD" dates
    target_portfolio_weights: Dict[str, pd.Series], # date -> pd.Series(weights)
    transaction_cost_pct: float = 0.05,             # transaction cost percentage (e.g. 0.05%)
    initial_nav: float = 1000.0
) -> pd.DataFrame:
    """
    Simulates a walk-forward backtest tracking daily portfolio NAV, index NAV,
    and portfolio trade records.
    
    Returns a DataFrame with columns: [date, portfolio_nav, benchmark_nav, portfolio_return, benchmark_return]
    """
    # Sort dates
    trading_dates = sorted(prices_df.index.tolist())
    if not trading_dates:
        return pd.DataFrame()
        
    start_date = trading_dates[0]
    end_date = trading_dates[-1]
    
    # Select benchmark (e.g. Nifty 500 first index column)
    benchmark_col = index_prices_df.columns[0]
    benchmark_series = index_prices_df[benchmark_col].reindex(trading_dates).ffill()
    
    # Initialize state
    current_nav = initial_nav
    current_weights = pd.Series(dtype=float)
    daily_records = []
    
    # Track turnover for transaction cost calculation
    last_weights = pd.Series(dtype=float)
    
    # Benchmark starting value
    benchmark_start_val = benchmark_series.loc[start_date]
    if pd.isna(benchmark_start_val) or benchmark_start_val == 0:
        benchmark_start_val = 1.0
        
    for t_idx, dt_str in enumerate(trading_dates):
        # 1. Benchmark NAV relative to start
        bench_val = benchmark_series.loc[dt_str]
        bench_nav = (bench_val / benchmark_start_val) * initial_nav
        
        # 2. Check if rebalancing day
        is_rebal_day = dt_str in rebalance_dates and dt_str in target_portfolio_weights
        
        if is_rebal_day:
            # Rebalance to target weights
            new_weights = target_portfolio_weights[dt_str]
            
            # Calculate turnover transaction cost
            # Shift old weights to match new index union
            union_idx = new_weights.index.union(current_weights.index)
            w_old = current_weights.reindex(union_idx).fillna(0.0)
            w_new = new_weights.reindex(union_idx).fillna(0.0)
            
            # Turnover = sum of absolute weight changes
            turnover = np.abs(w_new - w_old).sum()
            tx_cost = current_nav * (transaction_cost_pct / 100.0) * turnover
            
            # Deduct transaction cost from NAV
            current_nav = current_nav - tx_cost
            current_weights = w_new.copy()
            
        elif t_idx > 0:
            # 3. Normal trading day: apply return drift to stock weights
            prev_dt = trading_dates[t_idx - 1]
            
            # Calculate daily returns for active stocks
            day_returns = pd.Series(dtype=float)
            for symbol in current_weights.index:
                try:
                    p_prev = prices_df.loc[prev_dt, symbol]
                    p_curr = prices_df.loc[dt_str, symbol]
                    if pd.notna(p_prev) and p_prev > 0 and pd.notna(p_curr):
                        day_returns[symbol] = (p_curr / p_prev) - 1.0
                    else:
                        day_returns[symbol] = 0.0
                except KeyError:
                    day_returns[symbol] = 0.0
                    
            # Portfolio daily return = sum(weight * return)
            portfolio_day_return = (current_weights * day_returns).sum()
            
            # Update NAV
            current_nav = current_nav * (1.0 + portfolio_day_return)
            
            # Weight drift: weight_t = weight_{t-1} * (1 + return_i) / (1 + return_p)
            if len(current_weights) > 0 and (1.0 + portfolio_day_return) > 0:
                current_weights = current_weights * (1.0 + day_returns) / (1.0 + portfolio_day_return)
                
        daily_records.append({
            "date": dt_str,
            "portfolio_nav": current_nav,
            "benchmark_nav": bench_nav
        })
        
    # Build NAV output DataFrame
    nav_df = pd.DataFrame(daily_records)
    nav_df["portfolio_return"] = nav_df["portfolio_nav"].pct_change().fillna(0.0)
    nav_df["benchmark_return"] = nav_df["benchmark_nav"].pct_change().fillna(0.0)
    
    return nav_df
