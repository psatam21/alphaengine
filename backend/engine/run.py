"""
Backtest execution coordinator.

Selected factor rows now drive scoring. Unsupported strategy options fail loudly so
calibration gaps are visible instead of being hidden behind proxy formulas.
"""
import os
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from models import BacktestRequest, BacktestResult, NAVPoint, PerformanceMetrics, RebalanceRecord, BacktestStatus

try:
    from engine.factors import calculate_zscore, calculate_composite_factor_score
    from engine.portfolio import apply_weighting
    from engine.registry import FACTOR_DEFAULTS, get_parameter
except ModuleNotFoundError:  # pragma: no cover - direct script execution fallback
    from factors import calculate_zscore, calculate_composite_factor_score
    from portfolio import apply_weighting
    from registry import FACTOR_DEFAULTS, get_parameter


DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).resolve().parents[1] / "alphaengine.db"))
INITIAL_NAV = 1000.0
TRADING_DAYS_PER_MONTH = 21


def _parse_date(value):
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError(f"Unsupported date format: {value}")


def _enum_value(value):
    return getattr(value, "value", value)


def _cagr(start, end, calendar_days):
    if start <= 0 or calendar_days <= 0:
        return 0.0
    return ((end / start) ** (365.25 / calendar_days) - 1) * 100


def _sharpe(returns, rf=6.0):
    r = returns.dropna()
    if len(r) < 20 or r.std() == 0:
        return 0.0
    daily_rf = (1 + rf / 100) ** (1 / 252) - 1
    return (r - daily_rf).mean() / r.std() * np.sqrt(252)


def _sortino(returns, rf=6.0):
    r = returns.dropna()
    if len(r) < 20:
        return 0.0
    daily_rf = (1 + rf / 100) ** (1 / 252) - 1
    excess = r - daily_rf
    downside = r[r < daily_rf] - daily_rf
    if downside.empty:
        return 0.0
    dd_std = np.sqrt((downside ** 2).sum() / len(r))
    return excess.mean() / dd_std * np.sqrt(252) if dd_std > 0 else 0.0


def _max_drawdown(nav):
    peaks = nav.cummax()
    dd = (nav - peaks) / peaks
    trough_loc = dd.idxmin()
    start_loc = nav.loc[:trough_loc].idxmax()
    return round(dd.min() * 100, 2), str(start_loc), str(trough_loc)


def _period_returns(nav_vals: pd.Series, nav_dates: pd.DatetimeIndex) -> dict:
    """Compute standard period returns from a NAV series.

    Returns a dict with keys: MTD, 3M, 6M, YTD, 1Y, 3Y, 5Y, 10Y, since_inception.
    Values are percentage returns (e.g. 12.5 means +12.5%). None if history too short.
    """
    if nav_vals.empty or len(nav_vals) < 2:
        return {}

    end_date = nav_dates[-1]
    end_nav = nav_vals.iloc[-1]

    def _nav_at_or_before(target_date):
        """Return the NAV value at or before target_date."""
        # nav_dates is a DatetimeIndex; comparison returns a numpy bool array
        mask = np.asarray(nav_dates <= target_date)
        if not mask.any():
            return None
        idx = mask.nonzero()[0][-1]
        return nav_vals.iloc[idx]

    def _ret(start_nav):
        if start_nav is None or start_nav <= 0:
            return None
        return round((end_nav / start_nav - 1.0) * 100, 2)

    # MTD — start of current calendar month
    mtd_start = end_date.replace(day=1) - pd.Timedelta(days=1)  # last day of previous month
    # 3M, 6M
    m3_start = end_date - pd.DateOffset(months=3)
    m6_start = end_date - pd.DateOffset(months=6)
    # YTD — Dec 31 of previous year
    ytd_start = pd.Timestamp(year=end_date.year - 1, month=12, day=31)
    # 1Y, 3Y, 5Y, 10Y
    y1_start = end_date - pd.DateOffset(years=1)
    y3_start = end_date - pd.DateOffset(years=3)
    y5_start = end_date - pd.DateOffset(years=5)
    y10_start = end_date - pd.DateOffset(years=10)

    result = {
        'MTD': _ret(_nav_at_or_before(mtd_start)),
        '3M': _ret(_nav_at_or_before(m3_start)),
        '6M': _ret(_nav_at_or_before(m6_start)),
        'YTD': _ret(_nav_at_or_before(ytd_start)),
        '1Y': _ret(_nav_at_or_before(y1_start)),
        'since_inception': _ret(nav_vals.iloc[0]),
    }

    # Only compute 3Y, 5Y, 10Y if we have enough history
    total_days = (end_date - nav_dates[0]).days
    if total_days >= 365 * 3:
        result['3Y'] = _ret(_nav_at_or_before(y3_start))
    else:
        result['3Y'] = None
    if total_days >= 365 * 5:
        result['5Y'] = _ret(_nav_at_or_before(y5_start))
    else:
        result['5Y'] = None
    if total_days >= 365 * 10:
        result['10Y'] = _ret(_nav_at_or_before(y10_start))
    else:
        result['10Y'] = None

    return result


