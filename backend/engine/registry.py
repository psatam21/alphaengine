"""
AlphaEngine option registry.

This is the single backend source of truth for UI dropdowns and engine support.
Options captured from the live platform can be added here without touching the
frontend or scoring loop.
"""
from copy import deepcopy


CATEGORIES = [
    {"id": "1", "label": "Non Fin"},
    {"id": "2", "label": "Fin Lending"},
    {"id": "3", "label": "Fin Non Lending"},
]

GROUPS = [
    {"id": 1, "label": "Group 1"},
    {"id": 2, "label": "Group 2"},
    {"id": 3, "label": "Group 3"},
]

RANKING_METHODS = [{"id": "ZScore", "label": "ZScore"}]

WEIGHTING_METHODS = [
    {"id": "EQUAL", "label": "Equal"},
    {"id": "MARKET_CAP", "label": "Market Cap"},
    {"id": "INVERSE_MARKET_CAP", "label": "Inverse Market Cap"},
    {"id": "FACTOR", "label": "Factor"},
    {"id": "MARKET_CAP_X_FACTOR", "label": "Market Cap x Factor"},
    {"id": "INVERSE_MARKET_CAP_X_FACTOR", "label": "Inverse Market Cap x Factor"},
]

REBALANCE_FREQUENCIES = [
    {"id": "3", "label": "Monthly"},
    {"id": "6", "label": "Quarterly"},
    {"id": "12", "label": "Semi-Annual"},
    {"id": "24", "label": "Annual"},
]


def _param(
    factor,
    id,
    label,
    formula,
    higher_is_better=True,
    supported=True,
    required_fields=None,
    data_columns=None,
    category_ids=None,
):
    return {
        "factor": factor,
        "id": id,
        "label": label,
        "formula": formula,
        "higher_is_better": higher_is_better,
        "supported": supported,
        "unsupported_reason": None if supported else "unsupported_due_to_data",
        "required_fields": required_fields or ["parameter", "weight"],
        "data_columns": data_columns or [],
        "category_ids": category_ids or ["1", "2", "3"],
    }


