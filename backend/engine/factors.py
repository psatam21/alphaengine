"""
AlphaEngine — Factor Scoring Engine
Calculates individual and composite Z-scores for Momentum, Low Volatility,
Quality, and Value parameters.
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional

def calculate_zscore(
    series: pd.Series, 
    cap_minus: Optional[float] = None, 
    cap_plus: Optional[float] = None,
    higher_is_better: bool = True
) -> pd.Series:
    """
    Calculate Z-scores for a series: (x - mean) / std.
    Optionally caps the resulting Z-score at [cap_minus, cap_plus] bounds.
    """
    if series.empty:
        return series
        
    mean = series.mean()
    std = series.std()
    
    if std == 0 or pd.isna(std):
        return pd.Series(0.0, index=series.index)
        
    z = (series - mean) / std
    
    # If lower is better (e.g. volatility parameters before inverting),
    # multiply by -1 to keep a higher-is-better Z-score convention.
    if not higher_is_better:
        z = -z
        
    # Apply capping
    if cap_minus is not None:
        z = np.clip(z, cap_minus, None)
    if cap_plus is not None:
        z = np.clip(z, None, cap_plus)
        
    return z

def calculate_composite_factor_score(
    param_zscores: List[pd.Series], 
    weights: List[float]
) -> pd.Series:
    """
    Combine multiple parameter Z-scores into a composite factor score.
    Returns the weighted average Z-score across parameters.
    """
    if not param_zscores:
        return pd.Series()
        
    # Align all indices
    df = pd.concat(param_zscores, axis=1)
    
    # Fill missing values with 0.0 (neutral Z-score)
    df = df.fillna(0.0)
    
    # Compute weighted sum
    total_weight = sum(weights)
    if total_weight == 0:
        return pd.Series(0.0, index=df.index)
        
    weighted_scores = df.dot(weights) / total_weight
    return weighted_scores

def rebase_zscores(zscores: pd.Series) -> pd.Series:
    """
    Rebase Z-scores to a positive scale by subtracting the minimum score
    across the active universe. This ensures all values are positive
    prior to weight normalization: Rebased Z = Z - min(Z).
    """
    if zscores.empty:
        return zscores
    min_z = zscores.min()
    # If all Z-scores are positive already, do nothing; else shift them
    shift = min_z if min_z < 0 else 0
    return zscores - shift