def _latest_by_symbol(frame, column, rebal_day):
    sub = frame[frame["date"] <= rebal_day].sort_values("date")
    if sub.empty or column not in sub.columns:
        return pd.Series(dtype=float)
    return sub.groupby("symbol")[column].last().replace([np.inf, -np.inf], np.nan).dropna()


def _last_market_caps(market_caps, rebal_day):
    available = market_caps.loc[:rebal_day]
    if available.empty:
        return pd.Series(dtype=float)
    return available.ffill().iloc[-1].dropna()


def _symbols_for_industry(scrips, industry_type):
    if not industry_type:
        return set(scrips.index)
    return set(scrips[scrips["industry_type"].astype(str) == str(industry_type)].index)


def _active_universe(request, prices_full, market_caps, scrips, eligible_symbols, universe_members, rebal_day):
    symbols = set(prices_full.columns) & set(eligible_symbols)
    if universe_members:
        symbols &= set(universe_members)
    if request.filters.remove_non_financial:
        symbols -= _symbols_for_industry(scrips, "1")
    if request.filters.remove_fin_lending:
        symbols -= _symbols_for_industry(scrips, "2")
    if request.filters.remove_fin_non_lending:
        symbols -= _symbols_for_industry(scrips, "3")

    caps = _last_market_caps(market_caps, rebal_day).reindex(list(symbols)).dropna()
    caps = caps[caps > 0]
    if caps.empty:
        ranked = pd.Index(sorted(symbols))
    else:
        start = max((request.filters.ff_starting_rank or 1) - 1, 0)
        count = request.filters.ff_num_stocks or len(caps)
        ranked = caps.sort_values(ascending=False).iloc[start:start + count].index
    return set(ranked)


def _momentum_value(hist, months, lag_months=0, scaled=False):
    lookback = months * TRADING_DAYS_PER_MONTH
    lag = lag_months * TRADING_DAYS_PER_MONTH
    values = {}
    for symbol in hist.columns:
        s = hist[symbol].dropna()
        if len(s) <= lag + 1:
            continue
        end_pos = -1 - lag
        start_pos = max(0, len(s) - 1 - lag - lookback)
        start = s.iloc[start_pos]
        end = s.iloc[end_pos]
        if pd.isna(start) or pd.isna(end) or start <= 0:
            continue
        raw = (end / start) - 1.0
        if scaled and raw >= 0:
            vol_window = s.iloc[start_pos:end_pos + 1 if end_pos != -1 else None].pct_change(fill_method=None).dropna()
            vol = vol_window.std() * np.sqrt(252) if len(vol_window) > 2 else np.nan
            raw = raw / vol if pd.notna(vol) and vol > 0 else np.nan
        values[symbol] = raw
    return pd.Series(values).replace([np.inf, -np.inf], np.nan).dropna()