FACTOR_PARAMETERS = {
    "momentum": [
        _param("momentum", "3_MONTHS", "Average 3M Return", "momentum_3m"),
        _param("momentum", "6_MONTHS", "Average 6M Return", "momentum_6m"),
        _param("momentum", "9_MONTHS", "Average 9M Return", "momentum_9m"),
        _param("momentum", "12_MONTHS", "Average 12M Return", "momentum_12m"),
        _param("momentum", "3_MONTHS_1_MONTH_LAG", "3M Return (1M Lag)", "momentum_3m_lag1"),
        _param("momentum", "6_MONTHS_1_MONTH_LAG", "6M Return (1M Lag)", "momentum_6m_lag1"),
        _param("momentum", "9_MONTHS_1_MONTH_LAG", "9M Return (1M Lag)", "momentum_9m_lag1"),
        _param("momentum", "12_MONTHS_1_MONTH_LAG", "12M Return (1M Lag)", "momentum_12m_lag1"),
        _param("momentum", "3_MONTH_SCALED", "3M Scaled Momentum", "scaled_momentum_3m"),
        _param("momentum", "6_MONTH_SCALED", "6M Scaled Momentum", "scaled_momentum_6m"),
        _param("momentum", "9_MONTH_SCALED", "9M Scaled Momentum", "scaled_momentum_9m"),
        _param("momentum", "12_MONTH_SCALED", "12M Scaled Momentum", "scaled_momentum_12m"),
        _param("momentum", "3_MONTH_SCALED_1_MONTH_LAG", "3M Scaled (1M Lag)", "scaled_momentum_3m_lag1"),
        _param("momentum", "6_MONTH_SCALED_1_MONTH_LAG", "6M Scaled (1M Lag)", "scaled_momentum_6m_lag1"),
        _param("momentum", "9_MONTH_SCALED_1_MONTH_LAG", "9M Scaled (1M Lag)", "scaled_momentum_9m_lag1"),
        _param("momentum", "12_MONTH_SCALED_1_MONTH_LAG", "12M Scaled (1M Lag)", "scaled_momentum_12m_lag1"),
        _param("momentum", "52_WEEK_HIGH_PROXIMITY", "52-Week High Proximity", "high_52w_proximity"),
    ],
    "low_volatility": [
        _param("low_volatility", "6_MONTH_STANDARD_DEVIATION_DAILY", "6M Std Dev (Daily)", "std_6m_daily", False),
        _param("low_volatility", "12_MONTH_STANDARD_DEVIATION_DAILY", "12M Std Dev (Daily)", "std_12m_daily", False),
        _param("low_volatility", "24_MONTH_STANDARD_DEVIATION_DAILY", "24M Std Dev (Daily)", "std_24m_daily", False),
        _param("low_volatility", "36_MONTH_STANDARD_DEVIATION_DAILY", "36M Std Dev (Daily)", "std_36m_daily", False),
        _param("low_volatility", "48_MONTH_STANDARD_DEVIATION_DAILY", "48M Std Dev (Daily)", "std_48m_daily", False),
        _param("low_volatility", "6_MONTH_STANDARD_DEVIATION_WEEKLY", "6M Std Dev (Weekly)", "std_6m_weekly", False),
        _param("low_volatility", "12_MONTH_STANDARD_DEVIATION_WEEKLY", "12M Std Dev (Weekly)", "std_12m_weekly", False),
        _param("low_volatility", "24_MONTH_STANDARD_DEVIATION_WEEKLY", "24M Std Dev (Weekly)", "std_24m_weekly", False),
        _param("low_volatility", "36_MONTH_STANDARD_DEVIATION_WEEKLY", "36M Std Dev (Weekly)", "std_36m_weekly", False),
        _param("low_volatility", "48_MONTH_STANDARD_DEVIATION_WEEKLY", "48M Std Dev (Weekly)", "std_48m_weekly", False),
        _param("low_volatility", "6_MONTH_BETA_DAILY", "6M Beta (Daily)", "beta_6m_daily", False),
        _param("low_volatility", "12_MONTH_BETA_DAILY", "12M Beta (Daily)", "beta_12m_daily", False),
        _param("low_volatility", "24_MONTH_BETA_DAILY", "24M Beta (Daily)", "beta_24m_daily", False),
        _param("low_volatility", "36_MONTH_BETA_DAILY", "36M Beta (Daily)", "beta_36m_daily", False),
        _param("low_volatility", "48_MONTH_BETA_DAILY", "48M Beta (Daily)", "beta_48m_daily", False),
        _param("low_volatility", "6_MONTH_BETA_WEEKLY", "6M Beta (Weekly)", "beta_6m_weekly", False),
        _param("low_volatility", "12_MONTH_BETA_WEEKLY", "12M Beta (Weekly)", "beta_12m_weekly", False),
        _param("low_volatility", "24_MONTH_BETA_WEEKLY", "24M Beta (Weekly)", "beta_24m_weekly", False),
        _param("low_volatility", "36_MONTH_BETA_WEEKLY", "36M Beta (Weekly)", "beta_36m_weekly", False),
        _param("low_volatility", "48_MONTH_BETA_WEEKLY", "48M Beta (Weekly)", "beta_48m_weekly", False),
        _param("low_volatility", "6_MONTH_SEMI_DEVIATION_DAILY", "6M Semi Dev (Daily)", "semi_6m_daily", False),
        _param("low_volatility", "12_MONTH_SEMI_DEVIATION_DAILY", "12M Semi Dev (Daily)", "semi_12m_daily", False),
        _param("low_volatility", "24_MONTH_SEMI_DEVIATION_DAILY", "24M Semi Dev (Daily)", "semi_24m_daily", False),
        _param("low_volatility", "36_MONTH_SEMI_DEVIATION_DAILY", "36M Semi Dev (Daily)", "semi_36m_daily", False),
        _param("low_volatility", "48_MONTH_SEMI_DEVIATION_DAILY", "48M Semi Dev (Daily)", "semi_48m_daily", False),
        _param("low_volatility", "6_MONTH_SEMI_DEVIATION_WEEKLY", "6M Semi Dev (Weekly)", "semi_6m_weekly", False, False),
        _param("low_volatility", "12_MONTH_SEMI_DEVIATION_WEEKLY", "12M Semi Dev (Weekly)", "semi_12m_weekly", False, False),
        _param("low_volatility", "24_MONTH_SEMI_DEVIATION_WEEKLY", "24M Semi Dev (Weekly)", "semi_24m_weekly", False, False),
        _param("low_volatility", "36_MONTH_SEMI_DEVIATION_WEEKLY", "36M Semi Dev (Weekly)", "semi_36m_weekly", False, False),
        _param("low_volatility", "48_MONTH_SEMI_DEVIATION_WEEKLY", "48M Semi Dev (Weekly)", "semi_48m_weekly", False, False),
    ],
    "quality": [
        _param("quality", "ROE", "Return on Equity (ROE)", "profit_margin", True, True, ["category", "parameter", "weight", "lookback", "group"], ["quarterly_metrics.profit_margin"]),
        _param("quality", "ROCE", "Return on Capital Employed (ROCE)", "operating_margin", True, True, ["category", "parameter", "weight", "lookback", "group"], ["quarterly_metrics.operating_margin"]),
        _param("quality", "EPS_GROWTH_MEDIAN", "EPS Growth (Median)", "eps_growth_median", True, True, ["category", "parameter", "weight", "lookback", "group"], ["quarterly_metrics.eps"]),
        _param("quality", "DEBT_TO_EQUITY", "Debt to Equity", "debt_to_equity", False, True, ["category", "parameter", "weight", "lookback", "group"], ["quarterly_metrics.debt_to_equity"]),
        _param("quality", "ROIC", "Return on Invested Capital (ROIC)", "roic", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "ROA", "Return on Assets (ROA)", "roa", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "INTEREST_COVERAGE_RATIO", "Interest Coverage Ratio (ICR)", "icr", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "CURRENT_RATIO", "Current Ratio", "current_ratio", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "DIVIDEND_PAYOUT", "Dividend Payout Ratio", "dividend_payout", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "CUMULATIVE_FCFF_TO_NOPAT", "Cumulative FCFF to NOPAT", "cumulative_fcff_to_nopat", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["1"]),
        _param("quality", "EPS_GROWTH_WEIGHTED_AVG", "EPS Growth (Weighted Average)", "eps_growth_weighted_avg", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "OCF_TO_EBITDA", "OCF to EBITDA", "ocf_to_ebitda", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["1", "3"]),
        _param("quality", "CUMULATIVE_DIVIDEND_PAYOUT", "Dividend Payout Ratio (Cumulative)", "cumulative_dividend_payout", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "EQUITY_TOTAL_CAPITAL", "Equity to Total Capital", "equity_total_capital", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "ROE_GROWTH_MEDIAN", "ROE Growth (Median)", "roe_growth_median", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "ROE_GROWTH_WEIGHTED_AVG", "ROE Growth (Weighted Average)", "roe_growth_weighted_avg", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "SUSTAINABLE_GROWTH_RATE", "Sustainable Growth Rate (SGR)", "sustainable_growth_rate", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "ROCE_GROWTH_MEDIAN", "ROCE Growth (Median)", "roce_growth_median", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["1", "3"]),
        _param("quality", "ROCE_GROWTH_WEIGHTED_AVG", "ROCE Growth (Weighted Average)", "roce_growth_weighted_avg", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["1", "3"]),
        _param("quality", "REVENUE_GROWTH_MEDIAN", "Revenue Growth (Median)", "revenue_growth_median", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "REVENUE_GROWTH_WEIGHTED_AVG", "Revenue Growth (Weighted Average)", "revenue_growth_weighted_avg", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "CASH_ROCE", "Cash ROCE", "cash_roce", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["1", "3"]),
        _param("quality", "NII_GROWTH_MEDIAN", "NII Growth (Median)", "nii_growth_median", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["2"]),
        _param("quality", "NET_INTEREST_MARGIN", "Net Interest Margin (NIM)", "nim", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["2"]),
        _param("quality", "LOAN_BOOK_GROWTH_MEDIAN", "Loan Book Growth (Median)", "loan_book_growth", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["2"]),
        _param("quality", "DPS_GROWTH_MEDIAN", "DPS Growth (Median)", "dps_growth_median", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "INCOME_TO_COST_RATIO", "Income to Cost Ratio", "income_to_cost_ratio", True, False, ["category", "parameter", "weight", "lookback", "group"], category_ids=["2"]),
        _param("quality", "YOY_QUARTERLY_EPS_GROWTH_MEDIAN", "YoY Quarterly EPS Growth (Median)", "yoy_quarterly_eps_growth_median", True, False, ["category", "parameter", "weight", "lookback", "group"]),
        _param("quality", "YOY_QUARTERLY_EPS_GROWTH_WEIGHTED_AVG", "YoY Quarterly EPS Growth (Weighted Avg)", "yoy_quarterly_eps_growth_weighted_avg", True, False, ["category", "parameter", "weight", "lookback", "group"]),
    ],
    "value": [
        _param("value", "EARNINGS_YIELD", "Earnings Yield", "earnings_yield", True, True, ["category", "parameter", "weight", "group"], ["daily_metrics.pe_ratio"]),
        _param("value", "BOOK_VALUE_YIELD", "Book Value Yield", "book_value_yield", True, True, ["category", "parameter", "weight", "group"], ["daily_metrics.pb_ratio"]),
        _param("value", "EBIT_TO_EV", "EBIT to EV", "ebit_to_ev", True, True, ["category", "parameter", "weight", "group"], ["daily_metrics.ev_to_ebitda"]),
        _param("value", "OCF_TO_EV", "OCF to EV", "ocf_to_ev", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "DIVIDEND_YIELD", "Dividend Yield", "dividend_yield", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "FCFF_TO_EV", "FCFF to EV", "fcff_to_ev", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "EPS_GROWTH_MEDIAN_TO_PE", "Growth to P/E (Median EPS Growth)", "growth_to_pe_median", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "EPS_GROWTH_WEIGHTED_AVG_TO_PE", "Growth to P/E (Weighted Avg EPS Growth)", "growth_to_pe_weighted_avg", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_1YR_PE_TO_CURR_PE", "Historical 1-Year Average P/E to Current P/E", "avg_1yr_pe_to_curr_pe", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_3YR_PE_TO_CURR_PE", "Historical 3-Year Average P/E to Current P/E", "avg_3yr_pe_to_curr_pe", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_5YR_PE_TO_CURR_PE", "Historical 5-Year Average P/E to Current P/E", "avg_5yr_pe_to_curr_pe", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_1YR_PE_TO_CURR_PE", "Historical 1-Year Median P/E to Current P/E", "med_1yr_pe_to_curr_pe", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_3YR_PE_TO_CURR_PE", "Historical 3-Year Median P/E to Current P/E", "med_3yr_pe_to_curr_pe", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_5YR_PE_TO_CURR_PE", "Historical 5-Year Median P/E to Current P/E", "hist_pe_to_curr_pe", True, True, ["category", "parameter", "weight", "group"], ["daily_metrics.pe_ratio"]),
        _param("value", "AVG_1YR_PB_TO_CURR_PB", "Historical 1-Year Average PB to Current PB", "avg_1yr_pb_to_curr_pb", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_3YR_PB_TO_CURR_PB", "Historical 3-Year Average PB to Current PB", "avg_3yr_pb_to_curr_pb", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_5YR_PB_TO_CURR_PB", "Historical 5-Year Average PB to Current PB", "avg_5yr_pb_to_curr_pb", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_1YR_PB_TO_CURR_PB", "Historical 1-Year Median PB to Current PB", "med_1yr_pb_to_curr_pb", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_3YR_PB_TO_CURR_PB", "Historical 3-Year Median PB to Current PB", "med_3yr_pb_to_curr_pb", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_5YR_PB_TO_CURR_PB", "Historical 5-Year Median PB to Current PB", "hist_pb_to_curr_pb", True, True, ["category", "parameter", "weight", "group"], ["daily_metrics.pb_ratio"]),
        _param("value", "AVG_1YR_EV_TO_EBIT_TO_CURR_EV_TO_EBIT", "Historical 1-Year Average EV to EBIT to Current EV to EBIT", "avg_1yr_ev_to_ebit_to_curr_ev_to_ebit", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_3YR_EV_TO_EBIT_TO_CURR_EV_TO_EBIT", "Historical 3-Year Average EV to EBIT to Current EV to EBIT", "avg_3yr_ev_to_ebit_to_curr_ev_to_ebit", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "AVG_5YR_EV_TO_EBIT_TO_CURR_EV_TO_EBIT", "Historical 5-Year Average EV to EBIT to Current EV to EBIT", "avg_5yr_ev_to_ebit_to_curr_ev_to_ebit", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_1YR_EV_TO_EBIT_TO_CURR_EV_TO_EBIT", "Historical 1-Year Median EV to EBIT to Current EV to EBIT", "med_1yr_ev_to_ebit_to_curr_ev_to_ebit", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_3YR_EV_TO_EBIT_TO_CURR_EV_TO_EBIT", "Historical 3-Year Median EV to EBIT to Current EV to EBIT", "med_3yr_ev_to_ebit_to_curr_ev_to_ebit", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "MED_5YR_EV_TO_EBIT_TO_CURR_EV_TO_EBIT", "Historical 5-Year Median EV to EBIT to Current EV to EBIT", "med_5yr_ev_to_ebit_to_curr_ev_to_ebit", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "RELATIVE_EP_VS_N50_VS_HIST_AVG", "Relative PE to Nifty 50 - Current vs 5-Year Average", "rel_pe_to_nifty", True, False, ["category", "parameter", "weight", "group"]),
        _param("value", "RELATIVE_PB_VS_N50_CAP_WT_VS_HIST_AVG", "Relative P/B to Nifty 50 - Current vs 5-Year Average", "rel_pb_to_nifty", True, False, ["category", "parameter", "weight", "group"]),
    ],
}

FACTOR_DEFAULTS = {
    "momentum": ["6_MONTHS", "12_MONTHS"],
    "low_volatility": ["12_MONTH_STANDARD_DEVIATION_DAILY"],
    "quality": ["ROE", "ROCE"],
    "value": ["EARNINGS_YIELD", "BOOK_VALUE_YIELD", "EBIT_TO_EV"],
}

FACTORS = [
    {
        "id": "momentum",
        "api_field": "momentum",
        "label": "Momentum",
        "default_enabled": True,
        "default_weight": 25,
        "row_schema": "parameter_weight",
        "default_parameters": FACTOR_DEFAULTS["momentum"],
    },
    {
        "id": "low_volatility",
        "api_field": "low_volatility",
        "label": "Low Volatility",
        "default_enabled": True,
        "default_weight": 25,
        "row_schema": "parameter_weight",
        "default_parameters": FACTOR_DEFAULTS["low_volatility"],
    },
    {
        "id": "quality",
        "api_field": "quality",
        "label": "Quality",
        "default_enabled": True,
        "default_weight": 25,
        "row_schema": "category_parameter_weight_lookback_group",
        "default_parameters": FACTOR_DEFAULTS["quality"],
    },
    {
        "id": "value",
        "api_field": "value",
        "label": "Value",
        "default_enabled": True,
        "default_weight": 25,
        "row_schema": "category_parameter_weight_group",
        "default_parameters": FACTOR_DEFAULTS["value"],
    },
]


def all_parameters():
    return [param for params in FACTOR_PARAMETERS.values() for param in params]


def get_parameter(factor, parameter_id):
    if not parameter_id:
        return None
    wanted = str(parameter_id).strip().upper()
    for param in FACTOR_PARAMETERS.get(factor, []):
        if param["id"].upper() == wanted or param["label"].upper() == wanted:
            return param
    return None


def get_page_config():
    return {
        "factors": deepcopy(FACTORS),
        "ranking_methods": deepcopy(RANKING_METHODS),
        "weighting_methods": deepcopy(WEIGHTING_METHODS),
        "rebalance_frequencies": deepcopy(REBALANCE_FREQUENCIES),
        "defaults": {
            "ranking_method": "ZScore",
            "zscore_cap_minus": -3,
            "zscore_cap_plus": 3,
            "universe_id": "NIFTY_500",
            "benchmark": "NIFTY 500",
        },
    }


def get_options():
    return {
        "categories": deepcopy(CATEGORIES),
        "groups": deepcopy(GROUPS),
        "parameters": deepcopy(FACTOR_PARAMETERS),
        "supported_parameters": {
            factor: [p for p in params if p["supported"]]
            for factor, params in FACTOR_PARAMETERS.items()
        },
        "unsupported_parameters": {
            factor: [p for p in params if not p["supported"]]
            for factor, params in FACTOR_PARAMETERS.items()
        },
    }
