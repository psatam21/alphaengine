"""
AlphaEngine — Portfolio Weighting Engine
Applies weighting methodologies and caps individual stock weights.
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional

def apply_weighting(
    symbols: List[str],
    composite_scores: pd.Series,
    market_caps: pd.Series,
    method: str,
    max_weight: Optional[float] = None
) -> pd.Series:
    """
    Applies the specified weighting methodology:
    - EQUAL: 1 / N weights
    - MARKET_CAP: Proportional to market cap
    - INVERSE_MARKET_CAP: Proportional to 1 / market cap
    - FACTOR: Proportional to rebased composite score
    - MARKET_CAP_X_FACTOR: Normalized (Market Cap Weight * Factor Weight)
    - INVERSE_MARKET_CAP_X_FACTOR: Normalized (Inverse Market Cap Weight * Factor Weight)
    
    Then applies individual stock weight capping if max_weight is set.
    """
    if not symbols:
        return pd.Series()
        
    N = len(symbols)
    
    # Keep only active symbols in our Series
    comp_scores = composite_scores.reindex(symbols).fillna(0.0)
    m_caps = market_caps.reindex(symbols).infer_objects(copy=False).fillna(1.0) # avoid division by zero
    
    # 1. Base weights
    if method == "EQUAL":
        weights = pd.Series(1.0 / N, index=symbols)
        
    elif method == "MARKET_CAP":
        weights = m_caps / m_caps.sum()
        
    elif method == "INVERSE_MARKET_CAP":
        inv_caps = 1.0 / m_caps
        weights = inv_caps / inv_caps.sum()
        
    elif method == "FACTOR":
        # Make composite scores positive before allocating weights
        rebased = comp_scores - comp_scores.min() if comp_scores.min() < 0 else comp_scores
        # Add small constant to avoid zero weights
        rebased = rebased + 1e-5
        weights = rebased / rebased.sum()
        
    elif method == "MARKET_CAP_X_FACTOR":
        m_cap_w = m_caps / m_caps.sum()
        rebased = comp_scores - comp_scores.min() if comp_scores.min() < 0 else comp_scores
        rebased = rebased + 1e-5
        factor_w = rebased / rebased.sum()
        
        combined = m_cap_w * factor_w
        weights = combined / combined.sum()
        
    elif method == "INVERSE_MARKET_CAP_X_FACTOR":
        inv_caps = 1.0 / m_caps
        inv_cap_w = inv_caps / inv_caps.sum()
        rebased = comp_scores - comp_scores.min() if comp_scores.min() < 0 else comp_scores
        rebased = rebased + 1e-5
        factor_w = rebased / rebased.sum()
        
        combined = inv_cap_w * factor_w
        weights = combined / combined.sum()
        
    else:
        # Default fallback
        weights = pd.Series(1.0 / N, index=symbols)
        
    # 2. Apply max stock weight capping
    if max_weight is not None and max_weight > 0:
        max_w = max_weight / 100.0  # convert % to decimal
        weights = cap_portfolio_weights(weights, max_w)
        
    return weights

def cap_portfolio_weights(weights: pd.Series, max_w: float) -> pd.Series:
    """
    Clips individual weights at max_w and redistributes the excess
    proportionally among the remaining uncapped stocks. Iterates
    until all weights are below max_w (converges quickly).
    """
    if weights.empty or max_w >= 1.0:
        return weights
        
    w = weights.copy()
    
    # Quick check if any cap is exceeded
    if not (w > max_w).any():
        return w
        
    # Sieve loop
    for _ in range(50):
        exceeded = w > max_w
        if not exceeded.any():
            break
            
        capped_sum = w[exceeded].sum()
        w[exceeded] = max_w
        
        # Distribute excess to uncapped stocks
        uncapped = ~exceeded
        uncapped_sum = w[uncapped].sum()
        
        if uncapped_sum > 0:
            excess = len(w[exceeded]) * max_w - capped_sum
            # Scale uncapped values
            w[uncapped] = w[uncapped] + (w[uncapped] / uncapped_sum) * (1.0 - w.sum())
        else:
            # Fallback: divide equally
            w = pd.Series(1.0 / len(w), index=w.index)
            break
            
    # Final normalization check
    return w / w.sum()