def _high_52w_proximity(hist):
    """Current price / trailing 52-week high. Near 1.0 = at its high (George & Hwang 2004)."""
    tail = hist.tail(252)
    if tail.empty:
        return pd.Series(dtype=float)
    return (tail.iloc[-1] / tail.max()).replace([np.inf, -np.inf], np.nan).dropna()


def _low_vol_value(prices_full, bench, rebal_day, formula):
    hist = prices_full.loc[:rebal_day]
    if hist.empty:
        return pd.Series(dtype=float)

    months = int(formula.split("_")[1].replace("m", ""))
    days = months * TRADING_DAYS_PER_MONTH
    returns = hist.pct_change(fill_method=None)

    if "weekly" in formula:
        weekly = hist.resample("W-FRI").last().pct_change(fill_method=None)
        weeks = max(int(months * 4.33), 1)
        if formula.startswith("std"):
            return (weekly.tail(weeks).std() * np.sqrt(52)).dropna()
        if formula.startswith("beta"):
            bench_weekly = bench.loc[:rebal_day].resample("W-FRI").last().pct_change(fill_method=None).tail(weeks)
            return _rolling_beta_snapshot(weekly.tail(weeks), bench_weekly)

    if formula.startswith("std"):
        return (returns.tail(days).std() * np.sqrt(252)).dropna()
    if formula.startswith("semi"):
        downside = returns.tail(days).where(returns.tail(days) < 0, 0)
        return np.sqrt((downside ** 2).sum() / max(days, 1)) * np.sqrt(252)
    if formula.startswith("beta"):
        bench_returns = bench.loc[:rebal_day].pct_change(fill_method=None).tail(days)
        return _rolling_beta_snapshot(returns.tail(days), bench_returns)
    return pd.Series(dtype=float)


def _rolling_beta_snapshot(stock_returns, bench_returns):
    out = {}
    bench_returns = bench_returns.dropna()
    bench_var = bench_returns.var()
    if bench_var == 0 or pd.isna(bench_var):
        return pd.Series(dtype=float)
    for symbol in stock_returns.columns:
        aligned = pd.concat([stock_returns[symbol], bench_returns], axis=1).dropna()
        if len(aligned) > 5:
            out[symbol] = aligned.iloc[:, 0].cov(aligned.iloc[:, 1]) / bench_var
    return pd.Series(out).replace([np.inf, -np.inf], np.nan).dropna()


def _quality_value(qm, rebal_day, formula, lookback_years):
    if formula == "profit_margin":
        return _latest_by_symbol(qm, "profit_margin", rebal_day)
    if formula == "operating_margin":
        return _latest_by_symbol(qm, "operating_margin", rebal_day)
    if formula == "debt_to_equity":
        return _latest_by_symbol(qm, "debt_to_equity", rebal_day)
    if formula == "eps_growth_median":
        start = pd.Timestamp(rebal_day) - pd.DateOffset(years=lookback_years or 3)
        sub = qm[(qm["date"] >= start) & (qm["date"] <= rebal_day)].sort_values("date")
        out = {}
        for symbol, rows in sub.groupby("symbol"):
            eps = rows["eps"].dropna()
            if len(eps) >= 5:
                growth = eps.pct_change(4, fill_method=None).replace([np.inf, -np.inf], np.nan).dropna()
                if not growth.empty:
                    out[symbol] = growth.median()
        return pd.Series(out).dropna()
    return pd.Series(dtype=float)


