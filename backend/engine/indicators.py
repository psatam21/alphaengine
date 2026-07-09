"""
AlphaEngine — Indicator Library
Custom implementation of vectorized technical indicators using pandas/numpy.
"""
import numpy as np
import pandas as pd


def standard_deviation(prices: pd.Series, lookback_days: int) -> pd.Series:
    """Calculate rolling standard deviation of daily returns, annualized."""
    returns = prices.pct_change()
    # Annualized daily volatility (assuming 252 trading days/year)
    return returns.rolling(window=lookback_days).std() * np.sqrt(252)


def semi_deviation(prices: pd.Series, lookback_days: int) -> pd.Series:
    """
    Calculate rolling semi-deviation (downside deviation) of daily returns,
    annualized, relative to a fixed return benchmark of 0%.
    """
    returns = prices.pct_change()
    
    def calc_semi(window):
        # Keep only negative returns
        downside = window[window < 0]
        if len(downside) == 0:
            return 0.0
        # Formula: sqrt( sum(downside^2) / len(window) )
        return np.sqrt(np.sum(downside**2) / len(window)) * np.sqrt(252)
        
    return returns.rolling(window=lookback_days).apply(calc_semi, raw=True)


def rolling_beta(prices: pd.Series, index_prices: pd.Series, lookback_days: int) -> pd.Series:
    """Calculate rolling beta of stock returns relative to index returns."""
    stock_returns = prices.pct_change()
    index_returns = index_prices.pct_change()
    
    # Align datasets
    df = pd.DataFrame({"stock": stock_returns, "index": index_returns}).dropna()
    if len(df) < lookback_days:
        return pd.Series(np.nan, index=prices.index)
        
    # Vectorized rolling covariance / rolling variance
    rolling_cov = df["stock"].rolling(window=lookback_days).cov(df["index"])
    rolling_var = df["index"].rolling(window=lookback_days).var()
    
    beta = rolling_cov / rolling_var
    # Reindex back to original prices index to preserve index alignment
    return beta.reindex(prices.index)


def momentum_unscaled(prices: pd.Series, lookback_days: int, lag_days: int = 0) -> pd.Series:
    """
    Unscaled Momentum = (Ending Value / Beginning Value) - 1.
    If lag_days > 0, calculates ending one period prior.
    """
    if lag_days > 0:
        end_prices = prices.shift(lag_days)
        start_prices = prices.shift(lookback_days + lag_days)
    else:
        end_prices = prices
        start_prices = prices.shift(lookback_days)
        
    return (end_prices / start_prices) - 1


def momentum_scaled(prices: pd.Series, lookback_days: int, lag_days: int = 0) -> pd.Series:
    """
    Scaled Momentum = Unscaled Momentum / Volatility.
    In instances where momentum is negative, Scaled Momentum = Unscaled Momentum.
    """
    unscaled = momentum_unscaled(prices, lookback_days, lag_days)
    # Calculate daily volatility over the lookback period
    vol = standard_deviation(prices, lookback_days)
    if lag_days > 0:
        vol = vol.shift(lag_days)
        
    # Scale positive values, keep negative values unscaled
    scaled = unscaled / vol
    return np.where(unscaled < 0, unscaled, scaled)
