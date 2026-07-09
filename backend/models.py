"""
AlphaEngine — Data Models
Pydantic schemas for backtest configuration, factor parameters, and results.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import date


# ── Enums ──────────────────────────────────────────────────────────────────────

class IndustryType(str, Enum):
    NON_FINANCIAL = "1"
    FINANCIAL_LENDING = "2"
    FINANCIAL_NON_LENDING = "3"


class WeightingMethod(str, Enum):
    EQUAL = "EQUAL"
    MARKET_CAP = "MARKET_CAP"
    INVERSE_MARKET_CAP = "INVERSE_MARKET_CAP"
    FACTOR = "FACTOR"
    MARKET_CAP_X_FACTOR = "MARKET_CAP_X_FACTOR"
    INVERSE_MARKET_CAP_X_FACTOR = "INVERSE_MARKET_CAP_X_FACTOR"


class RebalanceFrequency(str, Enum):
    MONTHLY = "3"
    QUARTERLY = "6"
    SEMI_ANNUALLY = "12"
    ANNUALLY = "24"


class BacktestStatus(str, Enum):
    PENDING = "Pending"
    PROCESSING = "Processing"
    COMPLETED = "Completed"
    ERROR = "Error"


# ── Factor Parameter Configs ───────────────────────────────────────────────────

class FactorParameter(BaseModel):
    """A single factor parameter with its weight."""
    parameter_id: str = ""
    parameter_name: str = ""
    weight: float = 100.0
    lookback_years: Optional[int] = None
    industry_type: Optional[IndustryType] = None
    score_group: Optional[int] = 1


class FactorConfig(BaseModel):
    """Configuration for a single factor category (Momentum/LowVol/Quality/Value)."""
    enabled: bool = False
    ranking_method: str = "ZScore"
    higher_is_better: bool = True
    zscore_cap_minus: Optional[float] = None
    zscore_cap_plus: Optional[float] = None
    parameters: List[FactorParameter] = []


# ── Filter Config ──────────────────────────────────────────────────────────────

class FilterConfig(BaseModel):
    """Universe and stock filtering configuration."""
    universe_type: str = "INDEX"  # INDEX or PORTFOLIOS
    universe_id: str = "NIFTY_500"
    ff_starting_rank: int = 1
    ff_num_stocks: int = 500
    remove_insurance: bool = False
    remove_non_financial: bool = False
    remove_fin_lending: bool = False
    remove_fin_non_lending: bool = False


# ── Portfolio Config ───────────────────────────────────────────────────────────

class PortfolioConfig(BaseModel):
    """Portfolio construction configuration."""
    name: str
    description: Optional[str] = ""
    from_date: str  # DD/MM/YYYY
    to_date: str    # DD/MM/YYYY
    rebalance_frequency: RebalanceFrequency = RebalanceFrequency.QUARTERLY
    rebalance_day: int = 0
    # Factor weights for composite score (must sum to 100)
    momentum_weight: float = 25.0
    low_volatility_weight: float = 25.0
    quality_weight: float = 25.0
    value_weight: float = 25.0
    # Weighting method
    weighting_method_1: WeightingMethod = WeightingMethod.EQUAL
    weighting_method_2: Optional[WeightingMethod] = None
    max_stock_weight: Optional[float] = None
    # Stock selection
    top_stocks_starting_rank: int = 1
    top_stocks_count: int = 50
    rebalance_all_stocks: bool = True


# ── Full Backtest Request ──────────────────────────────────────────────────────

class BacktestRequest(BaseModel):
    """Complete backtest submission request."""
    filters: FilterConfig
    momentum: FactorConfig
    low_volatility: FactorConfig
    quality: FactorConfig
    value: FactorConfig
    portfolio: PortfolioConfig


# ── Result Models ──────────────────────────────────────────────────────────────

class PerformanceMetrics(BaseModel):
    """Key performance metrics for a portfolio or benchmark."""
    cagr: float = 0.0
    annualized_volatility: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_start: Optional[str] = None
    max_drawdown_end: Optional[str] = None
    max_drawdown_recovery: Optional[str] = None
    information_ratio: Optional[float] = None
    tracking_error: Optional[float] = None
    calmar_ratio: Optional[float] = None
    total_return: float = 0.0
    positive_months_pct: float = 0.0
    avg_monthly_return: float = 0.0
    best_month: float = 0.0
    worst_month: float = 0.0
    # Period returns: keys are 'MTD','3M','6M','YTD','1Y','3Y','5Y','10Y','since_inception'
    period_returns: Optional[Dict[str, Optional[float]]] = None


class DrawdownPeriod(BaseModel):
    """A single drawdown period."""
    start_date: str
    trough_date: str
    end_date: Optional[str] = None
    drawdown_pct: float
    recovery_days: Optional[int] = None
    duration_days: int = 0


class RollingReturnData(BaseModel):
    """Rolling return data point."""
    date: str
    portfolio_return: float
    benchmark_return: Optional[float] = None


class RebalanceRecord(BaseModel):
    """Portfolio composition at a rebalance date."""
    date: str
    stocks: List[Dict[str, Any]]  # symbol, weight, factor_scores, etc.
    total_stocks: int


class NAVPoint(BaseModel):
    """A single NAV data point."""
    date: str
    portfolio_nav: float
    benchmark_nav: Optional[float] = None


class BacktestResult(BaseModel):
    """Complete backtest results."""
    ticket_id: str
    status: BacktestStatus
    config: Optional[BacktestRequest] = None
    # NAV series
    nav_series: List[NAVPoint] = []
    # Performance
    portfolio_metrics: Optional[PerformanceMetrics] = None
    benchmark_metrics: Optional[PerformanceMetrics] = None
    # Drawdowns
    drawdown_periods: List[DrawdownPeriod] = []
    # Rolling returns
    rolling_1y: List[RollingReturnData] = []
    rolling_3y: List[RollingReturnData] = []
    rolling_5y: List[RollingReturnData] = []
    # Portfolio composition history
    rebalance_history: List[RebalanceRecord] = []
    # Factor correlations
    factor_correlations: Optional[Dict[str, float]] = None
    # Timestamps
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_message: Optional[str] = None


class BacktestSummary(BaseModel):
    """Summary of a backtest for listing."""
    ticket_id: str
    name: str
    status: BacktestStatus
    from_date: str
    to_date: str
    num_stocks: int
    weighting_method: str
    rebalance_frequency: Optional[str] = None
    created_at: str
    cagr: Optional[float] = None
    sharpe: Optional[float] = None