def _value_value(dm, rebal_day, formula):
    if formula == "earnings_yield":
        pe = _latest_by_symbol(dm, "pe_ratio", rebal_day)
        pe = pe[pe > 0]
        return (1.0 / pe).dropna()
    if formula == "book_value_yield":
        pb = _latest_by_symbol(dm, "pb_ratio", rebal_day)
        pb = pb[pb > 0]
        return (1.0 / pb).dropna()
    if formula == "ebit_to_ev":
        ev = _latest_by_symbol(dm, "ev_to_ebitda", rebal_day)
        ev = ev[ev > 0]
        return (1.0 / ev).dropna()
    if formula in {"hist_pe_to_curr_pe", "hist_pb_to_curr_pb"}:
        column = "pe_ratio" if "pe" in formula else "pb_ratio"
        hist = dm[dm["date"] <= rebal_day].sort_values("date")
        out = {}
        for symbol, rows in hist.groupby("symbol"):
            s = rows[column].dropna()
            s = s[s > 0]
            if len(s) >= 20 and s.iloc[-1] > 0:
                out[symbol] = s.tail(252 * 5).median() / s.iloc[-1]
        return pd.Series(out).dropna()
    return pd.Series(dtype=float)


def _request_params(factor_key, factor_config):
    params = [p for p in factor_config.parameters if p.parameter_id or p.parameter_name]
    if params:
        return params
    # ponytail: default rows preserve old callers; remove when the UI always sends explicit parameters.
    from models import FactorParameter
    return [
        FactorParameter(parameter_id=pid, parameter_name=pid, weight=100 / len(FACTOR_DEFAULTS[factor_key]))
        for pid in FACTOR_DEFAULTS[factor_key]
    ]


def _score_factor(factor_key, factor_config, rebal_day, data, active_symbols):
    if not factor_config.enabled:
        return pd.Series(dtype=float)

    zscores = []
    weights = []
    for row in _request_params(factor_key, factor_config):
        param_id = row.parameter_id or row.parameter_name
        spec = get_parameter(factor_key, param_id)
        if not spec:
            raise ValueError(f"Unknown {factor_key} parameter: {param_id}")
        if not spec["supported"]:
            raise ValueError(f"{spec['label']} is {spec['unsupported_reason']}")

        if factor_key == "momentum":
            if spec["formula"] == "high_52w_proximity":
                raw = _high_52w_proximity(data["prices_full"].loc[:rebal_day])
            else:
                parts = spec["formula"].split("_")
                months = int(parts[1].replace("m", ""))
                lag = 1 if "lag1" in spec["formula"] else 0
                raw = _momentum_value(data["prices_full"].loc[:rebal_day], months, lag, spec["formula"].startswith("scaled"))
        elif factor_key == "low_volatility":
            raw = _low_vol_value(data["prices_full"], data["bench"], rebal_day, spec["formula"])
        elif factor_key == "quality":
            raw = _quality_value(data["quarterly_metrics"], rebal_day, spec["formula"], row.lookback_years or 3)
        elif factor_key == "value":
            raw = _value_value(data["daily_metrics"], rebal_day, spec["formula"])
        else:
            raw = pd.Series(dtype=float)

        if row.industry_type:
            raw = raw.reindex(_symbols_for_industry(data["scrips"], row.industry_type)).dropna()

        # Only keep active symbols — do NOT fill missing with 0; keep as NaN
        raw = raw.reindex(list(active_symbols))
        raw = raw.replace([np.inf, -np.inf], np.nan)
        valid = raw.dropna()
        if valid.empty:
            continue

        zscores.append(calculate_zscore(
            valid,
            factor_config.zscore_cap_minus,
            factor_config.zscore_cap_plus,
            spec["higher_is_better"],
        ))
        weights.append(float(row.weight or 0))

    if not zscores:
        return pd.Series(dtype=float)

    # Align on union of all stock indices; stocks absent from a parameter get NaN
    df = pd.concat(zscores, axis=1)
    total_w = sum(weights)
    if total_w == 0:
        return pd.Series(dtype=float)

    # Per-stock: use only columns where the stock has non-NaN data, weighted sum / sum_of_those_weights
    result = {}
    for symbol in df.index:
        row_vals = df.loc[symbol]
        valid_mask = row_vals.notna()
        if not valid_mask.any():
            continue
        valid_w = [weights[i] for i in range(len(weights)) if valid_mask.iloc[i]]
        valid_z = row_vals[valid_mask].values
        result[symbol] = float(np.dot(valid_z, valid_w) / sum(valid_w))

    return pd.Series(result).dropna()


def _load_data(start_date, end_date, lookback_str):
    conn = sqlite3.connect(DB_PATH)
    prices_df = pd.read_sql_query(
        "SELECT symbol, date, close, free_float_market_cap FROM daily_prices WHERE date BETWEEN ? AND ?",
        conn,
        params=(lookback_str, end_date),
    )
    prices_full = prices_df.pivot(index="date", columns="symbol", values="close")
    prices_full.index = pd.to_datetime(prices_full.index)
    prices_full = prices_full.sort_index().ffill()
    market_caps = prices_df.pivot(index="date", columns="symbol", values="free_float_market_cap")
    market_caps.index = pd.to_datetime(market_caps.index)
    market_caps = market_caps.sort_index().infer_objects(copy=False).ffill()

    idx_df = pd.read_sql_query(
        "SELECT date, close FROM index_prices WHERE index_name='NIFTY 500' AND date BETWEEN ? AND ?",
        conn,
        params=(start_date, end_date),
    )
    if not idx_df.empty:
        idx_df["date"] = pd.to_datetime(idx_df["date"])
        bench = idx_df.set_index("date")["close"].sort_index()
    else:
        bench = prices_full.loc[start_date:].mean(axis=1)

    dm = pd.read_sql_query(
        "SELECT symbol, date, pe_ratio, pb_ratio, volatility_90d, beta_adj, ev_to_ebitda FROM daily_metrics WHERE date BETWEEN ? AND ?",
        conn,
        params=(lookback_str, end_date),
    )
    dm["date"] = pd.to_datetime(dm["date"])
    qm = pd.read_sql_query(
        "SELECT symbol, date, profit_margin, operating_margin, eps, debt_to_equity FROM quarterly_metrics WHERE date BETWEEN ? AND ?",
        conn,
        params=(lookback_str, end_date),
    )
    qm["date"] = pd.to_datetime(qm["date"])
    scrips = pd.read_sql_query("SELECT symbol, industry_type FROM scrips", conn).set_index("symbol")
    universe_memberships = _load_universe_memberships(conn, start_date, end_date)
    conn.close()
    metric_symbols = set(dm["symbol"].dropna().unique()) | set(qm["symbol"].dropna().unique())

    return {
        "prices_full": prices_full,
        "prices_sim": prices_full.loc[start_date:],
        "market_caps": market_caps,
        "bench": bench.reindex(prices_full.loc[start_date:].index).ffill(),
        "daily_metrics": dm,
        "quarterly_metrics": qm,
        "scrips": scrips,
        "eligible_symbols": metric_symbols,
        "universe_memberships": universe_memberships,
    }


def _load_universe_memberships(conn, start_date, end_date):
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='universe_memberships'"
    ).fetchone()
    if not exists:
        return {}
    rows = pd.read_sql_query(
        """
        SELECT universe_id, effective_date, symbol
        FROM universe_memberships
        WHERE effective_date <= ?
        ORDER BY universe_id, effective_date
        """,
        conn,
        params=(end_date,),
    )
    if rows.empty:
        return {}
    rows["effective_date"] = pd.to_datetime(rows["effective_date"])
    return rows


def _members_for_date(universe_memberships, universe_id, rebal_day):
    if not isinstance(universe_memberships, pd.DataFrame) or universe_memberships.empty:
        return None
    subset = universe_memberships[
        (universe_memberships["universe_id"] == universe_id)
        & (universe_memberships["effective_date"] <= rebal_day)
    ]
    if subset.empty:
        return None
    latest = subset["effective_date"].max()
    return set(subset[subset["effective_date"] == latest]["symbol"].astype(str))


def _rebalance_dates(trading_days, frequency):
    """
    Produce the list of rebalance dates from the trading calendar.

    UI sends these values (months between rebalances):
        '3'  → Monthly    (every 1 month)
        '6'  → Quarterly  (every 3 months)
        '12' → Semi-Annual (every 6 months)
        '24' → Annual     (every 12 months)
    """
    # Map UI value → actual month interval
    interval_map = {"3": 1, "6": 3, "12": 6, "24": 12}
    freq_val = str(_enum_value(frequency))
    n_months = interval_map.get(freq_val, 3)  # default: quarterly

    dates = [trading_days[0]]
    target = trading_days[0] + pd.DateOffset(months=n_months)
    while target <= trading_days[-1]:
        future = [d for d in trading_days if d >= target]
        if future and future[0] not in dates:
            dates.append(future[0])
        target += pd.DateOffset(months=n_months)
    return dates


def run_backtest_job(request: BacktestRequest, ticket_id: str) -> BacktestResult:
    print(f"[{ticket_id}] Starting backtest...")
    start_date = _parse_date(request.portfolio.from_date)
    end_date = _parse_date(request.portfolio.to_date)
    lookback_str = (pd.Timestamp(start_date) - pd.DateOffset(years=6)).strftime("%Y-%m-%d")
    data = _load_data(start_date, end_date, lookback_str)
    prices_sim = data["prices_sim"]
    trading_days = prices_sim.index.tolist()
    if not trading_days:
        raise ValueError("No prices found for requested period")

    rebal_dates = _rebalance_dates(trading_days, request.portfolio.rebalance_frequency)
    rebal_set = set(rebal_dates)
    print(f"[{ticket_id}] Data loaded: {prices_sim.shape[1]} stocks, {len(prices_sim)} days")

    factor_weights = {
        "momentum": request.portfolio.momentum_weight or 0,
        "low_volatility": request.portfolio.low_volatility_weight or 0,
        "quality": request.portfolio.quality_weight or 0,
        "value": request.portfolio.value_weight or 0,
    }
    total_factor_weight = sum(factor_weights.values())
    if total_factor_weight > 0:
        factor_weights = {k: v / total_factor_weight for k, v in factor_weights.items()}

    factor_configs = {
        "momentum": request.momentum,
        "low_volatility": request.low_volatility,
        "quality": request.quality,
        "value": request.value,
    }

    nav = INITIAL_NAV
    b_nav = INITIAL_NAV
    weights = pd.Series(dtype=float)
    nav_records = []
    rebal_records = []
    top_n = request.portfolio.top_stocks_count or 30
    start_rank = max((request.portfolio.top_stocks_starting_rank or 1) - 1, 0)

    for i, day in enumerate(trading_days):
        if day in rebal_set:
            universe_members = _members_for_date(
                data["universe_memberships"],
                request.filters.universe_id,
                day,
            )
            active_symbols = _active_universe(
                request,
                data["prices_full"],
                data["market_caps"],
                data["scrips"],
                data["eligible_symbols"],
                universe_members,
                day,
            )
            scores = pd.Series(dtype=float)
            factor_breakdown = {}
            for factor_key, config in factor_configs.items():
                if factor_weights.get(factor_key, 0) <= 0:
                    continue
                factor_score = _score_factor(factor_key, config, day, data, active_symbols)
                factor_breakdown[factor_key] = factor_score
                scores = scores.add(factor_score * factor_weights[factor_key], fill_value=0)

            if len(scores) >= top_n:
                ranked = scores.nlargest(start_rank + top_n).iloc[start_rank:]
                market_caps = _last_market_caps(data["market_caps"], day)
                weights = apply_weighting(
                    ranked.index.tolist(),
                    scores,
                    market_caps,
                    str(_enum_value(request.portfolio.weighting_method_1)),
                    request.portfolio.max_stock_weight,
                )
                rebal_records.append(RebalanceRecord(
                    date=day.strftime("%Y-%m-%d"),
                    stocks=[
                        {
                            "symbol": symbol,
                            "weight": round(float(weight) * 100, 4),
                            "composite_score": round(float(scores.get(symbol, 0)), 6),
                            "factor_scores": {
                                key: round(float(series.get(symbol, 0)), 6)
                                for key, series in factor_breakdown.items()
                            },
                        }
                        for symbol, weight in weights.items()
                    ],
                    total_stocks=len(weights),
                ))
                print(f"[{ticket_id}] Rebalanced {day.date()}: {list(weights.index[:5])}")

        if not weights.empty and i > 0:
            prev = trading_days[i - 1]
            day_returns = (prices_sim.loc[day, weights.index] / prices_sim.loc[prev, weights.index] - 1.0)
            day_returns = day_returns.replace([np.inf, -np.inf], np.nan).fillna(0.0)
            nav *= 1.0 + float((weights * day_returns).sum())

        if i > 0:
            prev = trading_days[i - 1]
            b0 = data["bench"].get(prev, np.nan)
            b1 = data["bench"].get(day, np.nan)
            if pd.notna(b0) and pd.notna(b1) and b0 > 0:
                b_nav *= b1 / b0

        nav_records.append(NAVPoint(
            date=day.strftime("%Y-%m-%d"),
            portfolio_nav=round(nav, 4),
            benchmark_nav=round(b_nav, 4),
        ))

    nav_vals = pd.Series([n.portfolio_nav for n in nav_records])
    bench_vals = pd.Series([n.benchmark_nav for n in nav_records])
    nav_dates = pd.to_datetime([n.date for n in nav_records])
    calendar_days = max((nav_dates[-1] - nav_dates[0]).days, 1)
    p_rets = nav_vals.pct_change(fill_method=None).dropna()
    b_rets = bench_vals.pct_change(fill_method=None).dropna()
    p_mdd, p_dd_start, p_dd_trough = _max_drawdown(nav_vals)
    b_mdd, b_dd_start, b_dd_trough = _max_drawdown(bench_vals)

    # Compute period returns for both portfolio and benchmark
    p_period = _period_returns(nav_vals, nav_dates)
    b_period = _period_returns(bench_vals, nav_dates)

    result = BacktestResult(
        ticket_id=ticket_id,
        status=BacktestStatus.COMPLETED,
        config=request,
        nav_series=nav_records,
        portfolio_metrics=PerformanceMetrics(
            cagr=round(_cagr(nav_vals.iloc[0], nav_vals.iloc[-1], calendar_days), 2),
            annualized_volatility=round(p_rets.std() * np.sqrt(252) * 100, 2),
            sharpe_ratio=round(_sharpe(p_rets), 2),
            sortino_ratio=round(_sortino(p_rets), 2),
            max_drawdown=p_mdd,
            max_drawdown_start=p_dd_start,
            max_drawdown_end=p_dd_trough,
            total_return=round((nav_vals.iloc[-1] / INITIAL_NAV - 1.0) * 100, 2),
            period_returns=p_period,
        ),
        benchmark_metrics=PerformanceMetrics(
            cagr=round(_cagr(bench_vals.iloc[0], bench_vals.iloc[-1], calendar_days), 2),
            annualized_volatility=round(b_rets.std() * np.sqrt(252) * 100, 2),
            sharpe_ratio=round(_sharpe(b_rets), 2),
            sortino_ratio=round(_sortino(b_rets), 2),
            max_drawdown=b_mdd,
            max_drawdown_start=b_dd_start,
            max_drawdown_end=b_dd_trough,
            total_return=round((bench_vals.iloc[-1] / INITIAL_NAV - 1.0) * 100, 2),
            period_returns=b_period,
        ),
        rebalance_history=rebal_records,
        created_at=datetime.utcnow().isoformat(),
        completed_at=datetime.utcnow().isoformat(),
    )
    print(f"[{ticket_id}] Done. Portfolio CAGR: {result.portfolio_metrics.cagr}%")
    return result
